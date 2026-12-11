import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.cidade import (
    CidadeCreateSchema as CidadeCreateBaseSchema,
)
from app.schemas.cidade import (
    CidadeResponseSchema as CidadeBaseSchema,
)
from app.schemas.cidade import (
    CidadeUpdateSchema as CidadeUpdateBaseSchema,
)


class CidadeCreateSchema(CidadeCreateBaseSchema):
    status: str | None = "Ativa"


class CidadeUpdateSchema(CidadeUpdateBaseSchema):
    status: str | None = None


class CidadeResponseSchema(CidadeBaseSchema):
    hoteis: int = 0
    status: str = "Ativa"


class HotelCreateSchema(BaseModel):
    nome: str = Field(..., min_length=2, max_length=100)
    endereco: str = Field(..., min_length=2, max_length=150)
    estrelas: int = Field(..., ge=1, le=5)
    cidade_id: uuid.UUID
    status: str | None = "Ativo"
    diaria: str | None = Field(default="R$ 0", max_length=50)


class HotelUpdateSchema(BaseModel):
    nome: str | None = Field(
        default=None, min_length=2, max_length=100
    )
    endereco: str | None = Field(
        default=None, min_length=2, max_length=150
    )
    estrelas: int | None = Field(default=None, ge=1, le=5)
    cidade_id: uuid.UUID | None = None
    status: str | None = None
    diaria: str | None = Field(default=None, max_length=50)


class HotelResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str
    endereco: str
    estrelas: int
    cidade_id: uuid.UUID
    cidade_nome: str | None = None
    cidade: CidadeBaseSchema
    status: str = "Ativo"
    diaria: str = "R$ 0"
    media_avaliacoes: float | None = None
    total_avaliacoes: int = 0