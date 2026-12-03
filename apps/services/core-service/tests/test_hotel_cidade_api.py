from uuid import uuid4


def criar_cidade(admin_client, nome, uf="CE"):
    response = admin_client.post(
        "/api/v1/cidades",
        json={"nome": nome, "uf": uf},
    )

    assert response.status_code == 201
    return response.json()


def criar_hotel(admin_client, cidade_id, nome="Hotel Central"):
    response = admin_client.post(
        "/api/v1/hoteis",
        json={
            "nome": nome,
            "endereco": "Rua Principal, 100",
            "estrelas": 4,
            "cidade_id": cidade_id,
            "diaria": "R$ 150",
        },
    )

    assert response.status_code == 201
    return response.json()


def test_api_hotel_retorna_cidade(admin_client):
    cidade = criar_cidade(admin_client, "Banabuiu")
    hotel = criar_hotel(admin_client, cidade["id"])

    assert hotel["cidade"]["id"] == cidade["id"]
    assert hotel["cidade"]["nome"] == "Banabuiu"
    assert hotel["cidade"]["uf"] == "CE"
    assert hotel["cidade_nome"] == "Banabuiu"


def test_api_listagem_hoteis_com_cidade(admin_client):
    cidade = criar_cidade(admin_client, "Quixada")
    hotel = criar_hotel(admin_client, cidade["id"])

    response = admin_client.get("/api/v1/hoteis")

    assert response.status_code == 200

    resultado = next(
        item for item in response.json()
        if item["id"] == hotel["id"]
    )

    assert resultado["cidade"]["nome"] == "Quixada"


def test_api_filtrar_hoteis_por_cidade(admin_client):
    cidade1 = criar_cidade(admin_client, "Banabuiu")
    cidade2 = criar_cidade(admin_client, "Quixada")

    hotel1 = criar_hotel(
        admin_client, cidade1["id"], "Hotel Banabuiu"
    )

    criar_hotel(
        admin_client, cidade2["id"], "Hotel Quixada"
    )

    response = admin_client.get(
        "/api/v1/hoteis",
        params={"cidade_id": cidade1["id"]},
    )

    assert response.status_code == 200

    resultado = response.json()

    assert len(resultado) == 1
    assert resultado[0]["id"] == hotel1["id"]


def test_api_filtro_cidade_sem_hoteis(admin_client):
    cidade = criar_cidade(admin_client, "Fortaleza")

    response = admin_client.get(
        "/api/v1/hoteis",
        params={"cidade_id": cidade["id"]},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_api_filtro_uuid_invalido(admin_client):
    response = admin_client.get(
        "/api/v1/hoteis",
        params={"cidade_id": "uuid-invalido"},
    )

    assert response.status_code == 422


def test_api_cadastrar_hotel_cidade_inexistente(admin_client):
    response = admin_client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Central",
            "endereco": "Rua Principal, 100",
            "estrelas": 4,
            "cidade_id": str(uuid4()),
        },
    )

    assert response.status_code == 404


def test_api_atualizar_cidade_do_hotel(admin_client):
    cidade1 = criar_cidade(admin_client, "Banabuiu")
    cidade2 = criar_cidade(admin_client, "Quixada")

    hotel = criar_hotel(admin_client, cidade1["id"])

    response = admin_client.put(
        f"/api/v1/hoteis/{hotel['id']}",
        json={
            "nome": "Hotel Atualizado",
            "endereco": "Rua Nova, 200",
            "estrelas": 5,
            "cidade_id": cidade2["id"],
            "diaria": "R$ 250",
        },
    )

    assert response.status_code == 200

    resultado = response.json()

    assert resultado["nome"] == "Hotel Atualizado"
    assert resultado["cidade_id"] == cidade2["id"]
    assert resultado["cidade"]["nome"] == "Quixada"


def test_api_atualizar_hotel_sem_alterar_cidade(admin_client):
    cidade = criar_cidade(admin_client, "Banabuiu")
    hotel = criar_hotel(admin_client, cidade["id"])

    response = admin_client.put(
        f"/api/v1/hoteis/{hotel['id']}",
        json={
            "nome": "Hotel Reformado",
            "endereco": "Rua Principal, 300",
            "estrelas": 5,
            "diaria": "R$ 300",
        },
    )

    assert response.status_code == 200
    assert response.json()["cidade_id"] == cidade["id"]


def test_api_excluir_hotel(admin_client):
    cidade = criar_cidade(admin_client, "Banabuiu")
    hotel = criar_hotel(admin_client, cidade["id"])

    response = admin_client.delete(
        f"/api/v1/hoteis/{hotel['id']}"
    )

    assert response.status_code == 204

    response = admin_client.get("/api/v1/hoteis")

    assert response.status_code == 200
    assert all(
        item["id"] != hotel["id"]
        for item in response.json()
    )


def test_api_excluir_hotel_inexistente(admin_client):
    response = admin_client.delete(
        f"/api/v1/hoteis/{uuid4()}"
    )

    assert response.status_code == 404


def test_api_cadastrar_cidade_duplicada(admin_client):
    criar_cidade(admin_client, "Fortaleza")

    response = admin_client.post(
        "/api/v1/cidades",
        json={
            "nome": "  fortaleza  ",
            "uf": "CE",
        },
    )

    assert response.status_code == 409


def test_api_atualizar_cidade_com_nome_duplicado(admin_client):
    criar_cidade(admin_client, "Fortaleza")
    cidade = criar_cidade(admin_client, "Banabuiu")

    response = admin_client.put(
        f"/api/v1/cidades/{cidade['id']}",
        json={"nome": "Fortaleza"},
    )

    assert response.status_code == 409

    consulta = admin_client.get(
        f"/api/v1/cidades/{cidade['id']}"
    )

    assert consulta.status_code == 200
    assert consulta.json()["nome"] == "Banabuiu"


def test_api_atualizar_cidade_mantendo_nome(admin_client):
    cidade = criar_cidade(admin_client, "Banabuiu")

    response = admin_client.put(
        f"/api/v1/cidades/{cidade['id']}",
        json={
            "nome": "Banabuiu",
            "uf": "CE",
        },
    )

    assert response.status_code == 200
    assert response.json()["nome"] == "Banabuiu"


def test_api_filtrar_hoteis_cidade_inexistente(admin_client):
    response = admin_client.get(
        "/api/v1/hoteis",
        params={"cidade_id": str(uuid4())},
    )

    assert response.status_code == 404


def test_api_transferir_hotel_cidade_inexistente(admin_client):
    cidade = criar_cidade(admin_client, "Banabuiu")
    hotel = criar_hotel(admin_client, cidade["id"])

    response = admin_client.put(
        f"/api/v1/hoteis/{hotel['id']}",
        json={"cidade_id": str(uuid4())},
    )

    assert response.status_code == 404

    consulta = admin_client.get(
        f"/api/v1/hoteis/{hotel['id']}"
    )

    assert consulta.status_code == 200
    assert consulta.json()["cidade_id"] == cidade["id"]
