from unittest.mock import AsyncMock, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.api.v1.auditoria import router
from app.core.database import get_mongo_db
from app.core.exceptions import registrar_handlers


def criar_cliente(is_admin):
    app = FastAPI()
    registrar_handlers(app)
    app.include_router(router)

    mongo = MagicMock()
    collection = mongo["logs_auditoria"]
    collection.count_documents = AsyncMock(return_value=0)
    cursor = collection.find.return_value
    cursor.sort.return_value = cursor
    cursor.skip.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.to_list = AsyncMock(return_value=[])

    app.dependency_overrides[get_mongo_db] = lambda: mongo

    if is_admin is not None:
        app.dependency_overrides[get_current_user] = lambda: {
            "email": "usuario@hotel.com",
            "is_admin": is_admin,
        }

    return TestClient(app)


def test_auditoria_permite_administrador():
    client = criar_cliente(True)
    resposta = client.get("/auditoria")
    assert resposta.status_code == 200
    assert resposta.json()["itens"] == []


def test_auditoria_bloqueia_cliente():
    client = criar_cliente(False)
    assert client.get("/auditoria").status_code == 403


def test_auditoria_exige_autenticacao():
    client = criar_cliente(None)
    assert client.get("/auditoria").status_code in (401, 403)


def test_auditoria_rejeita_pagina_invalida():
    client = criar_cliente(True)
    assert client.get("/auditoria?pagina=0").status_code == 422


def test_auditoria_rejeita_limite_excessivo():
    client = criar_cliente(True)
    assert client.get("/auditoria?por_pagina=101").status_code == 422


def test_auditoria_rejeita_periodo_invertido():
    client = criar_cliente(True)
    resposta = client.get(
        "/auditoria?data_inicio=2026-12-07&data_fim=2026-12-01"
    )
    assert resposta.status_code == 422


def test_auditoria_respeita_paginacao():
    client = criar_cliente(True)
    resposta = client.get("/auditoria?pagina=2&por_pagina=10")
    assert resposta.status_code == 200
    assert resposta.json()["pagina"] == 2
    assert resposta.json()["tamanho"] == 10
