
"""Rotas de reservas - Sprint 6 com Transactional Outbox."""

import logging
import uuid


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.evento_outbox import EventoOutbox
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.tarifa_temporada import TarifaTemporada
from app.schemas.reserva import (
    ReservaCreateSchema,
    ReservaResponseSchema,
    MultaCancelamentoSchema,
    CancelamentoResponseSchema,
)
from app.services.cancelamento_service import (
    CancelamentoInvalidoError,
    calcular_multa,
    efetivar_cancelamento,
)
from app.services.reserva_service import (
    EntradaCotacao,
    ReservaInvalidaError,
    ReservaService,
    TarifaPeriodo,
)
from app.services.validacao_reserva import validar_reserva

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reservas", tags=["Reservas"])


@router.post(
    "",
    response_model=ReservaResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,
)
async def solicitar_reserva(
    payload: ReservaCreateSchema,
    db: Session = Depends(get_db),
    usuario: dict = Depends(get_current_user),
):
    """Registra a reserva e o evento Outbox na mesma transacao."""

    quarto = (
        db.query(Quarto)
        .filter(Quarto.id == payload.quarto_id)
        .first()
    )

    if quarto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quarto nao encontrado",
        )

    # Sprint 7: periodo, capacidade e disponibilidade (422/409 com codigo).
    validar_reserva(
        db,
        quarto,
        data_entrada=payload.data_entrada,
        data_saida=payload.data_saida,
        quantidade_adultos=payload.quantidade_adultos,
        idades_criancas=payload.idades_criancas,
    )

    tarifas = (
        db.query(TarifaTemporada)
        .filter(
            TarifaTemporada.hotel_id == quarto.hotel_id,
            TarifaTemporada.data_inicio < payload.data_saida,
            TarifaTemporada.data_fim >= payload.data_entrada,
        )
        .all()
    )

    periodos = [
        TarifaPeriodo(
            data_inicio=tarifa.data_inicio,
            data_fim=tarifa.data_fim,
            multiplicador=(
                1 + tarifa.percentual_ajuste / 100
            ),
        )
        for tarifa in tarifas
    ]

    entrada = EntradaCotacao(
        preco_diaria=quarto.preco_diaria,
        check_in=payload.data_entrada,
        check_out=payload.data_saida,
        adultos=payload.quantidade_adultos,
        idades_criancas=payload.idades_criancas,
        nao_reembolsavel=payload.nao_reembolsavel,
        horario_checkin=payload.horario_checkin,
        horario_checkout=payload.horario_checkout,
        tarifas_temporada=periodos,
        max_adultos=quarto.max_adultos,
        max_criancas=quarto.max_criancas,
    )

    try:
        cotacao = ReservaService().calcular_cotacao(entrada)
    except ReservaInvalidaError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        ) from erro

    reserva = Reserva(
        id=uuid.uuid4(),
        cliente_email=usuario["email"],
        quarto_id=quarto.id,
        data_entrada=payload.data_entrada,
        data_saida=payload.data_saida,
        quantidade_adultos=payload.quantidade_adultos,
        quantidade_criancas=len(payload.idades_criancas),
        valor_total=cotacao.total,
        nao_reembolsavel=payload.nao_reembolsavel,
        valor_diaria=cotacao.detalhe_noites[0].valor,
        status="Pendente",
    )

    evento = {
        "reserva_id": str(reserva.id),
        "quarto_id": str(reserva.quarto_id),
        "cliente_email": reserva.cliente_email,
        "data_entrada": reserva.data_entrada.isoformat(),
        "data_saida": reserva.data_saida.isoformat(),
        "valor_total": str(reserva.valor_total),
    }

    registro_outbox = EventoOutbox(
        id=uuid.uuid4(),
        reserva_id=reserva.id,
        fila="solicitacoes-reserva",
        payload=evento,
        status="Pendente",
        tentativas=0,
    )

    try:
        # Insere primeiro a reserva no PostgreSQL.
        db.add(reserva)
        db.flush()

        # Insere o evento Outbox na mesma transacao.
        db.add(registro_outbox)

        # Confirma os dois registros juntos.
        db.commit()

        db.refresh(reserva)

    except Exception as erro:
        db.rollback()
        logger.exception(
            "Erro ao registrar reserva e evento Outbox"
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Nao foi possivel registrar a reserva",
        ) from erro

    # O outbox-worker publicara a mensagem no RabbitMQ.
    return reserva


@router.get(
    "",
    response_model=list[ReservaResponseSchema],
)
def listar_reservas(
    db: Session = Depends(get_db),
    usuario: dict = Depends(get_current_user),
):
    """Lista somente as reservas do usuario autenticado."""

    reservas = (
        db.query(Reserva)
        .filter(Reserva.cliente_email == usuario["email"])
        .order_by(Reserva.criado_em.desc())
        .all()
    )

    return reservas


@router.get("/{reserva_id}", response_model=ReservaResponseSchema)
def consultar_reserva(
    reserva_id: uuid.UUID,
    db: Session = Depends(get_db),
    usuario: dict = Depends(get_current_user),
):
    reserva = db.query(Reserva).filter(Reserva.id == reserva_id).first()
    if reserva is None or (
        reserva.cliente_email != usuario["email"] and not usuario.get("is_admin")
    ):
        raise HTTPException(status_code=404, detail="Reserva nao encontrada")
    return reserva


@router.post(
    "/{reserva_id}/cancelar",
    response_model=CancelamentoResponseSchema,
    status_code=status.HTTP_200_OK,
)
async def cancelar_reserva(
    reserva_id: uuid.UUID,
    db: Session = Depends(get_db),
    usuario: dict = Depends(get_current_user),
):
    """Cancela a reserva, calcula multas e registra auditoria no Outbox."""

    try:
        # Bloqueia o quarto antes de atualizar a reserva,
        # seguindo a ordem de bloqueio do reservation_worker.
        reserva_consulta = (
            db.query(Reserva)
            .filter(
                Reserva.id == reserva_id,
                Reserva.cliente_email == usuario["email"],
            )
            .first()
        )

        if reserva_consulta is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reserva nao encontrada",
            )

        quarto = (
            db.query(Quarto)
            .filter(Quarto.id == reserva_consulta.quarto_id)
            .populate_existing()
            .with_for_update()
            .first()
        )

        if quarto is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Quarto da reserva nao encontrado",
            )

        reserva = (
            db.query(Reserva)
            .filter(
                Reserva.id == reserva_id,
                Reserva.cliente_email == usuario["email"],
            )
            .populate_existing()
            .with_for_update()
            .first()
        )

        if reserva is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reserva nao encontrada",
            )

        if reserva.status == "Cancelada":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Esta reserva ja esta cancelada",
            )

        if reserva.status not in ("Pendente", "Confirmada"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="O status atual nao permite cancelamento",
            )

        resultado = _simular_multa(reserva)

        efetivar_cancelamento(
            db=db,
            reserva=reserva,
            valor_multa=resultado["valor_multa"],
            valor_reembolso=resultado["valor_reembolso"],
        )

        resposta = CancelamentoResponseSchema(
            **resultado,
            status=reserva.status,
            data_cancelamento=reserva.data_cancelamento,
        )

        db.commit()

        return resposta

    except HTTPException:
        db.rollback()
        raise

    except Exception as erro:
        db.rollback()
        logger.exception(
            "Erro ao processar cancelamento da reserva %s",
            reserva_id,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Nao foi possivel processar o cancelamento",
        ) from erro


def _simular_multa(reserva: Reserva) -> dict:
    """Valida a reserva e calcula a politica de cancelamento."""

    if reserva.status not in ("Pendente", "Confirmada"):
        raise HTTPException(
            status_code=409,
            detail="O status atual nao permite cancelamento",
        )

    try:
        resultado = calcular_multa(
            data_entrada=reserva.data_entrada,
            valor_total=reserva.valor_total,
            valor_diaria=reserva.valor_diaria,
            nao_reembolsavel=reserva.nao_reembolsavel,
        )
    except CancelamentoInvalidoError as erro:
        raise HTTPException(
            status_code=409,
            detail=str(erro),
        ) from erro

    return {"reserva_id": reserva.id, **resultado}


@router.get(
    "/{reserva_id}/multa",
    response_model=MultaCancelamentoSchema,
)
def consultar_multa(
    reserva_id: uuid.UUID,
    db: Session = Depends(get_db),
    usuario: dict = Depends(get_current_user),
):
    """Consulta multa e reembolso sem alterar a reserva."""

    reserva = (
        db.query(Reserva)
        .filter(
            Reserva.id == reserva_id,
            Reserva.cliente_email == usuario["email"],
        )
        .first()
    )

    if reserva is None:
        raise HTTPException(
            status_code=404,
            detail="Reserva nao encontrada",
        )

    return _simular_multa(reserva)
