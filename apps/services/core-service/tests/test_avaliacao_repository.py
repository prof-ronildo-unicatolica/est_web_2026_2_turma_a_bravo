"""Testes do repositorio de avaliacoes - Sprint 9."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from pydantic import ValidationError

from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.repositories.avaliacao_repository import AvaliacaoRepository
from app.schemas.avaliacao import AvaliacaoCreateSchema


def criar_quarto(db_session):
    cidade = Cidade(
        id=uuid4(),
        nome="Banabuiu",
        uf="CE",
    )
    db_session.add(cidade)
    db_session.flush()

    hotel = Hotel(
        id=uuid4(),
        nome="Hotel Teste",
        endereco="Rua Principal, 100",
        estrelas=3,
        diaria="R$ 200",
        cidade_id=cidade.id,
    )
    db_session.add(hotel)
    db_session.flush()

    quarto = Quarto(
        id=uuid4(),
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
    quarto,
    email="cliente@hotel.com",
):
    entrada = date.today() - timedelta(days=10)

    reserva = Reserva(
        id=uuid4(),
        cliente_email=email,
        quarto_id=quarto.id,
        data_entrada=entrada,
        data_saida=entrada + timedelta(days=2),
        quantidade_adultos=2,
        quantidade_criancas=0,
        valor_total=Decimal("400.00"),
        valor_diaria=Decimal("200.00"),
        status="Confirmada",
    )

    db_session.add(reserva)
    db_session.commit()
    db_session.refresh(reserva)

    return reserva


def registrar_avaliacao(
    repository,
    reserva,
    quarto,
    nota=5,
    comentario=None,
):
    return repository.create(
        reserva_id=reserva.id,
        hotel_id=quarto.hotel_id,
        cliente_email=reserva.cliente_email,
        nota=nota,
        comentario=comentario,
    )


def test_criar_avaliacao(db_session):
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)
    repository = AvaliacaoRepository(db_session)

    avaliacao = registrar_avaliacao(
        repository,
        reserva,
        quarto,
        nota=5,
        comentario="Excelente hospedagem",
    )

    assert avaliacao.id is not None
    assert avaliacao.reserva_id == reserva.id
    assert avaliacao.hotel_id == quarto.hotel_id
    assert avaliacao.cliente_email == reserva.cliente_email
    assert avaliacao.nota == 5
    assert avaliacao.comentario == "Excelente hospedagem"
    assert avaliacao.criado_em is not None


def test_consultar_avaliacao_por_reserva(db_session):
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)
    repository = AvaliacaoRepository(db_session)

    avaliacao = registrar_avaliacao(
        repository,
        reserva,
        quarto,
    )

    encontrada = repository.get_by_reserva(reserva.id)

    assert encontrada is not None
    assert encontrada.id == avaliacao.id


def test_consultar_reserva_sem_avaliacao(db_session):
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)
    repository = AvaliacaoRepository(db_session)

    assert repository.get_by_reserva(reserva.id) is None


def test_listar_avaliacoes_por_cliente(db_session):
    quarto = criar_quarto(db_session)
    repository = AvaliacaoRepository(db_session)

    reserva1 = criar_reserva(
        db_session, quarto, "cliente@hotel.com"
    )
    reserva2 = criar_reserva(
        db_session, quarto, "cliente@hotel.com"
    )
    reserva3 = criar_reserva(
        db_session, quarto, "outro@hotel.com"
    )

    registrar_avaliacao(repository, reserva1, quarto)
    registrar_avaliacao(repository, reserva2, quarto)
    registrar_avaliacao(repository, reserva3, quarto)

    avaliacoes = repository.list_by_cliente(
        "cliente@hotel.com"
    )

    assert len(avaliacoes) == 2

    assert all(
        item.cliente_email == "cliente@hotel.com"
        for item in avaliacoes
    )


def test_impedir_avaliacao_duplicada(db_session):
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)
    repository = AvaliacaoRepository(db_session)

    original = registrar_avaliacao(
        repository, reserva, quarto
    )
    original_id = original.id

    with pytest.raises(IntegrityError):
        registrar_avaliacao(
            repository, reserva, quarto
        )

    encontrada = repository.get_by_reserva(reserva.id)

    assert encontrada is not None
    assert encontrada.id == original_id
    assert repository.media_by_hotel(quarto.hotel_id) == (5.0, 1)


@pytest.mark.parametrize("nota", [0, 6])
def test_banco_rejeita_nota_invalida(db_session, nota):
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)
    repository = AvaliacaoRepository(db_session)

    with pytest.raises(IntegrityError):
        registrar_avaliacao(
            repository,
            reserva,
            quarto,
            nota=nota,
        )

    assert repository.get_by_reserva(reserva.id) is None


@pytest.mark.parametrize("nota", [0, 6])
def test_schema_rejeita_nota_invalida(nota):
    with pytest.raises(ValidationError):
        AvaliacaoCreateSchema(
            reserva_id=uuid4(),
            nota=nota,
        )


@pytest.mark.parametrize("nota", [1, 5])
def test_schema_aceita_notas_limite(nota):
    schema = AvaliacaoCreateSchema(
        reserva_id=uuid4(),
        nota=nota,
    )

    assert schema.nota == nota
    assert schema.comentario is None


def test_calcular_media_das_avaliacoes(db_session):
    quarto = criar_quarto(db_session)
    repository = AvaliacaoRepository(db_session)

    for nota in [5, 4, 5]:
        reserva = criar_reserva(db_session, quarto)

        registrar_avaliacao(
            repository,
            reserva,
            quarto,
            nota=nota,
        )

    media, total = repository.media_by_hotel(
        quarto.hotel_id
    )

    assert media == 4.7
    assert total == 3


def test_hotel_sem_avaliacoes(db_session):
    quarto = criar_quarto(db_session)
    repository = AvaliacaoRepository(db_session)

    media, total = repository.media_by_hotel(
        quarto.hotel_id
    )

    assert media is None
    assert total == 0


def test_separar_avaliacoes_por_hotel(db_session):
    quarto1 = criar_quarto(db_session)
    quarto2 = criar_quarto(db_session)
    repository = AvaliacaoRepository(db_session)

    reserva1 = criar_reserva(db_session, quarto1)
    reserva2 = criar_reserva(db_session, quarto2)

    registrar_avaliacao(
        repository, reserva1, quarto1, nota=5
    )
    registrar_avaliacao(
        repository, reserva2, quarto2, nota=3
    )

    assert repository.media_by_hotel(
        quarto1.hotel_id
    ) == (5.0, 1)

    assert repository.media_by_hotel(
        quarto2.hotel_id
    ) == (3.0, 1)