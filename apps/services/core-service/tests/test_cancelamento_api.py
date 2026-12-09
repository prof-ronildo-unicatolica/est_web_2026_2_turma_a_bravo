"""Testes da rota POST /reservas/{id}/cancelar - Sprint 8 (Integrante 4).

Cobrem os quatro cenarios de cancelamento, o calculo da multa devolvido pela API,
a atualizacao do status, o registro de auditoria (evento no Outbox, fila audit.logs)
e o isolamento entre usuarios. Rodar: pytest tests/test_cancelamento_api.py
"""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.api.deps import get_current_user
from app.main import app
from app.models.cidade import Cidade
from app.models.evento_outbox import EventoOutbox
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva

URL = "/api/v1/reservas"
FUSO = timezone(timedelta(hours=-3))  # mesmo fuso usado pela politica de cancelamento
EMAIL = "cliente@hotel.com"


def hoje():
    return datetime.now(FUSO).date()


def autenticar(email=EMAIL):
    app.dependency_overrides[get_current_user] = lambda: {
        "email": email,
        "nome": "Cliente Teste",
        "is_admin": False,
    }


def criar_quarto(db_session):
    cidade = Cidade(id=uuid.uuid4(), nome="Banabuiu", uf="CE")
    db_session.add(cidade)
    db_session.flush()

    hotel = Hotel(
        id=uuid.uuid4(),
        nome="Hotel Teste",
        endereco="Rua Principal, 100",
        estrelas=3,
        diaria="R$ 200",
        cidade_id=cidade.id,
    )
    db_session.add(hotel)
    db_session.flush()

    quarto = Quarto(
        id=uuid.uuid4(),
        hotel_id=hotel.id,
        tipo="Standard",
        preco_diaria=Decimal("200.00"),
        max_adultos=2,
        max_criancas=0,
    )
    db_session.add(quarto)
    db_session.commit()
    return quarto


def criar_reserva(
    db_session,
    dias_ate_entrada,
    *,
    nao_reembolsavel=False,
    status="Confirmada",
    email=EMAIL,
):
    """Reserva de 2 noites: diaria R$ 200,00 e total R$ 400,00."""
    quarto = criar_quarto(db_session)
    entrada = hoje() + timedelta(days=dias_ate_entrada)

    reserva = Reserva(
        id=uuid.uuid4(),
        cliente_email=email,
        quarto_id=quarto.id,
        data_entrada=entrada,
        data_saida=entrada + timedelta(days=2),
        quantidade_adultos=2,
        quantidade_criancas=0,
        valor_total=Decimal("400.00"),
        valor_diaria=Decimal("200.00"),
        nao_reembolsavel=nao_reembolsavel,
        status=status,
    )
    db_session.add(reserva)
    db_session.commit()
    return reserva


def eventos_de_auditoria(db_session, reserva_id):
    db_session.expire_all()
    return (
        db_session.query(EventoOutbox)
        .filter(EventoOutbox.reserva_id == reserva_id, EventoOutbox.fila == "audit.logs")
        .all()
    )


def recarregar(db_session, reserva):
    db_session.expire_all()
    return db_session.get(Reserva, reserva.id)


# --- Os tres cenarios que cancelam (200) -------------------------------------------
# Check-in em 10 dias: dentro das 48 h. Check-in amanha: fora do prazo.
CENARIOS = [
    pytest.param(10, False, "0.00", "0.00", "400.00", True, id="reembolsavel_no_prazo"),
    pytest.param(1, False, "200.00", "50.00", "200.00", False, id="reembolsavel_tardio"),
    pytest.param(10, True, "400.00", "100.00", "0.00", True, id="nao_reembolsavel"),
]


@pytest.mark.parametrize(
    "dias, nao_reembolsavel, multa, percentual, reembolso, no_prazo", CENARIOS
)
def test_cancelamento_calcula_multa_e_atualiza_status(
    client, db_session, dias, nao_reembolsavel, multa, percentual, reembolso, no_prazo
):
    autenticar()
    reserva = criar_reserva(db_session, dias, nao_reembolsavel=nao_reembolsavel)

    resposta = client.post(f"{URL}/{reserva.id}/cancelar")

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["status"] == "Cancelada"
    assert dados["dentro_do_prazo"] is no_prazo
    assert Decimal(dados["valor_multa"]) == Decimal(multa)
    assert Decimal(dados["percentual_multa"]) == Decimal(percentual)
    assert Decimal(dados["valor_reembolso"]) == Decimal(reembolso)

    salva = recarregar(db_session, reserva)
    assert salva.status == "Cancelada"
    assert salva.data_cancelamento is not None
    assert salva.valor_multa == Decimal(multa)


