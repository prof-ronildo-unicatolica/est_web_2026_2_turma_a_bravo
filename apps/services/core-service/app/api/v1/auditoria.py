from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.errors import PyMongoError

from app.api.deps import get_current_admin
from app.core.database import get_mongo_db
from app.repositories.auditoria_repository import AuditoriaRepository
from app.schemas.auditoria import PaginaAuditoriaSchema
from app.services.auditoria_service import AuditoriaService

router = APIRouter(
    prefix="/admin/auditoria",
    tags=["Auditoria"],
    dependencies=[Depends(get_current_admin)],
)


@router.get(
    "",
    response_model=PaginaAuditoriaSchema,
    summary="Consulta a trilha de auditoria",
    responses={
        401: {"description": "Token invalido ou expirado"},
        403: {"description": "Sem token ou usuario sem perfil administrador"},
        503: {"description": "MongoDB indisponivel"},
    },
)
async def consultar_auditoria(
    pagina: int = Query(1, ge=1, le=100000),
    tamanho: int = Query(20, ge=1, le=100),
    ordem: Literal["asc", "desc"] = "desc",
    operacao: str | None = None,
    responsavel: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    mongo_db=Depends(get_mongo_db),
):
    service = AuditoriaService(AuditoriaRepository(mongo_db))
    try:
        return await service.consultar(
            pagina=pagina,
            tamanho=tamanho,
            ordem=ordem,
            operacao=operacao,
            responsavel=responsavel,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )
    except PyMongoError as erro:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Nao foi possivel consultar a trilha de auditoria",
        ) from erro