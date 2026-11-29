from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.cidade import (
    CidadeComHoteisSchema,
    CidadeCreateSchema,
    CidadeResponseSchema,
)
from app.schemas.hotel import (
    HotelCreateSchema,
    HotelResponseSchema,
    HotelUpdateSchema,
)


def dados_hotel():
    return {
        "nome": "Hotel Central",
        "endereco": "Rua Principal, 100",
        "estrelas": 4,
        "cidade_id": str(uuid4()),
        "diaria": "R$ 150",
    }


def test_hotel_create_uuid_valido():
    dados = dados_hotel()
    hotel = HotelCreateSchema(**dados)

    assert str(hotel.cidade_id) == dados["cidade_id"]
    assert hotel.nome == "Hotel Central"


def test_hotel_create_uuid_invalido():
    dados = dados_hotel()
    dados["cidade_id"] = "uuid-invalido"

    with pytest.raises(ValidationError):
        HotelCreateSchema(**dados)


def test_hotel_create_sem_id_proprio():
    hotel = HotelCreateSchema(**dados_hotel())

    assert "id" not in hotel.model_dump()


def test_hotel_create_estrelas_invalidas():
    dados = dados_hotel()
    dados["estrelas"] = 6

    with pytest.raises(ValidationError):
        HotelCreateSchema(**dados)


def test_hotel_update_com_cidade_id():
    dados = dados_hotel()
    hotel = HotelUpdateSchema(**dados)

    assert str(hotel.cidade_id) == dados["cidade_id"]


def test_hotel_response_com_cidade():
    dados = dados_hotel()

    cidade = CidadeResponseSchema(
        id=dados["cidade_id"],
        nome="Banabuiu",
        uf="CE",
    )

    hotel = HotelResponseSchema(
        id=uuid4(),
        cidade=cidade,
        cidade_nome=cidade.nome,
        **dados,
    )

    resultado = hotel.model_dump(mode="json")

    assert resultado["cidade"]["nome"] == "Banabuiu"
    assert resultado["cidade"]["uf"] == "CE"
    assert resultado["cidade"]["id"] == dados["cidade_id"]
    assert resultado["cidade_nome"] == "Banabuiu"


def test_cidade_com_lista_de_hoteis():
    cidade_id = uuid4()
    dados = dados_hotel()
    dados["cidade_id"] = cidade_id

    cidade = CidadeComHoteisSchema(
        id=cidade_id,
        nome="Banabuiu",
        uf="CE",
        hoteis=[{"id": uuid4(), **dados}],
    )

    resultado = cidade.model_dump(mode="json")

    assert len(resultado["hoteis"]) == 1
    assert resultado["hoteis"][0]["nome"] == "Hotel Central"
    assert "cidade" not in resultado["hoteis"][0]


def test_cidade_sem_hoteis():
    cidade = CidadeComHoteisSchema(
        id=uuid4(),
        nome="Quixada",
        uf="CE",
    )

    assert cidade.hoteis == []


def test_cidade_create_com_limite_territorial():
    cidade = CidadeCreateSchema(
        nome="Banabuiu",
        uf="CE",
        limite_territorial={
            "type": "Polygon",
            "coordinates": [],
        },
    )

    assert cidade.limite_territorial["type"] == "Polygon"


def test_cidade_create_sem_limite_territorial():
    cidade = CidadeCreateSchema(
        nome="Banabuiu",
        uf="CE",
    )

    assert cidade.limite_territorial is None