"""Configuracao das conexoes com PostgreSQL e MongoDB."""

from motor.motor_asyncio import AsyncIOMotorClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# Sprint 11 - RNFO06: limites de espera das conexoes.
TIMEOUT_POSTGRES_SEGUNDOS = 5
TIMEOUT_MONGODB_MS = 5000

# --- Configuracao do PostgreSQL ---

engine = create_engine(
    settings.SQLALCHEMY_DATABASE_URI,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_timeout=5,
    connect_args={
        "connect_timeout": TIMEOUT_POSTGRES_SEGUNDOS,
    },
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# --- Configuracao do MongoDB ---

mongo_client = AsyncIOMotorClient(
    settings.MONGODB_URL,
    serverSelectionTimeoutMS=TIMEOUT_MONGODB_MS,
    connectTimeoutMS=TIMEOUT_MONGODB_MS,
    socketTimeoutMS=TIMEOUT_MONGODB_MS,
)

mongo_db = mongo_client[settings.MONGODB_DB]


def get_mongo_db():
    return mongo_db