"""Testes do AvaliacaoService - Sprint 9 (RFO12). Nao precisam de Docker."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.core.exceptions import (
    ConflitoError,
    RecursoNaoEncontradoError,
    RegraDeNegocioError,
)
from app.models.avaliacao import Avaliacao
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.schemas.avaliacao import AvaliacaoCreateSchema
from app.services.avaliacao_service import AvaliacaoService

EMAIL = "cliente@hotel.com"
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
    """dias_saida e a data de check-out em relacao a hoje (negativo = passado)."""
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


def dados(reserva, nota=5, comentario=None):
    return AvaliacaoCreateSchema(reserva_id=reserva.id, nota=nota, comentario=comentario)


@pytest.fixture
def service(db_session):
    return AvaliacaoService(db_session)


def test_avalia_reserva_confirmada_depois_do_checkout(service, db_session):
    quarto = criar_quarto(db_session)
    reserva = criar_reserva(db_session, quarto)

    avaliacao = service.avaliar(EMAIL, dados(reserva, nota=4, comentario="Otimo"))

    assert avaliacao.id is not None
    assert avaliacao.reserva_id == reserva.id
    assert avaliacao.hotel_id == quarto.hotel_id  # o hotel vem do Quarto
    assert avaliacao.cliente_email == EMAIL
    assert avaliacao.nota == 4
    assert avaliacao.comentario == "Otimo"


def test_checkout_ontem_ja_pode_avaliar(service, db_session):
    reserva = criar_reserva(db_session, criar_quarto(db_session), dias_saida=-1)

    avaliacao = service.avaliar(EMAIL, dados(reserva))

    assert avaliacao.nota == 5


@pytest.mark.parametrize("comentario", [None, "", "   "])
def test_comentario_vazio_vira_nulo(service, db_session, comentario):
    reserva = criar_reserva(db_session, criar_quarto(db_session))

    avaliacao = service.avaliar(EMAIL, dados(reserva, comentario=comentario))

    assert avaliacao.comentario is None


def test_comentario_tem_espacos_removidos(service, db_session):
    reserva = criar_reserva(db_session, criar_quarto(db_session))

    avaliacao = service.avaliar(EMAIL, dados(reserva, comentario="  Muito bom  "))

    assert avaliacao.comentario == "Muito bom"


def test_reserva_inexistente_levanta_404(service):
    pedido = AvaliacaoCreateSchema(reserva_id=uuid.uuid4(), nota=5)

    with pytest.raises(RecursoNaoEncontradoError) as exc:
        service.avaliar(EMAIL, pedido)

    assert exc.value.codigo == "reserva_nao_encontrada"


def test_reserva_de_outro_usuario_levanta_404(service, db_session):
    reserva = criar_reserva(db_session, criar_quarto(db_session), email="dono@hotel.com")
    pedido = dados(reserva)

    with pytest.raises(RecursoNaoEncontradoError) as exc:
        service.avaliar("intruso@hotel.com", pedido)

    assert exc.value.codigo == "reserva_nao_encontrada"
    assert db_session.query(Avaliacao).count() == 0


@pytest.mark.parametrize("status", ["Pendente", "Processando", "Cancelada"])
def test_so_reserva_confirmada_pode_ser_avaliada(service, db_session, status):
    reserva = criar_reserva(db_session, criar_quarto(db_session), status=status)
    pedido = dados(reserva)

    with pytest.raises(RegraDeNegocioError) as exc:
        service.avaliar(EMAIL, pedido)

    assert exc.value.codigo == "reserva_nao_confirmada"
    assert db_session.query(Avaliacao).count() == 0


@pytest.mark.parametrize("dias_saida", [0, 1, 30])
def test_checkout_hoje_ou_no_futuro_levanta_422(service, db_session, dias_saida):
    reserva = criar_reserva(db_session, criar_quarto(db_session), dias_saida=dias_saida)
    pedido = dados(reserva)

    with pytest.raises(RegraDeNegocioError) as exc:
        service.avaliar(EMAIL, pedido)

    assert exc.value.codigo == "estadia_nao_concluida"
    assert db_session.query(Avaliacao).count() == 0


def test_reserva_ja_avaliada_levanta_409(service, db_session):
    reserva = criar_reserva(db_session, criar_quarto(db_session))
    service.avaliar(EMAIL, dados(reserva, nota=5))
    segunda = dados(reserva, nota=1)

    with pytest.raises(ConflitoError) as exc:
        service.avaliar(EMAIL, segunda)

    assert exc.value.codigo == "reserva_ja_avaliada"
    avaliacoes = db_session.query(Avaliacao).all()
    assert len(avaliacoes) == 1
    assert avaliacoes[0].nota == 5  # a primeira nota continua valendo


def test_listar_devolve_so_as_avaliacoes_do_cliente(service, db_session):
    quarto = criar_quarto(db_session)
    primeira = criar_reserva(db_session, quarto)
    segunda = criar_reserva(db_session, quarto, dias_saida=-10)
    de_outro = criar_reserva(db_session, quarto, email="outro@hotel.com")
    service.avaliar(EMAIL, dados(primeira, nota=5))
    service.avaliar(EMAIL, dados(segunda, nota=3))
    service.avaliar("outro@hotel.com", dados(de_outro, nota=1))

    minhas = service.listar_do_cliente(EMAIL)

    assert sorted(a.nota for a in minhas) == [3, 5]
    assert all(a.cliente_email == EMAIL for a in minhas)


def test_listar_sem_avaliacoes_devolve_lista_vazia(service):
    assert service.listar_do_cliente(EMAIL) == []