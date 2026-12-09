"""Schemas de avaliacao de hotel - Sprint 9."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AvaliacaoCreateSchema(BaseModel):
    """Dados enviados pelo hospede para avaliar uma reserva."""

    reserva_id: uuid.UUID
    nota: int = Field(ge=1, le=5)
    comentario: str | None = None


class AvaliacaoResponseSchema(BaseModel):
    """Dados retornados pela API de avaliacoes."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reserva_id: uuid.UUID
    hotel_id: uuid.UUID
    cliente_email: str
    nota: int
    comentario: str | None = None
    criado_em: datetime