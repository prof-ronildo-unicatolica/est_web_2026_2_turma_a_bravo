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
    summary="Consulta a trilha de auditoria",
    dependencies=[Depends(get_current_admin)],
    responses={
        401: {"description": "Token invalido ou expirado"},
        403: {"description": "Sem token ou usuario sem perfil administrador"},
    },
)
async def consultar_auditoria(
    pagina: int = Query(default=1, ge=1, le=100000),
    por_pagina: int = Query(default=20, ge=1, le=100),
    ordem: Literal["asc", "desc"] = "desc",
    operacao: str | None = None,
    responsavel: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    mongo_db=Depends(get_mongo_db),
):
    service = AuditoriaService(AuditoriaRepository(mongo_db))
    return await service.consultar(
        pagina=pagina,
        tamanho=por_pagina,
        ordem=ordem,
        operacao=operacao,
        responsavel=responsavel,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )