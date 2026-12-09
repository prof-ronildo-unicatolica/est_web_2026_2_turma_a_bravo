
import uuid
from decimal import Decimal

import pytest


TARIFAS = "/api/v1/tarifas-temporada"
SERVICOS = "/api/v1/servicos-adicionais"
COMODIDADES = "/api/v1/comodidades"


@pytest.fixture
def hotel_id(admin_client):
    cidade = admin_client.post(
        "/api/v1/cidades",
        json={"nome": "Banabuiu", "uf": "CE"},
    )
    assert cidade.status_code == 201, cidade.text

    hotel = admin_client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Sprint 10",
            "cidade_id": cidade.json()["id"],
            "endereco": "Rua Principal, 100",
            "estrelas": 4,
            "diaria": "R$ 200",
        },
    )
    assert hotel.status_code == 201, hotel.text

    return hotel.json()["id"]


def criar_tarifa(
    client,
    hotel_id,
    inicio="2027-01-01",
    fim="2027-01-15",
):
    resposta = client.post(
        TARIFAS,
        json={
            "hotel_id": hotel_id,
            "nome": "Alta temporada",
            "data_inicio": inicio,
            "data_fim": fim,
            "percentual_ajuste": "20.00",
        },
    )

    assert resposta.status_code == 201, resposta.text

    return resposta.json()


def criar_servico(client, hotel_id):
    resposta = client.post(
        SERVICOS,
        json={
            "hotel_id": hotel_id,
            "nome": "Cafe da manha",
            "descricao": "Cafe completo",
            "preco": "50.00",
            "tipo_cobranca": "por_pessoa_dia",
        },
    )

    assert resposta.status_code == 201, resposta.text

    return resposta.json()


def criar_comodidade(client, nome="Piscina"):
    resposta = client.post(
        COMODIDADES,
        json={"nome": nome},
    )

    assert resposta.status_code == 201, resposta.text

    return resposta.json()


# TARIFAS DE TEMPORADA


def test_tarifa_rejeita_sobreposicao_na_atualizacao(
    admin_client, hotel_id
):
    criar_tarifa(admin_client, hotel_id)

    segunda = criar_tarifa(
        admin_client,
        hotel_id,
        inicio="2027-01-16",
        fim="2027-01-31",
    )

    rota = f"{TARIFAS}/{segunda['id']}"

    resposta = admin_client.put(
        rota,
        json={"data_inicio": "2027-01-10"},
    )

    assert resposta.status_code == 409, resposta.text

    consulta = admin_client.get(rota)

    assert consulta.status_code == 200
    assert consulta.json()["data_inicio"] == "2027-01-16"


def test_tarifa_permite_atualizar_sem_conflito_consigo(
    admin_client, hotel_id
):
    tarifa = criar_tarifa(admin_client, hotel_id)

    resposta = admin_client.put(
        f"{TARIFAS}/{tarifa['id']}",
        json={"nome": "  Nova temporada  "},
    )

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["nome"] == "Nova temporada"


@pytest.mark.parametrize(
    "campo",
    [
        "hotel_id",
        "nome",
        "data_inicio",
        "data_fim",
        "percentual_ajuste",
    ],
)
def test_tarifa_rejeita_campo_nulo(
    admin_client, hotel_id, campo
):
    tarifa = criar_tarifa(admin_client, hotel_id)

    resposta = admin_client.put(
        f"{TARIFAS}/{tarifa['id']}",
        json={campo: None},
    )

    assert resposta.status_code == 422, resposta.text


def test_tarifa_rejeita_nome_em_branco(
    admin_client, hotel_id
):
    tarifa = criar_tarifa(admin_client, hotel_id)

    resposta = admin_client.put(
        f"{TARIFAS}/{tarifa['id']}",
        json={"nome": "   "},
    )

    assert resposta.status_code == 422, resposta.text


# SERVICOS ADICIONAIS


@pytest.mark.parametrize(
    "campo",
    ["hotel_id", "nome", "preco", "tipo_cobranca"],
)
def test_servico_rejeita_campo_nulo(
    admin_client, hotel_id, campo
):
    servico = criar_servico(admin_client, hotel_id)

    resposta = admin_client.put(
        f"{SERVICOS}/{servico['id']}",
        json={campo: None},
    )

    assert resposta.status_code == 422, resposta.text


def test_servico_rejeita_preco_acima_do_limite(
    admin_client, hotel_id
):
    servico = criar_servico(admin_client, hotel_id)

    rota = f"{SERVICOS}/{servico['id']}"

    resposta = admin_client.put(
        rota,
        json={"preco": "100000000.00"},
    )

    assert resposta.status_code == 422, resposta.text

    consulta = admin_client.get(rota)

    assert consulta.status_code == 200
    assert Decimal(consulta.json()["preco"]) == Decimal("50.00")


