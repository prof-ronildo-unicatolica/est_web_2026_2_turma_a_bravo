"""Testes do worker de auditoria (RabbitMQ -> MongoDB)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

from app.workers import audit_worker as w


def _mensagem(corpo):
    msg = MagicMock()
    msg.body = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode()
    ctx = MagicMock()
    ctx.__aexit__.return_value = False
    msg.process.return_value = ctx
    return msg


def _mongo():
    colecao = MagicMock()
    colecao.insert_one = AsyncMock()
    banco = MagicMock()
    banco.__getitem__.return_value = colecao
    cliente = MagicMock()
    cliente.__getitem__.return_value = banco
    return cliente, colecao


def test_grava_log_com_timestamp():
    cliente, colecao = _mongo()
    with patch.object(w, "AsyncIOMotorClient", return_value=cliente):
        asyncio.run(w.process_message(_mensagem({"evento": "reserva_criada", "id": 1})))
    doc = colecao.insert_one.await_args.args[0]
    assert doc["evento"] == "reserva_criada"
    assert doc["id"] == 1
    assert "timestamp" in doc


def test_json_invalido_nao_grava_nem_propaga():
    cliente, colecao = _mongo()
    with patch.object(w, "AsyncIOMotorClient", return_value=cliente):
        asyncio.run(w.process_message(_mensagem(b"{quebrado")))
    colecao.insert_one.assert_not_awaited()


def test_falha_no_mongo_e_tratada_sem_propagar():
    cliente, colecao = _mongo()
    colecao.insert_one.side_effect = RuntimeError("mongo off")
    with patch.object(w, "AsyncIOMotorClient", return_value=cliente):
        asyncio.run(w.process_message(_mensagem({"evento": "x"})))  # nao levanta


def test_usa_colecao_logs_auditoria():
    cliente, _ = _mongo()
    banco = cliente.__getitem__.return_value
    with patch.object(w, "AsyncIOMotorClient", return_value=cliente):
        asyncio.run(w.process_message(_mensagem({"a": 1})))
    banco.__getitem__.assert_called_with("logs_auditoria")