"""Worker de processamento de eventos de auditoria."""

import asyncio
import json
import logging
from datetime import datetime, timezone

import aio_pika
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure, OperationFailure

from app.core.config import settings
from app.core.rabbitmq import conectar_rabbitmq

FILA_AUDITORIA = "audit.logs"
INTERVALO_REPROCESSAMENTO = 5
TIMEOUT_MONGODB_MS = 5000

logger = logging.getLogger("audit-worker")


async def process_message(
    message: aio_pika.IncomingMessage,
) -> None:
    """Processa eventos de auditoria com recuperacao de falhas."""

    try:
        data = json.loads(message.body.decode("utf-8"))

        if not isinstance(data, dict):
            raise ValueError("Evento de auditoria invalido")

    except (UnicodeDecodeError, ValueError, TypeError):
        logger.warning("Mensagem de auditoria invalida.")
        await message.reject(requeue=False)
        return

    async with message.process(requeue=True):
        mongo_client = None

        try:
            mongo_client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                serverSelectionTimeoutMS=TIMEOUT_MONGODB_MS,
                connectTimeoutMS=TIMEOUT_MONGODB_MS,
                socketTimeoutMS=TIMEOUT_MONGODB_MS,
            )

            db = mongo_client[settings.MONGODB_DB]
            collection = db["logs_auditoria"]

            log_document = {
                **data,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            await collection.insert_one(log_document)

            logger.info(
                "Log registrado com sucesso no MongoDB."
            )

        except (ConnectionFailure, OperationFailure) as erro:
            logger.warning(
                "Falha no MongoDB: %s. Evento sera reprocessado.",
                type(erro).__name__,
            )

            await asyncio.sleep(INTERVALO_REPROCESSAMENTO)
            raise

        finally:
            if mongo_client is not None:
                mongo_client.close()


async def main() -> None:
    """Mantem o consumidor de auditoria conectado ao RabbitMQ."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    logger.info("Conectando ao RabbitMQ.")

    connection = await conectar_rabbitmq()

    async with connection:
        channel = await connection.channel()

        await channel.set_qos(prefetch_count=10)

        queue = await channel.declare_queue(
            FILA_AUDITORIA,
            durable=True,
        )

        await queue.consume(process_message)

        logger.info(
            "Aguardando mensagens na fila %s.",
            FILA_AUDITORIA,
        )

        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        logger.info("Worker encerrado pelo usuario.")