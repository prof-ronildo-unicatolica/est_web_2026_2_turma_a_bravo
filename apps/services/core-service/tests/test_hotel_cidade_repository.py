from uuid import uuid4

from sqlalchemy import event

from app.repositories.cidade_repository import CidadeRepository
from app.repositories.hotel_repository import HotelRepository


def test_criar_cidade(db_session):
    repo = CidadeRepository(db_session)

    cidade = repo.create(nome="Banabuiu", uf="CE")

    assert cidade.id is not None
    assert cidade.nome == "Banabuiu"
    assert cidade.uf == "CE"


def test_listar_cidades(db_session):
    repo = CidadeRepository(db_session)

    repo.create(nome="Quixada", uf="CE")
    repo.create(nome="Banabuiu", uf="CE")

    cidades = repo.list()

    assert len(cidades) == 2
    assert cidades[0].nome == "Banabuiu"
    assert cidades[1].nome == "Quixada"


def test_consultar_cidade_por_id(db_session):
    repo = CidadeRepository(db_session)

    cidade = repo.create(nome="Fortaleza", uf="CE")

    resultado = repo.get_by_id(cidade.id)

    assert resultado is not None
    assert resultado.id == cidade.id


def test_consultar_cidade_inexistente(db_session):
    repo = CidadeRepository(db_session)

    assert repo.get_by_id(uuid4()) is None


def test_criar_hotel(db_session):
    cidade_repo = CidadeRepository(db_session)
    hotel_repo = HotelRepository(db_session)

    cidade = cidade_repo.create(nome="Banabuiu", uf="CE")

    hotel = hotel_repo.create(
        nome="Hotel Central",
        cidade_id=cidade.id,
        endereco="Rua Principal, 100",
        estrelas=4,
        diaria="R$ 150",
    )

    assert hotel.id is not None
    assert hotel.nome == "Hotel Central"
    assert hotel.cidade_id == cidade.id
    assert hotel.estrelas == 4
    assert hotel.diaria == "R$ 150"


def test_listar_hoteis(db_session):
    cidade_repo = CidadeRepository(db_session)
    hotel_repo = HotelRepository(db_session)

    cidade = cidade_repo.create(nome="Banabuiu", uf="CE")

    hotel_repo.create(
        nome="Hotel Sol",
        cidade_id=cidade.id,
        endereco="Rua A, 100",
        estrelas=3,
    )

    hotel_repo.create(
        nome="Hotel Central",
        cidade_id=cidade.id,
        endereco="Rua B, 200",
        estrelas=4,
    )

    hoteis = hotel_repo.list()

    assert len(hoteis) == 2
    assert hoteis[0].nome == "Hotel Central"
    assert hoteis[1].nome == "Hotel Sol"


def test_listar_hoteis_por_cidade(db_session):
    cidade_repo = CidadeRepository(db_session)
    hotel_repo = HotelRepository(db_session)

    cidade1 = cidade_repo.create(nome="Banabuiu", uf="CE")
    cidade2 = cidade_repo.create(nome="Quixada", uf="CE")

    hotel_repo.create(
        nome="Hotel Banabuiu",
        cidade_id=cidade1.id,
        endereco="Rua A, 100",
        estrelas=3,
    )

    hotel_repo.create(
        nome="Hotel Quixada",
        cidade_id=cidade2.id,
        endereco="Rua B, 200",
        estrelas=4,
    )

    hoteis = hotel_repo.list_by_cidade(cidade1.id)

    assert len(hoteis) == 1
    assert hoteis[0].nome == "Hotel Banabuiu"
    assert hoteis[0].cidade_id == cidade1.id

    assert len(hotel_repo.list(cidade_id=cidade1.id)) == 1


def test_consultar_hotel_por_id(db_session):
    cidade_repo = CidadeRepository(db_session)
    hotel_repo = HotelRepository(db_session)

    cidade = cidade_repo.create(nome="Fortaleza", uf="CE")

    hotel = hotel_repo.create(
        nome="Hotel Praia",
        cidade_id=cidade.id,
        endereco="Avenida Beira Mar, 100",
        estrelas=5,
    )

    resultado = hotel_repo.get_by_id(hotel.id)

    assert resultado is not None
    assert resultado.id == hotel.id
    assert resultado.cidade.nome == "Fortaleza"


def test_consultar_hotel_inexistente(db_session):
    repo = HotelRepository(db_session)

    assert repo.get_by_id(uuid4()) is None


def test_listar_hoteis_sem_consultas_n_mais_1(db_session):
    cidade_repo = CidadeRepository(db_session)
    hotel_repo = HotelRepository(db_session)

    cidade1 = cidade_repo.create(nome="Banabuiu", uf="CE")
    cidade2 = cidade_repo.create(nome="Quixada", uf="CE")

    hotel_repo.create(
        nome="Hotel Central",
        cidade_id=cidade1.id,
        endereco="Rua A, 100",
        estrelas=3,
    )

    hotel_repo.create(
        nome="Hotel Sol",
        cidade_id=cidade2.id,
        endereco="Rua B, 200",
        estrelas=4,
    )

    db_session.expunge_all()

    consultas = []
    engine = db_session.get_bind()

    def registrar_consulta(
        conn, cursor, statement, parameters, context, executemany
    ):
        if statement.lstrip().upper().startswith("SELECT"):
            consultas.append(statement)

    event.listen(
        engine,
        "before_cursor_execute",
        registrar_consulta,
    )

    try:
        hoteis = hotel_repo.list()
        nomes_cidades = [hotel.cidade.nome for hotel in hoteis]

        assert len(hoteis) == 2
        assert set(nomes_cidades) == {"Banabuiu", "Quixada"}
        assert len(consultas) == 1

    finally:
        event.remove(
            engine,
            "before_cursor_execute",
            registrar_consulta,
        )