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



def test_atualizar_cidade(db_session):
    service = CidadeService(db_session)
    cidade = service.criar(nome="Banabuiu", uf="CE")

    atualizada = service.atualizar(
        cidade_id=cidade.id,
        nome="  Quixada  ",
        uf=" ce ",
    )

    assert atualizada.id == cidade.id
    assert atualizada.nome == "Quixada"
    assert atualizada.uf == "CE"
    assert service.obter(cidade.id).nome == "Quixada"


def test_atualizar_cidade_com_nome_duplicado(db_session):
    service = CidadeService(db_session)

    service.criar(nome="Fortaleza", uf="CE")
    cidade = service.criar(nome="Banabuiu", uf="CE")

    with pytest.raises(CidadeJaExisteError):
        service.atualizar(
            cidade_id=cidade.id,
            nome="  fortaleza  ",
        )

    assert service.obter(cidade.id).nome == "Banabuiu"


def test_atualizar_cidade_mantendo_proprio_nome(db_session):
    service = CidadeService(db_session)
    cidade = service.criar(nome="Banabuiu", uf="CE")

    atualizada = service.atualizar(
        cidade_id=cidade.id,
        nome="  Banabuiu  ",
    )

    assert atualizada.id == cidade.id
    assert atualizada.nome == "Banabuiu"


def test_atualizar_cidade_inexistente(db_session):
    service = CidadeService(db_session)

    with pytest.raises(CidadeNaoEncontradaError):
        service.atualizar(
            cidade_id=uuid.uuid4(),
            nome="Quixada",
        )


def test_excluir_cidade(db_session):
    service = CidadeService(db_session)
    cidade = service.criar(nome="Banabuiu", uf="CE")
    cidade_id = cidade.id

    service.excluir(cidade_id)

    assert service.listar() == []

    with pytest.raises(CidadeNaoEncontradaError):
        service.obter(cidade_id)


def test_excluir_cidade_inexistente(db_session):
    service = CidadeService(db_session)

    with pytest.raises(CidadeNaoEncontradaError):
        service.excluir(uuid.uuid4())


def test_atualizar_hotel(db_session):
    cidades = CidadeService(db_session)
    hoteis = HotelService(db_session)

    cidade = cidades.criar(nome="Banabuiu", uf="CE")

    hotel = hoteis.criar(
        nome="Hotel Central",
        cidade_id=cidade.id,
        endereco="Rua Principal, 100",
        estrelas=3,
    )

    atualizado = hoteis.atualizar(
        hotel_id=hotel.id,
        nome="  Hotel Premium  ",
        endereco="  Rua Nova, 200  ",
        estrelas=5,
        diaria="R$ 250",
    )

    assert atualizado.id == hotel.id
    assert atualizado.nome == "Hotel Premium"
    assert atualizado.endereco == "Rua Nova, 200"
    assert atualizado.estrelas == 5
    assert atualizado.diaria == "R$ 250"
    assert atualizado.cidade_id == cidade.id
    assert hoteis.obter(hotel.id).nome == "Hotel Premium"


def test_transferir_hotel_para_outra_cidade(db_session):
    cidades = CidadeService(db_session)
    hoteis = HotelService(db_session)

    cidade1 = cidades.criar(nome="Banabuiu", uf="CE")
    cidade2 = cidades.criar(nome="Quixada", uf="CE")

    hotel = hoteis.criar(
        nome="Hotel Central",
        cidade_id=cidade1.id,
        endereco="Rua Principal, 100",
        estrelas=4,
    )

    atualizado = hoteis.atualizar(
        hotel_id=hotel.id,
        cidade_id=cidade2.id,
    )

    assert atualizado.cidade_id == cidade2.id
    assert atualizado.cidade.id == cidade2.id
    assert hoteis.listar(cidade_id=cidade1.id) == []

    resultado = hoteis.listar(cidade_id=cidade2.id)

    assert len(resultado) == 1
    assert resultado[0].id == hotel.id


def test_transferir_hotel_para_cidade_inexistente(db_session):
    cidades = CidadeService(db_session)
    hoteis = HotelService(db_session)

    cidade = cidades.criar(nome="Banabuiu", uf="CE")

    hotel = hoteis.criar(
        nome="Hotel Central",
        cidade_id=cidade.id,
        endereco="Rua Principal, 100",
        estrelas=4,
    )

    with pytest.raises(CidadeNaoEncontradaError):
        hoteis.atualizar(
            hotel_id=hotel.id,
            cidade_id=uuid.uuid4(),
        )

    assert hoteis.obter(hotel.id).cidade_id == cidade.id


def test_atualizar_hotel_inexistente(db_session):
    service = HotelService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.atualizar(
            hotel_id=uuid.uuid4(),
            nome="Hotel Premium",
        )


def test_excluir_hotel(db_session):
    cidades = CidadeService(db_session)
    hoteis = HotelService(db_session)

    cidade = cidades.criar(nome="Banabuiu", uf="CE")

    hotel = hoteis.criar(
        nome="Hotel Central",
        cidade_id=cidade.id,
        endereco="Rua Principal, 100",
        estrelas=4,
    )

    hotel_id = hotel.id

    hoteis.excluir(hotel_id)

    assert hoteis.listar() == []
    assert cidades.obter(cidade.id) is not None

    with pytest.raises(HotelNaoEncontradoError):
        hoteis.obter(hotel_id)


def test_excluir_hotel_inexistente(db_session):
    service = HotelService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.excluir(uuid.uuid4())
