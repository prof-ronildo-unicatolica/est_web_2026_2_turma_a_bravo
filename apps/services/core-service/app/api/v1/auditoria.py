from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_admin
from app.core.database import get_mongo_db
from app.repositories.auditoria_repository import AuditoriaRepository
from app.schemas.auditoria import PaginaAuditoriaSchema
from app.services.auditoria_service import AuditoriaService

router = APIRouter(tags=["Auditoria"])


@router.get(
    "/auditoria",
    response_model=PaginaAuditoriaSchema,
    dependencies=[Depends(get_current_admin)],
)
async def consultar_auditoria(
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=20, ge=1, le=100),
    ordem: Literal["asc", "desc"] = "desc",
    operacao: str | None = None,
    responsavel: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    mongo_db=Depends(get_mongo_db),
):
    repository = AuditoriaRepository(mongo_db)
    service = AuditoriaService(repository)

    return await service.consultar(
        pagina=pagina,
        tamanho=por_pagina,
        ordem=ordem,
        operacao=operacao,
        responsavel=responsavel,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )
