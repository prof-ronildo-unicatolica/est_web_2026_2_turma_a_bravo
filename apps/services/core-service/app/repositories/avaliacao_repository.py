"""Repositorio de avaliacoes de hoteis - Sprint 9."""

from __future__ import annotations

import uuid

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.avaliacao import Avaliacao


class AvaliacaoRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        reserva_id: uuid.UUID,
        hotel_id: uuid.UUID,
        cliente_email: str,
        nota: int,
        comentario: str | None = None,
    ) -> Avaliacao:
        avaliacao = Avaliacao(
            reserva_id=reserva_id,
            hotel_id=hotel_id,
            cliente_email=cliente_email,
            nota=nota,
            comentario=comentario,
        )

        self.db.add(avaliacao)

        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(avaliacao)

        return avaliacao

    def get_by_reserva(
        self,
        reserva_id: uuid.UUID,
    ) -> Avaliacao | None:
        return (
            self.db.query(Avaliacao)
            .filter(Avaliacao.reserva_id == reserva_id)
            .first()
        )

    def list_by_cliente(
        self,
        cliente_email: str,
    ) -> list[Avaliacao]:
        return (
            self.db.query(Avaliacao)
            .filter(Avaliacao.cliente_email == cliente_email)
            .order_by(Avaliacao.criado_em.desc())
            .all()
        )

    def media_by_hotel(
        self,
        hotel_id: uuid.UUID,
    ) -> tuple[float | None, int]:
        media, total = (
            self.db.query(
                func.avg(Avaliacao.nota),
                func.count(Avaliacao.id),
            )
            .filter(Avaliacao.hotel_id == hotel_id)
            .one()
        )

        if media is None:
            return None, 0

        return round(float(media), 1), int(total)