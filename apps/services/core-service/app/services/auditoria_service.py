from datetime import date, datetime, timezone

from app.core.exceptions import RegraDeNegocioError
from app.repositories.auditoria_repository import AuditoriaRepository

CAMPOS_PRINCIPAIS = {"_id", "evento", "tipo_evento", "responsavel", "cliente_email", "timestamp"}


def montar_filtro(
    operacao: str | None = None,
    responsavel: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> dict:
    if data_inicio and data_fim and data_fim < data_inicio:
        raise RegraDeNegocioError(
            "data_fim deve ser igual ou posterior a data_inicio",
            codigo="periodo_invalido",
        )

    filtro: dict = {}
    if operacao:
        filtro.setdefault("$and", []).append({"$or": [{"evento": operacao}, {"tipo_evento": operacao}]})
    if responsavel:
        filtro.setdefault("$and", []).append({"$or": [{"responsavel": responsavel}, {"cliente_email": responsavel}]})

    periodo = {}
    if data_inicio:
        periodo["$gte"] = data_inicio.isoformat()
    if data_fim:
        periodo["$lte"] = f"{data_fim.isoformat()}T23:59:59.999999"
    if periodo:
        filtro["timestamp"] = periodo

    return filtro


def converter_data(valor: object) -> datetime | None:
    if isinstance(valor, str):
        try:
            valor = datetime.fromisoformat(valor)
        except ValueError:
            return None
    if not isinstance(valor, datetime):
        return None
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor


def formatar_registro(documento: dict) -> dict:
    return {
        "id": str(documento["_id"]),
        "operacao": documento.get("evento") or documento.get("tipo_evento"),
        "responsavel": documento.get("responsavel") or documento.get("cliente_email"),
        "data_hora": converter_data(documento.get("timestamp")),
        "dados": {
            chave: valor
            for chave, valor in documento.items()
            if chave not in CAMPOS_PRINCIPAIS
        },
    }


class AuditoriaService:
    def __init__(self, repository: AuditoriaRepository):
        self.repository = repository

    async def consultar(
        self,
        *,
        pagina: int = 1,
        tamanho: int = 20,
        ordem: str = "desc",
        operacao: str | None = None,
        responsavel: str | None = None,
        data_inicio: date | None = None,
        data_fim: date | None = None,
    ) -> dict:
        filtro = montar_filtro(operacao, responsavel, data_inicio, data_fim)
        total = await self.repository.contar(filtro)
        documentos = await self.repository.listar(
            filtro,
            direcao=1 if ordem == "asc" else -1,
            pular=(pagina - 1) * tamanho,
            limite=tamanho,
        )
        return {
            "itens": [formatar_registro(documento) for documento in documentos],
            "total": total,
            "pagina": pagina,
            "tamanho": tamanho,
            "total_paginas": (total + tamanho - 1) // tamanho,
        }