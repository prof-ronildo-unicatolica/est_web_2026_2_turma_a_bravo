from uuid import uuid4

import pytest


@pytest.mark.parametrize(
    "metodo,rota,payload",
    [
        (
            "POST",
            "/api/v1/cidades",
            {"nome": "Banabuiu", "uf": "CE"},
        ),
        (
            "POST",
            "/api/v1/hoteis",
            {
                "nome": "Hotel Central",
                "endereco": "Rua Principal, 100",
                "estrelas": 4,
                "cidade_id": str(uuid4()),
            },
        ),
        (
            "PUT",
            f"/api/v1/cidades/{uuid4()}",
            {"nome": "Cidade Atualizada"},
        ),
        (
            "PUT",
            f"/api/v1/hoteis/{uuid4()}",
            {"nome": "Hotel Atualizado"},
        ),
        (
            "DELETE",
            f"/api/v1/cidades/{uuid4()}",
            None,
        ),
        (
            "DELETE",
            f"/api/v1/hoteis/{uuid4()}",
            None,
        ),
    ],
)
def test_gestao_bloqueia_usuario_sem_autenticacao(
    client, metodo, rota, payload
):
    response = client.request(
        metodo,
        rota,
        json=payload,
    )

    assert response.status_code in (401, 403)


def test_gestao_bloqueia_cliente_comum(client):
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "cliente@hotel.com",
            "senha": "cliente123",
        },
    )

    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.post(
        "/api/v1/cidades",
        headers=headers,
        json={"nome": "Banabuiu", "uf": "CE"},
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "rota",
    [
        "/api/v1/cidades",
        "/api/v1/cidades/",
        "/api/v1/hoteis",
    ],
)
def test_consulta_publica_sem_autenticacao(client, rota):
    response = client.get(rota)

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_administrador_pode_cadastrar_cidade(admin_client):
    response = admin_client.post(
        "/api/v1/cidades",
        json={"nome": "Banabuiu", "uf": "CE"},
    )

    assert response.status_code == 201
    assert response.json()["nome"] == "Banabuiu"