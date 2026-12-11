from datetime import datetime
from typing import Any

from pydantic import BaseModel


class RegistroAuditoriaSchema(BaseModel):
    id: str
    operacao: str | None
    responsavel: str | None
    data_hora: datetime | None
    dados: dict[str, Any]


class PaginaAuditoriaSchema(BaseModel):
    itens: list[RegistroAuditoriaSchema]
    total: int
    pagina: int
    tamanho: int
    total_paginas: int