# --- Quarto cenario: cancelamento invalido (409) ------------------------------------
def test_reserva_iniciada_nao_pode_ser_cancelada(client, db_session):
    autenticar()
    reserva = criar_reserva(db_session, 0)  # check-in hoje

    resposta = client.post(f"{URL}/{reserva.id}/cancelar")

    assert resposta.status_code == 409
    assert recarregar(db_session, reserva).status == "Confirmada"
    assert eventos_de_auditoria(db_session, reserva.id) == []


def test_reserva_ja_cancelada_retorna_409(client, db_session):
    autenticar()
    reserva = criar_reserva(db_session, 10)

    primeira = client.post(f"{URL}/{reserva.id}/cancelar")
    segunda = client.post(f"{URL}/{reserva.id}/cancelar")

    assert primeira.status_code == 200
    assert segunda.status_code == 409
    # O segundo pedido nao pode gerar um segundo evento de auditoria.
    assert len(eventos_de_auditoria(db_session, reserva.id)) == 1


def test_reserva_pendente_tambem_pode_ser_cancelada(client, db_session):
    autenticar()
    reserva = criar_reserva(db_session, 10, status="Pendente")

    resposta = client.post(f"{URL}/{reserva.id}/cancelar")

    assert resposta.status_code == 200
    assert recarregar(db_session, reserva).status == "Cancelada"


# --- Auditoria ----------------------------------------------------------------------
def test_cancelamento_registra_evento_de_auditoria(client, db_session):
    autenticar()
    reserva = criar_reserva(db_session, 1)  # fora do prazo: multa de uma diaria

    resposta = client.post(f"{URL}/{reserva.id}/cancelar")

    assert resposta.status_code == 200
    eventos = eventos_de_auditoria(db_session, reserva.id)
    assert len(eventos) == 1

    evento = eventos[0]
    assert evento.status == "Pendente"  # o outbox-worker ainda vai publicar
    assert evento.payload["tipo_evento"] == "reserva_cancelada_pelo_cliente"
    assert evento.payload["reserva_id"] == str(reserva.id)
    assert evento.payload["cliente_email"] == EMAIL
    assert evento.payload["status_anterior"] == "Confirmada"
    assert evento.payload["status_novo"] == "Cancelada"
    assert Decimal(evento.payload["valor_multa"]) == Decimal("200.00")
    assert Decimal(evento.payload["valor_reembolso"]) == Decimal("200.00")


# --- Seguranca ----------------------------------------------------------------------
def test_nao_cancela_reserva_de_outro_usuario(client, db_session):
    reserva = criar_reserva(db_session, 10, email="dono@hotel.com")
    autenticar("intruso@hotel.com")

    resposta = client.post(f"{URL}/{reserva.id}/cancelar")

    assert resposta.status_code == 404
    assert recarregar(db_session, reserva).status == "Confirmada"
    assert eventos_de_auditoria(db_session, reserva.id) == []


def test_cancelar_reserva_inexistente_retorna_404(client):
    autenticar()

    resposta = client.post(f"{URL}/{uuid.uuid4()}/cancelar")

    assert resposta.status_code == 404


def test_cancelar_sem_autenticacao_retorna_403(client, db_session):
    reserva = criar_reserva(db_session, 10)

    resposta = client.post(f"{URL}/{reserva.id}/cancelar")

    assert resposta.status_code == 403
    assert recarregar(db_session, reserva).status == "Confirmada"


# --- Consulta de multa (nao altera nada) ---------------------------------------------
def test_consultar_multa_nao_altera_a_reserva(client, db_session):
    autenticar()
    reserva = criar_reserva(db_session, 1)

    resposta = client.get(f"{URL}/{reserva.id}/multa")

    assert resposta.status_code == 200
    dados = resposta.json()
    assert Decimal(dados["valor_multa"]) == Decimal("200.00")
    assert dados["dentro_do_prazo"] is False
    assert recarregar(db_session, reserva).status == "Confirmada"
    assert eventos_de_auditoria(db_session, reserva.id) == []