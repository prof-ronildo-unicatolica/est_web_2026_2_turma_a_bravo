import os

# Valores ficticios exclusivos para o ambiente de testes.
os.environ.setdefault("SECRET_KEY", "test-only-not-for-production-jwt-key-example")
os.environ.setdefault("POSTGRES_PASSWORD", "test-only")
os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("RABBITMQ_URL", "amqp://localhost:5672/")

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import get_db, get_mongo_db
from app.main import app
from app.models.tutorial import Base

# Banco SQLite separado para os testes.
SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        yield db_session

    mongo_db_mock = MagicMock()
    colecao_mock = MagicMock()

    colecao_mock.bulk_write = AsyncMock()
    colecao_mock.delete_many = AsyncMock()
    colecao_mock.update_one = AsyncMock()
    colecao_mock.find_one = AsyncMock(return_value=None)

    mongo_db_mock.__getitem__.return_value = colecao_mock

    def override_get_mongo_db():
        return mongo_db_mock

    overrides_anteriores = app.dependency_overrides.copy()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_mongo_db] = override_get_mongo_db

    try:
        test_client = TestClient(
            app,
            raise_server_exceptions=False,
        )
        yield test_client
    finally:
        test_client.close()

        app.dependency_overrides.clear()
        app.dependency_overrides.update(overrides_anteriores)


@pytest.fixture
def admin_headers(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@hotel.com",
            "senha": "admin123",
        },
    )

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def cliente_headers(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "cliente@hotel.com",
            "senha": "cliente123",
        },
    )

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def admin_client(client, admin_headers):
    client.headers.update(admin_headers)
    return client