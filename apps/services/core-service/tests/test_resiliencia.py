"""Testes de resiliencia do backend - Sprint 11 / RNFO06."""

import asyncio
import json
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from aio_pika.exceptions import AMQPConnectionError
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pymongo.errors import ConnectionFailure
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

from app.api.v1 import health
from app.core import rabbitmq
from app.core.exceptions import registrar_handlers
from app.workers import audit_worker
from app.workers import outbox_worker
from app.workers import reservation_worker


# ==========================================================
# HTTP 503 - TRATAMENTO DE FALHAS DE INFRAESTRUTURA
# ==========================================================


@pytest.mark.parametrize(
    "erro",
    [
        OperationalError(
            "SELECT 1",
            {},
            Exception("informacao-interna"),
        ),
        SQLAlchemyTimeoutError("informacao-interna"),
        ConnectionFailure("informacao-interna"),
        AMQPConnectionError("informacao-interna"),
    ],
)
def test_infraestrutura_indisponivel_retorna_503(erro):
    app = FastAPI()
    registrar_handlers(app)

    @app.get("/teste")
    async def rota():
        raise erro

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:
        resposta = client.get("/teste")

    assert resposta.status_code == 503
    assert resposta.json()["codigo"] == "servico_indisponivel"
    assert resposta.headers["Retry-After"] == "5"
    assert "informacao-interna" not in resposta.text


def test_http_503_possui_retry_after():
    app = FastAPI()
    registrar_handlers(app)

    @app.get("/teste")
    async def rota():
        raise HTTPException(
            status_code=503,
            detail="Servico temporariamente indisponivel",
        )

    with TestClient(app) as client:
        resposta = client.get("/teste")

    assert resposta.status_code == 503
    assert resposta.headers["Retry-After"] == "5"


# ==========================================================
# HEALTH CHECK
# ==========================================================


def test_health_check_servicos_disponiveis(monkeypatch):
    db = MagicMock()
    mongo = MagicMock()
    mongo.command = AsyncMock(return_value={"ok": 1})

    monkeypatch.setattr(
        health,
        "verificar_rabbitmq",
        AsyncMock(return_value="healthy"),
    )

    resultado = asyncio.run(
        health.health_check(db=db, mongo_db=mongo)
    )

    assert resultado["status"] == "healthy"
    db.execute.assert_called_once()
    mongo.command.assert_awaited_once_with("ping")


@pytest.mark.parametrize(
    "servico",
    ["postgres", "mongodb", "rabbitmq"],
)
def test_health_check_servico_indisponivel(
    monkeypatch,
    servico,
):
    db = MagicMock()
    mongo = MagicMock()
    mongo.command = AsyncMock(return_value={"ok": 1})

    estado_rabbitmq = "healthy"

    if servico == "postgres":
        db.execute.side_effect = OperationalError(
            "SELECT 1",
            {},
            Exception("falha interna"),
        )

    elif servico == "mongodb":
        mongo.command.side_effect = ConnectionFailure(
            "falha interna"
        )

    elif servico == "rabbitmq":
        estado_rabbitmq = "unhealthy"

    monkeypatch.setattr(
        health,
        "verificar_rabbitmq",
        AsyncMock(return_value=estado_rabbitmq),
    )

    with pytest.raises(HTTPException) as erro:
        asyncio.run(
            health.health_check(db=db, mongo_db=mongo)
        )

    assert erro.value.status_code == 503
    assert erro.value.headers["Retry-After"] == "5"
    assert "falha interna" not in str(erro.value.detail)


# ==========================================================
# RABBITMQ - RECONEXAO E PUBLICACAO
# ==========================================================


