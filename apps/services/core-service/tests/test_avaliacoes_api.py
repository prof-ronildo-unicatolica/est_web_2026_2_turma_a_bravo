"""Testes das rotas /avaliacoes - Sprint 9 (RFO12)."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from app.models.avaliacao import Avaliacao
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva

URL = "/api/v1/avaliacoes"
EMAIL = "cliente@hotel.com"  # usuario da fixture cliente_headers
FUSO = timezone(timedelta(hours=-3))


def hoje():
    return datetime.now(FUSO).date()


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


def criar_reserva(db_session, quarto, *, dias_saida=-5, status="Confirmada", email=EMAIL):
    saida = hoje() + timedelta(days=dias_saida)
    reserva = Reserva(
        id=uuid.uuid4(),
        cliente_email=email,
        quarto_id=quarto.id,
        data_entrada=saida - timedelta(days=2),
        data_saida=saida,
        quantidade_adultos=2,
        quantidade_criancas=0,
        valor_total=Decimal("400.00"),
        status=status,
    )
    db_session.add(reserva)
    db_session.commit()
    return reserva


def corpo(reserva, nota=5, comentario="Estadia excelente"):
    return {"reserva_id": str(reserva.id), "nota": nota, "comentario": comentario}


# --- POST /avaliacoes ----------------------------------------------------------------
def test_cria_avaliacao_retorna_201(client, db_session, cliente_headers):
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)

    resposta = client.post(URL, json=corpo(reserva, nota=4), headers=cliente_headers)

    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["reserva_id"] == str(reserva.id)
    assert dados["hotel_id"] == str(quarto.hotel_id)
    assert dados["cliente_email"] == EMAIL
    assert dados["nota"] == 4
    assert dados["comentario"] == "Estadia excelente"
    assert db_session.query(Avaliacao).count() == 1


def test_cria_avaliacao_sem_comentario(client, db_session, cliente_headers):
    reserva = criar_reserva(db_session, criar_quarto(db_session))

    resposta = client.post(
        URL,
        json={"reserva_id": str(reserva.id), "nota": 5},
        headers=cliente_headers,
    )

    assert resposta.status_code == 201
    assert resposta.json()["comentario"] is None


def test_cria_avaliacao_sincroniza_o_catalogo_do_hotel(
    client, db_session, cliente_headers, monkeypatch
):
    sincronizar = AsyncMock()
    monkeypatch.setattr("app.api.v1.avaliacoes.sincronizar_hoteis_por_ids", sincronizar)
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)

    resposta = client.post(URL, json=corpo(reserva), headers=cliente_headers)

    assert resposta.status_code == 201
    sincronizar.assert_awaited_once()
    assert sincronizar.await_args.args[2] == {quarto.hotel_id}


@pytest.mark.parametrize("nota", [0, 6, -1])
def test_nota_fora_de_1_a_5_retorna_422(client, db_session, cliente_headers, nota):
    reserva = criar_reserva(db_session, criar_quarto(db_session))

    resposta = client.post(URL, json=corpo(reserva, nota=nota), headers=cliente_headers)

    assert resposta.status_code == 422
    assert db_session.query(Avaliacao).count() == 0


def test_sem_autenticacao_retorna_401_ou_403(client, db_session):
    reserva = criar_reserva(db_session, criar_quarto(db_session))

    resposta = client.post(URL, json=corpo(reserva))

    assert resposta.status_code in (401, 403)
    assert db_session.query(Avaliacao).count() == 0


def test_reserva_inexistente_retorna_404(client, cliente_headers):
    resposta = client.post(
        URL,
        json={"reserva_id": str(uuid.uuid4()), "nota": 5},
        headers=cliente_headers,
    )

    assert resposta.status_code == 404
    assert resposta.json()["codigo"] == "reserva_nao_encontrada"


def test_reserva_de_outro_usuario_retorna_404(client, db_session, cliente_headers):
    reserva = criar_reserva(db_session, criar_quarto(db_session), email="dono@hotel.com")

    resposta = client.post(URL, json=corpo(reserva), headers=cliente_headers)

    assert resposta.status_code == 404
    assert resposta.json()["codigo"] == "reserva_nao_encontrada"
    assert db_session.query(Avaliacao).count() == 0


@pytest.mark.parametrize("status", ["Pendente", "Cancelada"])
def test_reserva_nao_confirmada_retorna_422(client, db_session, cliente_headers, status):
    reserva = criar_reserva(db_session, criar_quarto(db_session), status=status)

    resposta = client.post(URL, json=corpo(reserva), headers=cliente_headers)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "reserva_nao_confirmada"


@pytest.mark.parametrize("dias_saida", [0, 7])
def test_checkout_que_ainda_nao_passou_retorna_422(
    client, db_session, cliente_headers, dias_saida
):
    reserva = criar_reserva(db_session, criar_quarto(db_session), dias_saida=dias_saida)

    resposta = client.post(URL, json=corpo(reserva), headers=cliente_headers)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "estadia_nao_concluida"


def test_reserva_ja_avaliada_retorna_409(client, db_session, cliente_headers):
    reserva = criar_reserva(db_session, criar_quarto(db_session))
    primeira = client.post(URL, json=corpo(reserva, nota=5), headers=cliente_headers)

    segunda = client.post(URL, json=corpo(reserva, nota=1), headers=cliente_headers)

    assert primeira.status_code == 201
    assert segunda.status_code == 409
    assert segunda.json()["codigo"] == "reserva_ja_avaliada"
    assert db_session.query(Avaliacao).count() == 1


# --- GET /avaliacoes/minhas ----------------------------------------------------------
def test_minhas_sem_autenticacao_retorna_401_ou_403(client):
    assert client.get(f"{URL}/minhas").status_code in (401, 403)


def test_minhas_vazio_quando_nao_avaliou(client, cliente_headers):
    resposta = client.get(f"{URL}/minhas", headers=cliente_headers)

    assert resposta.status_code == 200
    assert resposta.json() == []


def test_minhas_lista_so_as_avaliacoes_do_usuario(
    client, db_session, cliente_headers, admin_headers
):
    quarto = criar_quarto(db_session)
    minha = criar_reserva(db_session, quarto)
    de_outro = criar_reserva(db_session, quarto, email="admin@hotel.com")
    client.post(URL, json=corpo(minha, nota=5), headers=cliente_headers)
    client.post(URL, json=corpo(de_outro, nota=2), headers=admin_headers)

    resposta = client.get(f"{URL}/minhas", headers=cliente_headers)

    assert resposta.status_code == 200
    avaliacoes = resposta.json()
    assert [a["reserva_id"] for a in avaliacoes] == [str(minha.id)]
    assert avaliacoes[0]["nota"] == 5