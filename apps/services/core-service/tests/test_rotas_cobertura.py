"""Testes de rotas com cobertura insuficiente: reservas, avaliacoes, sobre e health."""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

from app.api.deps import get_current_user
from app.core.database import get_db, get_mongo_db
from app.main import app
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from unittest.mock import AsyncMock, MagicMock, patch

BASE = "/api/v1"


def _usuario(email="cliente@hotel.com", admin=False):
    app.dependency_overrides[get_current_user] = lambda: {
        "email": email,
        "nome": "Teste",
        "is_admin": admin,
    }


def _quarto(db):
    cidade = Cidade(id=uuid.uuid4(), nome="Banabuiu", uf="CE")
    db.add(cidade)
    db.flush()
    hotel = Hotel(
        id=uuid.uuid4(), nome="Hotel T", endereco="Rua 1", estrelas=3,
        diaria="R$ 200", cidade_id=cidade.id,
    )
    db.add(hotel)
    db.flush()
    quarto = Quarto(
        id=uuid.uuid4(), hotel_id=hotel.id, tipo="Standard",
        preco_diaria=Decimal("200.00"), max_adultos=2, max_criancas=0,
    )
    db.add(quarto)
    db.commit()
    return quarto


def _reserva(db, quarto, email="cliente@hotel.com", status="Confirmada"):
    entrada = date.today() + timedelta(days=10)
    r = Reserva(
        id=uuid.uuid4(), cliente_email=email, quarto_id=quarto.id,
        data_entrada=entrada, data_saida=entrada + timedelta(days=2),
        quantidade_adultos=2, quantidade_criancas=0,
        valor_total=Decimal("400.00"), valor_diaria=Decimal("200.00"),
        status=status, nao_reembolsavel=False,
    )
    db.add(r)
    db.commit()
    return r


# ---------- reservas ----------
def test_listar_reservas_retorna_apenas_as_do_usuario(client, db_session):
    q = _quarto(db_session)
    minha = _reserva(db_session, q)
    _reserva(db_session, q, email="outro@x.com")
    _usuario()
    r = client.get(f"{BASE}/reservas")
    assert r.status_code == 200
    assert [x["id"] for x in r.json()] == [str(minha.id)]


def test_consultar_reserva_propria(client, db_session):
    reserva = _reserva(db_session, _quarto(db_session))
    _usuario()
    r = client.get(f"{BASE}/reservas/{reserva.id}")
    assert r.status_code == 200
    assert r.json()["id"] == str(reserva.id)


def test_consultar_reserva_de_outro_usuario_retorna_404(client, db_session):
    reserva = _reserva(db_session, _quarto(db_session), email="outro@x.com")
    _usuario()
    assert client.get(f"{BASE}/reservas/{reserva.id}").status_code == 404


def test_admin_consulta_reserva_de_qualquer_usuario(client, db_session):
    reserva = _reserva(db_session, _quarto(db_session), email="outro@x.com")
    _usuario("admin@hotel.com", admin=True)
    assert client.get(f"{BASE}/reservas/{reserva.id}").status_code == 200


def test_consultar_reserva_inexistente_retorna_404(client):
    _usuario()
    assert client.get(f"{BASE}/reservas/{uuid.uuid4()}").status_code == 404


def test_consultar_reserva_com_id_invalido_retorna_422(client):
    _usuario()
    assert client.get(f"{BASE}/reservas/nao-e-uuid").status_code == 422


def test_solicitar_reserva_quarto_inexistente(client):
    _usuario()
    entrada = date.today() + timedelta(days=5)
    r = client.post(
        f"{BASE}/reservas",
        json={
            "quarto_id": str(uuid.uuid4()),
            "data_entrada": entrada.isoformat(),
            "data_saida": (entrada + timedelta(days=2)).isoformat(),
            "quantidade_adultos": 2,
            "idades_criancas": [],
            "nao_reembolsavel": False,
        },
    )
    assert r.status_code in (404, 422)


def test_solicitar_reserva_corpo_vazio_retorna_422(client):
    _usuario()
    assert client.post(f"{BASE}/reservas", json={}).status_code == 422


def test_cancelar_reserva_inexistente(client):
    _usuario()
    r = client.post(f"{BASE}/reservas/{uuid.uuid4()}/cancelar")
    assert r.status_code in (404, 422)


# ---------- avaliacoes ----------
def test_minhas_avaliacoes_vazio_para_usuario_novo(client):
    _usuario("novo@x.com")
    r = client.get(f"{BASE}/avaliacoes/minhas")
    assert r.status_code == 200
    assert r.json() == []


def test_criar_avaliacao_sem_corpo_retorna_422(client):
    _usuario()
    assert client.post(f"{BASE}/avaliacoes", json={}).status_code == 422


# ---------- sobre / raiz / erro ----------
def test_raiz_responde_200(client):
    assert client.get("/").status_code == 200


def test_professor_inexistente_retorna_404(client):
    assert client.get(f"{BASE}/sobre/professores/{uuid.uuid4()}").status_code == 404


def test_rota_inexistente_retorna_404(client):
    assert client.get(f"{BASE}/nao-existe").status_code == 404


def test_metodo_nao_permitido_retorna_405(client):
    assert client.delete(f"{BASE}/auth/login").status_code == 405


def test_erro_inesperado_retorna_500_sem_vazar_detalhes(client):
    r = client.get(f"{BASE}/debug/error")
    assert r.status_code == 500
    assert "gateway" not in r.text


# ---------- health ----------
import pytest  # noqa: E402


@pytest.fixture
def rabbit_ok():
    """Simula o RabbitMQ disponivel (nao existe broker no CI)."""
    canal = MagicMock()
    canal.close = AsyncMock()

    conexao = MagicMock()
    conexao.close = AsyncMock()
    conexao.channel = AsyncMock(return_value=canal)
    conexao.__aenter__ = AsyncMock(return_value=conexao)
    conexao.__aexit__ = AsyncMock(return_value=False)

    with patch("aio_pika.connect", AsyncMock(return_value=conexao)), patch(
        "aio_pika.connect_robust", AsyncMock(return_value=conexao)
    ):
        yield

def _mongo(ping):
    m = MagicMock()
    m.command = ping
    return m


def test_health_saudavel(client, rabbit_ok):
    app.dependency_overrides[get_mongo_db] = lambda: _mongo(AsyncMock(return_value={"ok": 1}))
    r = client.get(f"{BASE}/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_health_mongo_fora_retorna_503(client, rabbit_ok):
    app.dependency_overrides[get_mongo_db] = lambda: _mongo(AsyncMock(side_effect=RuntimeError("off")))
    r = client.get(f"{BASE}/health")
    assert r.status_code == 503


def test_health_postgres_fora_retorna_503(client, rabbit_ok):
    quebrado = MagicMock()
    quebrado.execute.side_effect = RuntimeError("pg off")
    app.dependency_overrides[get_db] = lambda: quebrado
    app.dependency_overrides[get_mongo_db] = lambda: _mongo(AsyncMock(return_value={"ok": 1}))
    assert client.get(f"{BASE}/health").status_code == 503