def test_rabbitmq_reconecta_apos_falha(monkeypatch):
    conexao = MagicMock()

    conectar = AsyncMock(
        side_effect=[
            AMQPConnectionError("Broker indisponivel"),
            conexao,
        ]
    )

    esperar = AsyncMock()

    monkeypatch.setattr(
        rabbitmq.aio_pika,
        "connect_robust",
        conectar,
    )

    monkeypatch.setattr(
        rabbitmq.asyncio,
        "sleep",
        esperar,
    )

    resultado = asyncio.run(
        rabbitmq.conectar_rabbitmq()
    )

    assert resultado is conexao
    assert conectar.await_count == 2

    esperar.assert_awaited_once_with(
        rabbitmq.INTERVALO_RECONEXAO
    )


def test_publicacao_rabbitmq_indisponivel(monkeypatch):
    monkeypatch.setattr(
        rabbitmq.aio_pika,
        "connect",
        AsyncMock(
            side_effect=OSError("Broker indisponivel")
        ),
    )

    with pytest.raises(AMQPConnectionError):
        asyncio.run(
            rabbitmq.publish_event(
                "fila-teste",
                {"evento": "teste"},
            )
        )


def test_publicacao_rabbitmq_timeout(monkeypatch):
    monkeypatch.setattr(
        rabbitmq.aio_pika,
        "connect",
        AsyncMock(
            side_effect=asyncio.TimeoutError()
        ),
    )

    with pytest.raises(AMQPConnectionError):
        asyncio.run(
            rabbitmq.publish_event(
                "fila-teste",
                {"evento": "teste"},
            )
        )


# ==========================================================
# OUTBOX - RECUPERACAO DE EVENTOS
# ==========================================================


def criar_evento(identificador=1):
    return SimpleNamespace(
        id=identificador,
        fila="audit.logs",
        payload={"evento": "teste"},
        status="Pendente",
        tentativas=0,
        ultimo_erro=None,
        publicado_em=None,
    )


def test_outbox_recupera_evento_apos_falha(monkeypatch):
    db = MagicMock()
    evento = criar_evento()

    monkeypatch.setattr(
        outbox_worker,
        "SessionLocal",
        lambda: db,
    )

    monkeypatch.setattr(
        outbox_worker,
        "buscar_eventos_pendentes",
        lambda sessao: [evento],
    )

    publicar = AsyncMock(
        side_effect=[
            AMQPConnectionError("Broker indisponivel"),
            None,
        ]
    )

    monkeypatch.setattr(
        outbox_worker,
        "publish_event",
        publicar,
    )

    asyncio.run(outbox_worker.processar_lote())

    assert evento.status == "Pendente"
    assert evento.tentativas == 1
    assert evento.ultimo_erro is not None

    asyncio.run(outbox_worker.processar_lote())

    assert evento.status == "Publicado"
    assert evento.tentativas == 2
    assert evento.ultimo_erro is None
    assert evento.publicado_em is not None
    assert db.commit.call_count == 2


def test_outbox_evento_invalido_nao_bloqueia_lote(
    monkeypatch,
):
    db = MagicMock()

    evento_invalido = criar_evento(1)
    evento_valido = criar_evento(2)

    monkeypatch.setattr(
        outbox_worker,
        "SessionLocal",
        lambda: db,
    )

    monkeypatch.setattr(
        outbox_worker,
        "buscar_eventos_pendentes",
        lambda sessao: [
            evento_invalido,
            evento_valido,
        ],
    )

    monkeypatch.setattr(
        outbox_worker,
        "publish_event",
        AsyncMock(
            side_effect=[
                ValueError("Evento invalido"),
                None,
            ]
        ),
    )

    asyncio.run(outbox_worker.processar_lote())

    assert evento_invalido.status == "Pendente"
    assert evento_valido.status == "Publicado"
    db.commit.assert_called_once()


def test_outbox_recupera_falha_no_banco(monkeypatch):
    db = MagicMock()

    monkeypatch.setattr(
        outbox_worker,
        "SessionLocal",
        lambda: db,
    )

    buscar = MagicMock(
        side_effect=[
            OperationalError(
                "SELECT",
                {},
                Exception("Banco indisponivel"),
            ),
            [],
        ]
    )

    monkeypatch.setattr(
        outbox_worker,
        "buscar_eventos_pendentes",
        buscar,
    )

    asyncio.run(outbox_worker.processar_lote())

    db.rollback.assert_called_once()
    db.close.assert_called_once()

    asyncio.run(outbox_worker.processar_lote())

    db.commit.assert_called_once()
    assert db.close.call_count == 2


