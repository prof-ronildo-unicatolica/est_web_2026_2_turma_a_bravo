"""Rotas de avaliacao de hospedagens - Sprint 9 (RFO12)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db, get_mongo_db
from app.schemas.avaliacao import AvaliacaoCreateSchema, AvaliacaoResponseSchema
from app.services.avaliacao_service import AvaliacaoService
from app.services.catalogo_hoteis import sincronizar_hoteis_por_ids

router = APIRouter(prefix="/avaliacoes", tags=["Avaliacoes"])


@router.post(
    "",
    response_model=AvaliacaoResponseSchema,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"description": "Token ausente ou invalido"},
        404: {"description": "Reserva nao encontrada (ou de outro usuario)"},
        409: {"description": "Reserva ja avaliada"},
        422: {"description": "Reserva nao confirmada, check-out ainda nao passou ou nota invalida"},
    },
)
async def criar_avaliacao(
    payload: AvaliacaoCreateSchema,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
    usuario: dict = Depends(get_current_user),
):
    """Avalia a hospedagem de uma reserva do usuario autenticado."""
    avaliacao = AvaliacaoService(db).avaliar(usuario["email"], payload)

    # Atualiza a media do hotel no catalogo (MongoDB), como as demais rotas.
    await sincronizar_hoteis_por_ids(db, mongo_db, {avaliacao.hotel_id})

    return avaliacao


@router.get(
    "/minhas",
    response_model=list[AvaliacaoResponseSchema],
    responses={401: {"description": "Token ausente ou invalido"}},
)
def listar_minhas_avaliacoes(
    db: Session = Depends(get_db),
    usuario: dict = Depends(get_current_user),
):
    """Lista as avaliacoes do usuario (o front usa para saber o que ja foi avaliado)."""
    return AvaliacaoService(db).listar_do_cliente(usuario["email"])