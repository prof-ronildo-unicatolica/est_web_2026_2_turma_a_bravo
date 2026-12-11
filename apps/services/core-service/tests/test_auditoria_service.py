import asyncio
from datetime import date, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.exceptions import RegraDeNegocioError
from app.services.auditoria_service import (
    AuditoriaService,
    formatar_registro,
    montar_filtro,
)


def test_filtro_vazio_quando_nao_ha_parametros():
    assert montar_filtro() == {}


def test_filtro_combina_operacao_responsavel_e_periodo():
    filtro = montar_filtro(
        operacao="disciplina.criada",
        responsavel="admin@hotel.com",
        data_inicio=date(2026, 12, 1),
        data_fim=date(2026, 12, 7),
    )

    assert filtro == {
        "$and": [
            {"$or": [{"evento": "disciplina.criada"}, {"tipo_evento": "disciplina.criada"}]},
            {"$or": [{"responsavel": "admin@hotel.com"}, {"cliente_email": "admin@hotel.com"}]},
        ],
        "timestamp": {
            "$gte": "2026-12-01",
            "$lte": "2026-12-07T23:59:59.999999",
        },
    }


def test_filtro_rejeita_periodo_invertido():
    with pytest.raises(RegraDeNegocioError) as erro:
        montar_filtro(data_inicio=date(2026, 12, 7), data_fim=date(2026, 12, 1))

    assert erro.value.codigo == "periodo_invalido"


def test_registro_separa_campos_principais_dos_dados():
    registro = formatar_registro(
        {
            "_id": "abc123",
            "evento": "disciplina.criada",
            "nome": "Desenvolvimento Web",
            "timestamp": "2026-12-07T10:30:00.123456",
        }
    )

    assert registro["id"] == "abc123"
    assert registro["operacao"] == "disciplina.criada"
    assert registro["responsavel"] is None
    assert registro["data_hora"].tzinfo == timezone.utc
    assert registro["dados"] == {"nome": "Desenvolvimento Web"}


@pytest.mark.parametrize("timestamp", [None, "data-quebrada", 123])
def test_registro_sem_data_valida_retorna_nulo(timestamp):
    registro = formatar_registro({"_id": "1", "timestamp": timestamp})

    assert registro["data_hora"] is None


@pytest.mark.parametrize("ordem,direcao", [("desc", -1), ("asc", 1)])
def test_consulta_calcula_ordem_e_paginacao(ordem, direcao):
    repository = MagicMock()
    repository.contar = AsyncMock(return_value=45)
    repository.listar = AsyncMock(return_value=[])

    resultado = asyncio.run(
        AuditoriaService(repository).consultar(pagina=3, tamanho=20, ordem=ordem)
    )

    repository.listar.assert_awaited_once_with(
        {}, direcao=direcao, pular=40, limite=20
    )
    assert resultado["total"] == 45
    assert resultado["total_paginas"] == 3


def test_registro_de_cancelamento_reconhece_campos_alternativos():
    registro = formatar_registro(
        {
            "_id": "123",
            "tipo_evento": "reserva_cancelada_pelo_cliente",
            "cliente_email": "cliente@hotel.com",
            "timestamp": "2026-12-07T10:30:00",
        }
    )

    assert registro["operacao"] == "reserva_cancelada_pelo_cliente"
    assert registro["responsavel"] == "cliente@hotel.com"
    assert registro["data_hora"].tzinfo == timezone.utc
    assert registro["dados"] == {}


def test_filtro_reconhece_operacao_alternativa():
    assert montar_filtro(operacao="reserva_cancelada_pelo_cliente") == {
        "$and": [
            {
                "$or": [
                    {"evento": "reserva_cancelada_pelo_cliente"},
                    {"tipo_evento": "reserva_cancelada_pelo_cliente"},
                ]
            }
        ]
    }


def test_filtro_reconhece_responsavel_alternativo():
    assert montar_filtro(responsavel="cliente@hotel.com") == {
        "$and": [
            {
                "$or": [
                    {"responsavel": "cliente@hotel.com"},
                    {"cliente_email": "cliente@hotel.com"},
                ]
            }
        ]
    }
