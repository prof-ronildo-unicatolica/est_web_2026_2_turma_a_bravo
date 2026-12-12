"""Testes do worker Outbox: publicacao, falha e recuperacao."""

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.orm import sessionmaker

from app.models.evento_outbox import EventoOutbox
from app.workers import outbox_worker as w


@pytest.fixture
def worker_db(db_session):
    """Faz o worker usar o mesmo banco de testes (sessoes novas a cada chamada)."""
    fabrica = sessionmaker(bind=db_session.get_bind(), autoflush=False)
    with patch.object(w, "SessionLocal", fabrica):
        yield db_session


def _evento(db, minutos=0, status="Pendente"):
    ev = EventoOutbox(
        reserva_id=uuid.uuid4(),
        fila="solicitacoes-reserva",
        payload={"reserva_id": str(uuid.uuid4())},
        status=status,
        criado_em=datetime.now(timezone.utc) + timedelta(minutes=minutos),
    )
    db.add(ev)
    db.commit()
    return ev.id


def _estado(db, ev_id):
    db.expire_all()
    return db.get(EventoOutbox, ev_id)


def test_publica_evento_pendente(worker_db):
    ev_id = _evento(worker_db)
    pub = AsyncMock()
    with patch.object(w, "publish_event", pub):
        asyncio.run(w.processar_lote())
    ev = _estado(worker_db, ev_id)
    assert ev.status == "Publicado"
    assert ev.tentativas == 1
    assert ev.publicado_em is not None
    assert ev.ultimo_erro is None
    pub.assert_awaited_once()


def test_falha_mantem_pendente_e_registra_erro(worker_db):
    ev_id = _evento(worker_db)
    with patch.object(w, "publish_event", AsyncMock(side_effect=ConnectionError("rabbit off"))):
        asyncio.run(w.processar_lote())
    ev = _estado(worker_db, ev_id)
    assert ev.status == "Pendente"
    assert ev.tentativas == 1
    assert "ConnectionError" in ev.ultimo_erro
    assert ev.publicado_em is None


def test_recuperacao_apos_falha(worker_db):
    ev_id = _evento(worker_db)
    with patch.object(w, "publish_event", AsyncMock(side_effect=ConnectionError("off"))):
        asyncio.run(w.processar_lote())
    with patch.object(w, "publish_event", AsyncMock()):
        asyncio.run(w.processar_lote())
    ev = _estado(worker_db, ev_id)
    assert ev.status == "Publicado"
    assert ev.tentativas == 2
    assert ev.ultimo_erro is None


def test_falha_em_um_evento_nao_impede_os_demais(worker_db):
    primeiro = _evento(worker_db, minutos=0)
    segundo = _evento(worker_db, minutos=1)
    with patch.object(w, "publish_event", AsyncMock(side_effect=[RuntimeError("x"), None])):
        asyncio.run(w.processar_lote())
    assert _estado(worker_db, primeiro).status == "Pendente"
    assert _estado(worker_db, segundo).status == "Publicado"


def test_ignora_eventos_ja_publicados(worker_db):
    _evento(worker_db, status="Publicado")
    pub = AsyncMock()
    with patch.object(w, "publish_event", pub):
        asyncio.run(w.processar_lote())
    pub.assert_not_awaited()


def test_respeita_lote_maximo(worker_db):
    ids = [_evento(worker_db, minutos=i) for i in range(3)]
    with patch.object(w, "LOTE_MAXIMO", 2), patch.object(w, "publish_event", AsyncMock()):
        asyncio.run(w.processar_lote())
    status = [_estado(worker_db, i).status for i in ids]
    assert status == ["Publicado", "Publicado", "Pendente"]


def test_envia_fila_e_payload_corretos(worker_db):
    ev_id = _evento(worker_db)
    pub = AsyncMock()
    with patch.object(w, "publish_event", pub):
        asyncio.run(w.processar_lote())
    ev = _estado(worker_db, ev_id)
    pub.assert_awaited_once_with(ev.fila, ev.payload)


def test_erro_na_busca_faz_rollback_e_nao_propaga(worker_db):
    with patch.object(w, "buscar_eventos_pendentes", side_effect=RuntimeError("db off")):
        asyncio.run(w.processar_lote())  # nao deve levantar


def test_loop_principal_repete_ate_ser_interrompido():
    lote = AsyncMock()
    with patch.object(w, "processar_lote", lote), patch.object(
        w.asyncio, "sleep", AsyncMock(side_effect=[None, RuntimeError("parar")])
    ):
        with pytest.raises(RuntimeError):
            asyncio.run(w.main())
    assert lote.await_count == 2