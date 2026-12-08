
import uuid

import pytest


HOTEL_ID = str(uuid.uuid4())
TARIFA_ID = str(uuid.uuid4())
SERVICO_ID = str(uuid.uuid4())
COMODIDADE_ID = str(uuid.uuid4())


ROTAS_ADMINISTRATIVAS = [
    (
        "POST",
        "/api/v1/tarifas-temporada",
        {
            "hotel_id": HOTEL_ID,
            "nome": "Alta temporada",
            "data_inicio": "2027-01-01",
            "data_fim": "2027-01-31",
            "percentual_ajuste": "20.00",
        },
    ),
    (
        "PUT",
        f"/api/v1/tarifas-temporada/{TARIFA_ID}",
        {"nome": "Tarifa atualizada"},
    ),
    (
        "DELETE",
        f"/api/v1/tarifas-temporada/{TARIFA_ID}",
        None,
    ),
    (
        "POST",
        "/api/v1/servicos-adicionais",
        {
            "hotel_id": HOTEL_ID,
            "nome": "Cafe da manha",
            "preco": "50.00",
            "tipo_cobranca": "por_pessoa_dia",
        },
    ),
    (
        "PUT",
        f"/api/v1/servicos-adicionais/{SERVICO_ID}",
        {"preco": "75.00"},
    ),
    (
        "DELETE",
        f"/api/v1/servicos-adicionais/{SERVICO_ID}",
        None,
    ),
    (
        "POST",
        "/api/v1/comodidades",
        {"nome": "Piscina"},
    ),
    (
        "PUT",
        f"/api/v1/comodidades/{COMODIDADE_ID}",
        {"nome": "Piscina aquecida"},
    ),
    (
        "DELETE",
        f"/api/v1/comodidades/{COMODIDADE_ID}",
        None,
    ),
    (
        "PUT",
        f"/api/v1/hoteis/{HOTEL_ID}/comodidades",
        {"comodidade_ids": [COMODIDADE_ID]},
    ),
]


@pytest.fixture
def cliente_headers(client):
    resposta = client.post(
        "/api/v1/auth/login",
        json={
            "email": "cliente@hotel.com",
            "senha": "cliente123",
        },
    )

    assert resposta.status_code == 200, resposta.text

    token = resposta.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    "metodo,rota,payload",
    ROTAS_ADMINISTRATIVAS,
)
def test_bloqueia_usuario_sem_autenticacao(
    client, metodo, rota, payload
):
    resposta = client.request(
        metodo,
        rota,
        json=payload,
    )

    assert resposta.status_code in (401, 403), resposta.text


@pytest.mark.parametrize(
    "metodo,rota,payload",
    ROTAS_ADMINISTRATIVAS,
)
def test_bloqueia_cliente_sem_permissao_admin(
    client, cliente_headers, metodo, rota, payload
):
    resposta = client.request(
        metodo,
        rota,
        headers=cliente_headers,
        json=payload,
    )

    assert resposta.status_code == 403, resposta.text


@pytest.mark.parametrize(
    "metodo,rota,payload",
    ROTAS_ADMINISTRATIVAS,
)
def test_bloqueia_token_invalido(
    client, metodo, rota, payload
):
    resposta = client.request(
        metodo,
        rota,
        headers={
            "Authorization": "Bearer token-invalido"
        },
        json=payload,
    )

    assert resposta.status_code == 401, resposta.text


@pytest.mark.parametrize(
    "rota",
    [
        "/api/v1/tarifas-temporada",
        "/api/v1/servicos-adicionais",
        "/api/v1/comodidades",
    ],
)
def test_listagem_publica_sem_autenticacao(client, rota):
    resposta = client.get(rota)

    assert resposta.status_code == 200, resposta.text
    assert isinstance(resposta.json(), list)
