"""Testes complementares de autenticacao e autorizacao (JWT + RBAC)."""

import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings

BASE = "/api/v1"
ID = str(uuid.uuid4())


def _token(sub="cliente@hotel.com", segredo=None, expira_em=timedelta(minutes=5)):
    dados = {"exp": datetime.now(timezone.utc) + expira_em}
    if sub is not None:
        dados["sub"] = sub
    return jwt.encode(
        dados, segredo or settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )


def _h(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- tokens invalidos ----------
def test_token_expirado_retorna_401(client):
    r = client.get(f"{BASE}/auth/me", headers=_h(_token(expira_em=timedelta(minutes=-5))))
    assert r.status_code == 401


def test_token_assinado_com_outra_chave_retorna_401(client):
    r = client.get(f"{BASE}/auth/me", headers=_h(_token(segredo="x" * 40)))
    assert r.status_code == 401


def test_token_sem_sub_retorna_401(client):
    r = client.get(f"{BASE}/auth/me", headers=_h(_token(sub=None)))
    assert r.status_code == 401


def test_token_de_usuario_inexistente_retorna_401(client):
    r = client.get(f"{BASE}/auth/me", headers=_h(_token(sub="fantasma@x.com")))
    assert r.status_code == 401


def test_token_lixo_retorna_401(client):
    r = client.get(f"{BASE}/auth/me", headers=_h("isso.nao.e-jwt"))
    assert r.status_code == 401


def test_resposta_401_tem_header_www_authenticate(client):
    r = client.get(f"{BASE}/auth/me", headers=_h("lixo"))
    assert r.headers.get("www-authenticate") == "Bearer"


def test_esquema_diferente_de_bearer_e_bloqueado(client):
    r = client.get(f"{BASE}/auth/me", headers={"Authorization": "Basic abc123"})
    assert r.status_code in (401, 403)


def test_token_valido_de_cliente_e_aceito(client):
    r = client.get(f"{BASE}/auth/me", headers=_h(_token()))
    assert r.status_code == 200
    assert r.json()["email"] == "cliente@hotel.com"


# ---------- login ----------
def test_login_email_inexistente_retorna_401(client):
    r = client.post(f"{BASE}/auth/login", json={"email": "no@x.com", "senha": "123456"})
    assert r.status_code == 401


def test_login_sem_senha_retorna_422(client):
    r = client.post(f"{BASE}/auth/login", json={"email": "admin@hotel.com"})
    assert r.status_code == 422


def test_login_corpo_vazio_retorna_422(client):
    assert client.post(f"{BASE}/auth/login", json={}).status_code == 422


def test_token_do_login_contem_sub_e_exp(client):
    r = client.post(
        f"{BASE}/auth/login", json={"email": "admin@hotel.com", "senha": "admin123"}
    )
    dados = jwt.decode(
        r.json()["access_token"], settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
    )
    assert dados["sub"] == "admin@hotel.com"
    assert "exp" in dados


# ---------- register ----------
def _novo(**extra):
    dados = {"nome": "Fulano", "email": f"{uuid.uuid4().hex[:8]}@x.com", "senha": "segredo123"}
    dados.update(extra)
    return dados


def test_register_sucesso_nao_expoe_senha_e_nao_cria_admin(client):
    r = client.post(f"{BASE}/auth/register", json=_novo())
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["is_admin"] is False
    assert "senha" not in corpo


def test_register_email_duplicado_retorna_409(client):
    dados = _novo()
    assert client.post(f"{BASE}/auth/register", json=dados).status_code == 201
    assert client.post(f"{BASE}/auth/register", json=dados).status_code == 409


@pytest.mark.parametrize(
    "extra",
    [{"senha": "123"}, {"nome": ""}, {"email": "ab"}],
)
def test_register_dados_invalidos_retorna_422(client, extra):
    assert client.post(f"{BASE}/auth/register", json=_novo(**extra)).status_code == 422


# ---------- autorizacao (RBAC) ----------
ROTAS_ADMIN = [
    ("post", "/hoteis"),
    ("put", f"/hoteis/{ID}"),
    ("delete", f"/hoteis/{ID}"),
    ("post", "/cidades"),
    ("put", f"/cidades/{ID}"),
    ("delete", f"/cidades/{ID}"),
    ("post", "/quartos"),
    ("put", f"/quartos/{ID}"),
    ("delete", f"/quartos/{ID}"),
    ("post", "/comodidades"),
    ("post", "/tarifas-temporada"),
    ("post", "/servicos-adicionais"),
    ("get", "/auditoria"),
    ("get", "/auth/admin/verificacao"),
]


@pytest.mark.parametrize("metodo,rota", ROTAS_ADMIN)
def test_rota_admin_sem_token_e_bloqueada(client, metodo, rota):
    r = getattr(client, metodo)(f"{BASE}{rota}")
    assert r.status_code in (401, 403)


@pytest.mark.parametrize("metodo,rota", ROTAS_ADMIN)
def test_rota_admin_com_cliente_retorna_403(client, cliente_headers, metodo, rota):
    kwargs = {} if metodo in ("get", "delete") else {"json": {}}
    r = getattr(client, metodo)(f"{BASE}{rota}", headers=cliente_headers, **kwargs)
    assert r.status_code == 403


ROTAS_AUTENTICADAS = [
    ("get", "/reservas"),
    ("get", f"/reservas/{ID}"),
    ("post", f"/reservas/{ID}/cancelar"),
    ("get", "/avaliacoes/minhas"),
]


@pytest.mark.parametrize("metodo,rota", ROTAS_AUTENTICADAS)
def test_rota_autenticada_sem_token_e_bloqueada(client, metodo, rota):
    assert getattr(client, metodo)(f"{BASE}{rota}").status_code in (401, 403)