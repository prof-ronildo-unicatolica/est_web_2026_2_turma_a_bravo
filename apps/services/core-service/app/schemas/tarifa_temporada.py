
import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)


NomeTarifa = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
    ),
]

PercentualAjuste = Annotated[
    Decimal,
    Field(
        ge=Decimal("-100"),
        le=Decimal("999.99"),
        decimal_places=2,
    ),
]


class TarifaTemporadaCreateSchema(BaseModel):
    hotel_id: uuid.UUID
    nome: NomeTarifa
    data_inicio: date
    data_fim: date
    percentual_ajuste: PercentualAjuste

    @model_validator(mode="after")
    def validar_periodo(self):
        if self.data_fim < self.data_inicio:
            raise ValueError(
                "A data final não pode ser anterior à inicial."
            )
        return self


class TarifaTemporadaUpdateSchema(BaseModel):
    hotel_id: uuid.UUID | None = None
    nome: NomeTarifa | None = None
    data_inicio: date | None = None
    data_fim: date | None = None
    percentual_ajuste: PercentualAjuste | None = None


class TarifaTemporadaResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hotel_id: uuid.UUID
    nome: str
    data_inicio: date
    data_fim: date
    percentual_ajuste: Decimal
