"""Modelo de avaliacao de hotel - Sprint 9."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.tutorial import Base


class Avaliacao(Base):
    """Avaliacao realizada por um hospede apos a hospedagem."""

    __tablename__ = "avaliacoes"

    __table_args__ = (
        CheckConstraint(
            "nota >= 1 AND nota <= 5",
            name="ck_avaliacoes_nota",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    reserva_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("reservas.id"),
        nullable=False,
        unique=True,
    )

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("hoteis.id"),
        nullable=False,
        index=True,
    )

    cliente_email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    nota: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    comentario: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )