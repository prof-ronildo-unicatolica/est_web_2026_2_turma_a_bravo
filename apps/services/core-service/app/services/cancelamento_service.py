
"""Servico de cancelamento de reservas - Sprint 8."""

import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.models.evento_outbox import EventoOutbox
from app.models.reserva import Reserva


def efetivar_cancelamento(
    db: Session,
    reserva: Reserva,
    valor_multa: Decimal,
    valor_reembolso: Decimal,
) -> Reserva:
    """
    Atualiza a reserva e registra a auditoria no Outbox.

    A funcao deve ser chamada somente depois da validacao
    da politica de cancelamento pelo Integrante 2.

    A transacao e confirmada pelo endpoint.
    """

    status_anterior = reserva.status
    data_cancelamento = datetime.now(timezone.utc)

    reserva.status = "Cancelada"
    reserva.data_cancelamento = data_cancelamento
    reserva.valor_multa = valor_multa

    evento = {
        "tipo_evento": "reserva_cancelada_pelo_cliente",
        "reserva_id": str(reserva.id),
        "cliente_email": reserva.cliente_email,
        "status_anterior": status_anterior,
        "status_novo": "Cancelada",
        "valor_total": str(reserva.valor_total),
        "valor_multa": str(valor_multa),
        "valor_reembolso": str(valor_reembolso),
        "data_cancelamento": data_cancelamento.isoformat(),
    }

    registro_outbox = EventoOutbox(
        id=uuid.uuid4(),
        reserva_id=reserva.id,
        fila="audit.logs",
        payload=evento,
        status="Pendente",
        tentativas=0,
    )

    db.add(reserva)
    db.add(registro_outbox)

    return reserva


class CancelamentoInvalidoError(ValueError):
    """Cancelamento nao permitido."""


def calcular_multa(
    data_entrada: date,
    valor_total: Decimal,
    valor_diaria: Decimal,
    nao_reembolsavel: bool,
    agora: datetime | None = None,
) -> dict:
    """Calcula multa e reembolso conforme a politica de cancelamento."""

    fuso = timezone(timedelta(hours=-3))
    agora = agora or datetime.now(fuso)

    if agora.tzinfo is None:
        raise CancelamentoInvalidoError(
            "Horario sem fuso definido"
        )

    agora = agora.astimezone(fuso)
    checkin = datetime.combine(
        data_entrada, time(14, 0), tzinfo=fuso
    )

    if agora.date() >= data_entrada:
        raise CancelamentoInvalidoError(
            "Reserva iniciada ou encerrada"
        )

    prazo_limite = checkin - timedelta(hours=48)
    dentro_do_prazo = agora <= prazo_limite

    centavos = Decimal("0.01")
    total = Decimal(str(valor_total)).quantize(
        centavos, rounding=ROUND_HALF_UP
    )
    diaria = Decimal(str(valor_diaria))

    if not total.is_finite() or total <= 0:
        raise CancelamentoInvalidoError(
            "Valor total invalido"
        )

    if nao_reembolsavel:
        multa = total
        motivo = "Tarifa nao reembolsavel"
    elif dentro_do_prazo:
        multa = Decimal("0.00")
        motivo = "Cancelamento dentro do prazo"
    else:
        if not diaria.is_finite() or diaria <= 0:
            raise CancelamentoInvalidoError(
                "Valor da diaria indisponivel"
            )
        multa = min(diaria, total)
        motivo = "Cancelamento fora do prazo"

    multa = multa.quantize(
        centavos, rounding=ROUND_HALF_UP
    )

    reembolso = total - multa
    percentual = (multa / total * 100).quantize(
        centavos, rounding=ROUND_HALF_UP
    )

    return {
        "nao_reembolsavel": nao_reembolsavel,
        "dentro_do_prazo": dentro_do_prazo,
        "prazo_limite": prazo_limite,
        "valor_total": total,
        "valor_multa": multa,
        "percentual_multa": percentual,
        "valor_reembolso": reembolso,
        "motivo": motivo,
    }