# ==========================================================
# WORKERS - MENSAGENS E REPROCESSAMENTO
# ==========================================================


def criar_mensagem(payload):
    mensagem = MagicMock()

    mensagem.body = json.dumps(payload).encode("utf-8")
    mensagem.reject = AsyncMock()

    contexto = MagicMock()
    contexto.__aenter__ = AsyncMock()
    contexto.__aexit__ = AsyncMock(return_value=False)

    mensagem.process.return_value = contexto

    return mensagem, contexto


def test_auditoria_rejeita_mensagem_invalida():
    mensagem, _ = criar_mensagem(["evento invalido"])

    asyncio.run(
        audit_worker.process_message(mensagem)
    )

    mensagem.reject.assert_awaited_once_with(
        requeue=False
    )


def test_auditoria_reprocessa_falha_mongodb(
    monkeypatch,
):
    mensagem, contexto = criar_mensagem(
        {"evento": "teste"}
    )

    mongo = MagicMock()
    banco = MagicMock()
    colecao = MagicMock()

    mongo.__getitem__.return_value = banco
    banco.__getitem__.return_value = colecao

    colecao.insert_one = AsyncMock(
        side_effect=[
            ConnectionFailure("Mongo indisponivel"),
            None,
        ]
    )

    monkeypatch.setattr(
        audit_worker,
        "AsyncIOMotorClient",
        lambda *args, **kwargs: mongo,
    )

    esperar = AsyncMock()

    monkeypatch.setattr(
        audit_worker.asyncio,
        "sleep",
        esperar,
    )

    with pytest.raises(ConnectionFailure):
        asyncio.run(
            audit_worker.process_message(mensagem)
        )

    mensagem.process.assert_called_with(
        requeue=True
    )

    esperar.assert_awaited_once_with(
        audit_worker.INTERVALO_REPROCESSAMENTO
    )

    assert contexto.__aexit__.await_args.args[0] is ConnectionFailure

    mongo.close.assert_called_once()

    asyncio.run(
        audit_worker.process_message(mensagem)
    )

    assert colecao.insert_one.await_count == 2
    assert mongo.close.call_count == 2
    assert contexto.__aexit__.await_args.args[0] is None


def test_reserva_rejeita_mensagem_invalida():
    mensagem, _ = criar_mensagem(
        {"reserva_id": "invalido"}
    )

    asyncio.run(
        reservation_worker.process_message(mensagem)
    )

    mensagem.reject.assert_awaited_once_with(
        requeue=False
    )


def test_reserva_reprocessa_falha_postgresql(
    monkeypatch,
):
    reserva_id = uuid.uuid4()

    mensagem, contexto = criar_mensagem(
        {"reserva_id": str(reserva_id)}
    )

    processar = MagicMock(
        side_effect=[
            OperationalError(
                "SELECT",
                {},
                Exception("Banco indisponivel"),
            ),
            "Confirmada",
        ]
    )

    monkeypatch.setattr(
        reservation_worker,
        "processar_reserva",
        processar,
    )

    esperar = AsyncMock()

    monkeypatch.setattr(
        reservation_worker.asyncio,
        "sleep",
        esperar,
    )

    with pytest.raises(OperationalError):
        asyncio.run(
            reservation_worker.process_message(
                mensagem
            )
        )

    mensagem.process.assert_called_with(
        requeue=True
    )

    esperar.assert_awaited_once_with(
        reservation_worker.INTERVALO_REPROCESSAMENTO
    )

    assert contexto.__aexit__.await_args.args[0] is OperationalError

    asyncio.run(
        reservation_worker.process_message(mensagem)
    )

    assert processar.call_count == 2
    processar.assert_called_with(reserva_id)
    assert contexto.__aexit__.await_args.args[0] is None