def test_servico_permite_remover_descricao(
    admin_client, hotel_id
):
    servico = criar_servico(admin_client, hotel_id)

    resposta = admin_client.put(
        f"{SERVICOS}/{servico['id']}",
        json={"descricao": None},
    )

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["descricao"] is None


def test_servico_normaliza_nome_na_atualizacao(
    admin_client, hotel_id
):
    servico = criar_servico(admin_client, hotel_id)

    resposta = admin_client.put(
        f"{SERVICOS}/{servico['id']}",
        json={"nome": "  Cafe especial  "},
    )

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["nome"] == "Cafe especial"


# COMODIDADES


def test_admin_atualiza_comodidade(admin_client):
    comodidade = criar_comodidade(admin_client)

    rota = f"{COMODIDADES}/{comodidade['id']}"

    resposta = admin_client.put(
        rota,
        json={
            "nome": "  Piscina aquecida  ",
            "descricao": "Piscina climatizada",
        },
    )

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["nome"] == "Piscina aquecida"

    consulta = admin_client.get(rota)

    assert consulta.status_code == 200
    assert consulta.json()["descricao"] == "Piscina climatizada"


def test_admin_exclui_comodidade(admin_client):
    comodidade = criar_comodidade(admin_client)

    rota = f"{COMODIDADES}/{comodidade['id']}"

    resposta = admin_client.delete(rota)

    assert resposta.status_code == 204, resposta.text

    consulta = admin_client.get(rota)

    assert consulta.status_code == 404


@pytest.mark.parametrize("nome", [None, "", "   "])
def test_comodidade_rejeita_nome_invalido(
    admin_client, nome
):
    comodidade = criar_comodidade(admin_client)

    rota = f"{COMODIDADES}/{comodidade['id']}"

    resposta = admin_client.put(
        rota,
        json={"nome": nome},
    )

    assert resposta.status_code == 422, resposta.text

    consulta = admin_client.get(rota)

    assert consulta.status_code == 200
    assert consulta.json()["nome"] == "Piscina"


def test_comodidade_rejeita_nome_duplicado_na_atualizacao(
    admin_client,
):
    criar_comodidade(admin_client, "Piscina")

    segunda = criar_comodidade(admin_client, "Academia")

    resposta = admin_client.put(
        f"{COMODIDADES}/{segunda['id']}",
        json={"nome": "Piscina"},
    )

    assert resposta.status_code == 409, resposta.text


def test_atualizar_comodidade_inexistente(admin_client):
    resposta = admin_client.put(
        f"{COMODIDADES}/{uuid.uuid4()}",
        json={"nome": "Piscina"},
    )

    assert resposta.status_code == 404, resposta.text


def test_excluir_comodidade_inexistente(admin_client):
    resposta = admin_client.delete(
        f"{COMODIDADES}/{uuid.uuid4()}"
    )

    assert resposta.status_code == 404, resposta.text


def test_hotel_rejeita_comodidades_duplicadas(
    admin_client, hotel_id
):
    comodidade = criar_comodidade(admin_client)

    comodidade_id = comodidade["id"]

    resposta = admin_client.put(
        f"/api/v1/hoteis/{hotel_id}/comodidades",
        json={
            "comodidade_ids": [
                comodidade_id,
                comodidade_id,
            ]
        },
    )

    assert resposta.status_code == 422, resposta.text


def test_hotel_permite_remover_todas_comodidades(
    admin_client, hotel_id
):
    comodidade = criar_comodidade(admin_client)

    rota = f"/api/v1/hoteis/{hotel_id}/comodidades"

    associacao = admin_client.put(
        rota,
        json={"comodidade_ids": [comodidade["id"]]},
    )

    assert associacao.status_code == 200, associacao.text
    assert len(associacao.json()["comodidades"]) == 1

    resposta = admin_client.put(
        rota,
        json={"comodidade_ids": []},
    )

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["comodidades"] == []

    consulta = admin_client.get(rota)

    assert consulta.status_code == 200
    assert consulta.json()["comodidades"] == []


def test_excluir_comodidade_associada_ao_hotel(
    admin_client, hotel_id
):
    comodidade = criar_comodidade(admin_client)

    rota = f"/api/v1/hoteis/{hotel_id}/comodidades"

    associacao = admin_client.put(
        rota,
        json={"comodidade_ids": [comodidade["id"]]},
    )

    assert associacao.status_code == 200, associacao.text

    exclusao = admin_client.delete(
        f"{COMODIDADES}/{comodidade['id']}"
    )

    assert exclusao.status_code == 204, exclusao.text

    consulta = admin_client.get(rota)

    assert consulta.status_code == 200
    assert consulta.json()["comodidades"] == []
