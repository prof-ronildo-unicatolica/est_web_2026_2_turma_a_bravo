"""Monitoramento da disponibilidade dos servicos de infraestrutura."""

import asyncio
import logging

import aio_pika
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.orm import Session
from sqlalchemy.sql import text

from app.core.config import settings
from app.core.database import get_db, get_mongo_db

router = APIRouter()
logger = logging.getLogger(__name__)

TIMEOUT_HEALTH_SEGUNDOS = 5


async def verificar_rabbitmq() -> str:
    """Verifica a disponibilidade do RabbitMQ sem reconexao infinita."""

    try:
        connection = await asyncio.wait_for(
            aio_pika.connect(
                settings.RABBITMQ_URL,
                timeout=TIMEOUT_HEALTH_SEGUNDOS,
            ),
            timeout=TIMEOUT_HEALTH_SEGUNDOS,
        )

        async with connection:
            return "healthy"

    except Exception as erro:
        logger.warning(
            "RabbitMQ indisponivel: %s",
            type(erro).__name__,
        )

        return "unhealthy"


@router.get("/health")
async def health_check(
    db: Session = Depends(get_db),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    """Verifica a disponibilidade dos servicos de infraestrutura."""

    postgres_status = "unhealthy"
    mongo_status = "unhealthy"

    # Verifica PostgreSQL.
    try:
        db.execute(text("SELECT 1"))
        postgres_status = "healthy"

    except Exception as erro:
        logger.warning(
            "PostgreSQL indisponivel: %s",
            type(erro).__name__,
        )

    # Verifica MongoDB.
    try:
        await asyncio.wait_for(
            mongo_db.command("ping"),
            timeout=TIMEOUT_HEALTH_SEGUNDOS,
        )

        mongo_status = "healthy"

    except Exception as erro:
        logger.warning(
            "MongoDB indisponivel: %s",
            type(erro).__name__,
        )

    # Verifica RabbitMQ.
    rabbitmq_status = await verificar_rabbitmq()

    servicos = {
        "postgres": postgres_status,
        "mongodb": mongo_status,
        "rabbitmq": rabbitmq_status,
    }

    if any(
        status != "healthy"
        for status in servicos.values()
    ):
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                **servicos,
            },
            headers={
                "Retry-After": "5",
            },
        )

    return {
        "status": "healthy",
        **servicos,
    }