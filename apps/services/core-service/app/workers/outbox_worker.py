"""Worker de publicacao e recuperacao de eventos Outbox."""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.rabbitmq import ERROS_CONEXAO, publish_event

from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.evento_outbox import EventoOutbox

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("outbox_worker")

INTERVALO_SEGUNDOS = 5
LOTE_MAXIMO = 20


def agora_utc():
    return datetime.now(timezone.utc)


def buscar_eventos_pendentes(db: Session):
    """Busca eventos pendentes com bloqueio das linhas."""

    consulta = (
        select(EventoOutbox)
        .where(EventoOutbox.status == "Pendente")
        .order_by(EventoOutbox.criado_em, EventoOutbox.id)
        .limit(LOTE_MAXIMO)
        .with_for_update(skip_locked=True)
    )

    return db.execute(consulta).scalars().all()


async def processar_lote():
    """Publica eventos pendentes e registra o resultado."""

    db = None

    try:
        db = SessionLocal()

        eventos = buscar_eventos_pendentes(db)

        for evento in eventos:
            try:
                await publish_event(
                    evento.fila,
                    evento.payload,
                )

                evento.status = "Publicado"
                evento.publicado_em = agora_utc()
                evento.ultimo_erro = None
                evento.tentativas += 1

                logger.info(
                    "Evento %s publicado na fila %s",
                    evento.id,
                    evento.fila,
                )

            except ERROS_CONEXAO as erro:
                evento.tentativas += 1
                evento.ultimo_erro = type(erro).__name__

                logger.warning(
                    "RabbitMQ indisponivel. Evento %s permanece pendente.",
                    evento.id,
                )

                # Interrompe o lote durante falhas de conexao.
                break

            except Exception as erro:
                evento.tentativas += 1
                evento.ultimo_erro = type(erro).__name__

                logger.warning(
                    "Falha no evento %s: %s",
                    evento.id,
                    type(erro).__name__,
                )

                # Uma falha individual nao impede os demais eventos.
                continue

        db.commit()

    except Exception:
        logger.exception(
            "Erro ao processar eventos Outbox"
        )

        if db is not None:
            try:
                db.rollback()

            except Exception:
                logger.exception(
                    "Falha ao executar rollback do Outbox"
                )

    finally:
        if db is not None:
            try:
                db.close()

            except Exception:
                logger.exception(
                    "Falha ao encerrar sessao do Outbox"
                )


async def main():
    """Executa continuamente o processamento dos eventos."""

    logger.info("Worker Outbox iniciado.")

    while True:
        try:
            await processar_lote()

        except asyncio.CancelledError:
            logger.info("Processamento Outbox cancelado.")
            raise

        except Exception:
            logger.exception(
                "Falha inesperada no Outbox. "
                "O processamento sera retomado."
            )

        await asyncio.sleep(INTERVALO_SEGUNDOS)


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        logger.info("Worker Outbox encerrado.")