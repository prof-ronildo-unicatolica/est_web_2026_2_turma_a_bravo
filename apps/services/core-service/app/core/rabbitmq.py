"""Conexao e publicacao de eventos no RabbitMQ."""

import asyncio
import json
import logging

import aio_pika
from aio_pika.exceptions import AMQPConnectionError

from app.core.config import settings

logger = logging.getLogger(__name__)

TIMEOUT_CONEXAO = 5
INTERVALO_RECONEXAO = 5
TIMEOUT_PUBLICACAO = 5

ERROS_CONEXAO = (
    AMQPConnectionError,
    OSError,
    asyncio.TimeoutError,
    TimeoutError,
)


async def conectar_rabbitmq():
    """Conecta workers ao RabbitMQ com recuperacao automatica."""

    while True:
        try:
            connection = await aio_pika.connect_robust(
                settings.RABBITMQ_URL,
                timeout=TIMEOUT_CONEXAO,
                reconnect_interval=INTERVALO_RECONEXAO,
            )

            logger.info(
                "Conexao com RabbitMQ estabelecida."
            )

            return connection

        except ERROS_CONEXAO:
            logger.warning(
                "RabbitMQ indisponivel. Nova tentativa em %s segundos.",
                INTERVALO_RECONEXAO,
            )

            await asyncio.sleep(INTERVALO_RECONEXAO)


async def publish_event(queue_name: str, event_data: dict):
    """Publica um evento persistente com tempo de espera limitado."""

    message_body = json.dumps(event_data).encode("utf-8")

    async def publicar():
        connection = await aio_pika.connect(
            settings.RABBITMQ_URL,
            timeout=TIMEOUT_CONEXAO,
        )

        async with connection:
            channel = await connection.channel(
                publisher_confirms=True,
            )

            queue = await channel.declare_queue(
                queue_name,
                durable=True,
            )

            await channel.default_exchange.publish(
                aio_pika.Message(
                    body=message_body,
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                ),
                routing_key=queue.name,
                timeout=TIMEOUT_PUBLICACAO,
            )

    try:
        await asyncio.wait_for(
            publicar(),
            timeout=TIMEOUT_CONEXAO + TIMEOUT_PUBLICACAO,
        )

    except ERROS_CONEXAO as erro:
        logger.warning(
            "Falha de conexao durante a publicacao: %s",
            type(erro).__name__,
        )

        raise AMQPConnectionError(
            "RabbitMQ temporariamente indisponivel"
        ) from erro