"""Testes das regras de cancelamento - Sprint 8."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.services.cancelamento_service import (
    CancelamentoInvalidoError,
    calcular_multa,
)

FUSO = timezone(timedelta(hours=-3))
ENTRADA = date(2030, 12, 10)
TOTAL = Decimal("600.00")
DIARIA = Decimal("200.00")


@pytest.mark.parametrize(
    "agora,nao_reembolsavel,multa_esperada",
    [
        (datetime(2030, 12, 7, 14, tzinfo=FUSO), False, "0.00"),
        (datetime(2030, 12, 8, 14, tzinfo=FUSO), False, "0.00"),
        (datetime(2030, 12, 8, 15, tzinfo=FUSO), False, "200.00"),
        (datetime(2030, 12, 7, 14, tzinfo=FUSO), True, "600.00"),
        (datetime(2030, 12, 9, 14, tzinfo=FUSO), True, "600.00"),
    ],
)
def test_calcular_multa(agora, nao_reembolsavel, multa_esperada):
    resultado = calcular_multa(
        ENTRADA, TOTAL, DIARIA, nao_reembolsavel, agora
    )

    multa = Decimal(multa_esperada)

    assert resultado["valor_multa"] == multa
    assert resultado["valor_reembolso"] == TOTAL - multa


def test_bloqueia_cancelamento_no_dia_da_entrada():
    agora = datetime(2030, 12, 10, 10, tzinfo=FUSO)

    with pytest.raises(CancelamentoInvalidoError):
        calcular_multa(ENTRADA, TOTAL, DIARIA, False, agora)


def test_multa_nao_ultrapassa_valor_total():
    agora = datetime(2030, 12, 9, 14, tzinfo=FUSO)

    resultado = calcular_multa(
        ENTRADA,
        Decimal("100.00"),
        DIARIA,
        False,
        agora,
    )

    assert resultado["valor_multa"] == Decimal("100.00")
    assert resultado["valor_reembolso"] == Decimal("0.00")


def test_bloqueia_multa_sem_valor_da_diaria():
    agora = datetime(2030, 12, 9, 14, tzinfo=FUSO)

    with pytest.raises(CancelamentoInvalidoError):
        calcular_multa(
            ENTRADA, TOTAL, Decimal("0.00"), False, agora
        )


def test_percentual_da_multa():
    agora = datetime(2030, 12, 9, 14, tzinfo=FUSO)

    resultado = calcular_multa(
        ENTRADA, TOTAL, DIARIA, False, agora
    )

    assert resultado["percentual_multa"] == Decimal("33.33")
