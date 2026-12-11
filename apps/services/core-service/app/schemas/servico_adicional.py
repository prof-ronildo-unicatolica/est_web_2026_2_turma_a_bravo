
import uuid
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)


TipoCobranca = Literal[
    "por_pessoa_dia",
    "por_diaria",
    "por_servico",
]

NomeServico = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
    ),
]

PrecoServico = Annotated[
    Decimal,
    Field(
        ge=Decimal("0"),
        le=Decimal("99999999.99"),
        max_digits=10,
        decimal_places=2,
    ),
]


class ServicoAdicionalCreateSchema(BaseModel):
    hotel_id: uuid.UUID
    nome: NomeServico
    descricao: str | None = Field(default=None, max_length=255)
    preco: PrecoServico
    tipo_cobranca: TipoCobranca


class ServicoAdicionalUpdateSchema(BaseModel):
    hotel_id: uuid.UUID | None = None
    nome: NomeServico | None = None
    descricao: str | None = Field(default=None, max_length=255)
    preco: PrecoServico | None = None
    tipo_cobranca: TipoCobranca | None = None


class ServicoAdicionalResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hotel_id: uuid.UUID
    nome: str
    descricao: str | None
    preco: Decimal
    tipo_cobranca: TipoCobranca
