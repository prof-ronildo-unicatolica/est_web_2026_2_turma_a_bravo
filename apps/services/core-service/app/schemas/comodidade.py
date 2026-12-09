
import uuid
from typing import Annotated, List, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)


NomeComodidade = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=80,
    ),
]


class ComodidadeBaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nome: str = Field(..., min_length=1, max_length=80)
    descricao: Optional[str] = Field(None, max_length=255)


class ComodidadeCreateSchema(ComodidadeBaseSchema):
    nome: NomeComodidade


class ComodidadeUpdateSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nome: Optional[NomeComodidade] = None
    descricao: Optional[str] = Field(None, max_length=255)

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, valor):
        if valor is None:
            raise ValueError("O nome não pode ser nulo.")
        return valor


class ComodidadeResponseSchema(ComodidadeBaseSchema):
    id: uuid.UUID


class HotelComodidadesUpdateSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    comodidade_ids: List[uuid.UUID]

    @field_validator("comodidade_ids")
    @classmethod
    def validar_ids_duplicados(cls, valores):
        if len(valores) != len(set(valores)):
            raise ValueError(
                "A lista de comodidades não pode conter IDs duplicados."
            )
        return valores


class HotelComComodidadesResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str
    comodidades: List[ComodidadeResponseSchema]
