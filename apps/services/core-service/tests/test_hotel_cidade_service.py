import uuid

import pytest

from app.services.hotel_service import (
    CidadeJaExisteError,
    CidadeNaoEncontradaError,
    CidadeService,
    HotelNaoEncontradoError,
    HotelService,
)


def test_criar_cidade(db_session):
    service = CidadeService(db_session)

    cidade = service.criar(nome="Banabuiu", uf="CE")

    assert cidade.id is not None
    assert cidade.nome == "Banabuiu"
    assert cidade.uf == "CE"


def test_cidade_duplicada(db_session):
    service = CidadeService(db_session)

    service.criar(nome="Fortaleza", uf="CE")

    with pytest.raises(CidadeJaExisteError):
        service.criar(nome="Fortaleza", uf="CE")


def test_cidade_duplicada_com_espacos(db_session):
    service = CidadeService(db_session)

    service.criar(nome="Fortaleza", uf="CE")

    with pytest.raises(CidadeJaExisteError):
        service.criar(nome="  Fortaleza  ", uf="CE")


def test_cidade_duplicada_maiusculas_minusculas(db_session):
    service = CidadeService(db_session)

    service.criar(nome="Fortaleza", uf="CE")

    with pytest.raises(CidadeJaExisteError):
        service.criar(nome="fortaleza", uf="CE")


def test_normalizar_nome_e_uf(db_session):
    service = CidadeService(db_session)

    cidade = service.criar(
        nome="  Quixada  ",
        uf="ce",
    )

    assert cidade.nome == "Quixada"
    assert cidade.uf == "CE"


def test_listar_cidades(db_session):
    service = CidadeService(db_session)

    service.criar(nome="Fortaleza", uf="CE")
    service.criar(nome="Banabuiu", uf="CE")

    cidades = service.listar()

    assert [cidade.nome for cidade in cidades] == [
        "Banabuiu",
        "Fortaleza",
    ]


def test_obter_cidade_inexistente(db_session):
    service = CidadeService(db_session)

    with pytest.raises(CidadeNaoEncontradaError):
        service.obter(uuid.uuid4())


def test_criar_hotel_com_cidade_valida(db_session):
    cidades = CidadeService(db_session)
    hoteis = HotelService(db_session)

    cidade = cidades.criar(nome="Banabuiu", uf="CE")

    hotel = hoteis.criar(
        nome="  Hotel Central  ",
        cidade_id=cidade.id,
        endereco="Rua Principal, 100",
        estrelas=4,
        diaria="R$ 150",
    )

    assert hotel.id is not None
    assert hotel.nome == "Hotel Central"
    assert hotel.cidade_id == cidade.id
    assert hotel.diaria == "R$ 150"


def test_criar_hotel_com_cidade_inexistente(db_session):
    service = HotelService(db_session)

    with pytest.raises(CidadeNaoEncontradaError):
        service.criar(
            nome="Hotel Fantasma",
            cidade_id=uuid.uuid4(),
            endereco="Rua Principal, 100",
            estrelas=3,
        )

    assert service.listar() == []


def test_listar_hoteis_com_filtro(db_session):
    cidades = CidadeService(db_session)
    hoteis = HotelService(db_session)

    cidade1 = cidades.criar(nome="Banabuiu", uf="CE")
    cidade2 = cidades.criar(nome="Quixada", uf="CE")

    hotel1 = hoteis.criar(
        nome="Hotel Banabuiu",
        cidade_id=cidade1.id,
        endereco="Rua Principal, 100",
        estrelas=4,
    )

    hoteis.criar(
        nome="Hotel Quixada",
        cidade_id=cidade2.id,
        endereco="Rua Central, 200",
        estrelas=3,
    )

    assert len(hoteis.listar()) == 2

    resultado = hoteis.listar(cidade_id=cidade1.id)

    assert len(resultado) == 1
    assert resultado[0].id == hotel1.id


def test_filtrar_hoteis_por_cidade_inexistente(db_session):
    service = HotelService(db_session)

    with pytest.raises(CidadeNaoEncontradaError):
        service.listar(cidade_id=uuid.uuid4())


def test_listar_hoteis_de_cidade_sem_hoteis(db_session):
    cidades = CidadeService(db_session)
    hoteis = HotelService(db_session)

    cidade = cidades.criar(nome="Banabuiu", uf="CE")

    assert hoteis.listar(cidade_id=cidade.id) == []


def test_obter_hotel_inexistente(db_session):
    service = HotelService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.obter(uuid.uuid4())
