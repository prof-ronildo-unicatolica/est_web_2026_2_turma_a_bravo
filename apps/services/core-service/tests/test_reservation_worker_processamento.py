"""Testes do processamento de reservas pelo worker: sucesso, conflito, falha e recuperacao."""

import asyncio
import json
import uuid
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.orm import sessionmaker

from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.workers import reservation_worker as w


@pytest.fixture
def worker_db(db_session):
    fabrica = sessionmaker(bind=db_session.get_bind(), autoflush=False)
    with patch.object(w, "SessionLocal", fabrica):
        yield db_session


def _quarto(db):
    cidade = Cidade(id=uuid.uuid4(), nome="Banabuiu", uf="CE")
    db.add(cidade)
    db.flush()
    hotel = Hotel(
        id=uuid.uuid4(), nome="H", endereco="Rua 1", estrelas=3,
        diaria="R$ 200", cidade_id=cidade.id,
    )
    db.add(hotel)
    db.flush()
    q = Quarto(
        id=uuid.uuid4(), hotel_id=hotel.id, tipo="Standard",
        preco_diaria=Decimal("200.00"), max_adultos=2, max_criancas=0,
    )
    db.add(q)
    db.commit()
    return q.id


def _reserva(db, quarto_id, dias=10, noites=2, status="Pendente", valor="400.00"):
    entrada = date.today() + timedelta(days=dias)
    r = Reserva(
        id=uuid.uuid4(), cliente_email="c@x.com", quarto_id=quarto_id,
        data_entrada=entrada, data_saida=entrada + timedelta(days=noites),
        quantidade_adultos=2, quantidade_criancas=0,
        valor_total=Decimal(valor), valor_diaria=Decimal("200.00"),
        status=status, nao_reembolsavel=False,
    )
    db.add(r)
    db.commit()
    return r.id


def _status(db, rid):
    db.expire_all()
    return db.get(Reserva, rid).status


def test_reserva_nao_encontrada(worker_db):
    assert w.processar_reserva(uuid.uuid4()) == "Nao encontrada"


def test_confirma_reserva_com_pagamento_aprovado(worker_db):
    rid = _reserva(worker_db, _quarto(worker_db))
    with patch.object(w, "simular_pagamento", return_value=True):
        assert w.processar_reserva(rid) == "Confirmada"
    assert _status(worker_db, rid) == "Confirmada"


def test_cancela_reserva_com_pagamento_recusado(worker_db):
    rid = _reserva(worker_db, _quarto(worker_db))
    with patch.object(w, "simular_pagamento", return_value=False):
        assert w.processar_reserva(rid) == "Cancelada"
    assert _status(worker_db, rid) == "Cancelada"


def test_cancela_quando_periodo_conflita(worker_db):
    q = _quarto(worker_db)
    _reserva(worker_db, q, dias=10, noites=3, status="Confirmada")
    nova = _reserva(worker_db, q, dias=11, noites=2)
    with patch.object(w, "simular_pagamento", return_value=True):
        assert w.processar_reserva(nova) == "Cancelada"


def test_checkout_e_checkin_no_mesmo_dia_nao_conflitam(worker_db):
    q = _quarto(worker_db)
    _reserva(worker_db, q, dias=10, noites=2, status="Confirmada")
    nova = _reserva(worker_db, q, dias=12, noites=2)
    with patch.object(w, "simular_pagamento", return_value=True):
        assert w.processar_reserva(nova) == "Confirmada"


def test_reserva_cancelada_existente_nao_bloqueia(worker_db):
    q = _quarto(worker_db)
    _reserva(worker_db, q, dias=10, noites=3, status="Cancelada")
    nova = _reserva(worker_db, q, dias=10, noites=3)
    with patch.object(w, "simular_pagamento", return_value=True):
        assert w.processar_reserva(nova) == "Confirmada"


def test_mensagem_duplicada_e_idempotente(worker_db):
    rid = _reserva(worker_db, _quarto(worker_db))
    with patch.object(w, "simular_pagamento", return_value=True) as pag:
        w.processar_reserva(rid)
        assert w.processar_reserva(rid) == "Confirmada"
    assert pag.call_count == 1


def test_quarto_inexistente_cancela_reserva(worker_db):
    rid = _reserva(worker_db, uuid.uuid4())
    assert w.processar_reserva(rid) == "Cancelada"


def test_erro_inesperado_propaga_e_mantem_pendente_para_retentativa(worker_db):
    rid = _reserva(worker_db, _quarto(worker_db))
    with patch.object(w, "simular_pagamento", side_effect=RuntimeError("falha")):
        with pytest.raises(RuntimeError):
            w.processar_reserva(rid)
    assert _status(worker_db, rid) == "Pendente"
    with patch.object(w, "simular_pagamento", return_value=True):
        assert w.processar_reserva(rid) == "Confirmada"


def test_simular_pagamento_valores_invalidos():
    assert w.simular_pagamento("abc") is False
    assert w.simular_pagamento(None) is False
    assert w.simular_pagamento(Decimal("NaN")) is False
    assert w.simular_pagamento(Decimal("Infinity")) is False


# ---------- consumo de mensagens ----------
def _msg(corpo):
    m = MagicMock()
    m.body = corpo
    m.reject = AsyncMock()
    ctx = MagicMock()
    ctx.__aexit__.return_value = False
    m.process.return_value = ctx
    return m


@pytest.mark.parametrize(
    "corpo",
    [b"\xff\xfe", b"{quebrado", b"{}", json.dumps({"reserva_id": "x"}).encode(), b"[]"],
)
def test_mensagem_invalida_e_rejeitada_sem_requeue(corpo):
    m = _msg(corpo)
    with patch.object(w, "processar_reserva") as proc:
        asyncio.run(w.process_message(m))
    m.reject.assert_awaited_once_with(requeue=False)
    proc.assert_not_called()


def test_mensagem_valida_chama_processamento():
    rid = uuid.uuid4()
    m = _msg(json.dumps({"reserva_id": str(rid)}).encode())
    with patch.object(w, "processar_reserva") as proc:
        asyncio.run(w.process_message(m))
    proc.assert_called_once_with(rid)
    m.process.assert_called_once_with(requeue=True)
    m.reject.assert_not_awaited()


def test_falha_no_processamento_propaga_para_requeue():
    m = _msg(json.dumps({"reserva_id": str(uuid.uuid4())}).encode())
    with patch.object(w, "processar_reserva", side_effect=RuntimeError("x")):
        with pytest.raises(RuntimeError):
            asyncio.run(w.process_message(m))
    m.process.assert_called_once_with(requeue=True)