import pytest

from app.core.database import get_mongo_db
from app.main import app

ROTA = "/api/v1/auditoria"

LOGS = [
    {
        "_id": "1",
        "evento": "disciplina.criada",
        "disciplina_id": "d-1",
        "nome": "Desenvolvimento Web",
        "ano": 2026,
        "semestre": 2,
        "professor_id": "p-1",
        "timestamp": "2026-12-01T10:00:00",
    },
    {
        "_id": "2",
        "tipo_evento": "reserva_cancelada_pelo_cliente",
        "reserva_id": "r-1",
        "cliente_email": "cliente@hotel.com",
        "status_anterior": "Confirmada",
        "status_novo": "Cancelada",
        "valor_total": "900.00",
        "valor_multa": "180.00",
        "valor_reembolso": "720.00",
        "data_cancelamento": "2026-12-05T23:29:00+00:00",
        "timestamp": "2026-12-05T23:30:00.500000",
    },
    {
        "_id": "3",
        "tipo_evento": "reserva_cancelada_pelo_cliente",
        "reserva_id": "r-2",
        "cliente_email": "outro@hotel.com",
        "status_anterior": "Confirmada",
        "status_novo": "Cancelada",
        "valor_total": "500.00",
        "valor_multa": "0.00",
        "valor_reembolso": "500.00",
        "data_cancelamento": "2026-12-03T08:14:00+00:00",
        "timestamp": "2026-12-03T08:15:00",
    },
]


def atende(documento, filtro):
    for campo, regra in filtro.items():
        if campo == "$and":
            if not all(atende(documento, parte) for parte in regra):
                return False
        elif campo == "$or":
            if not any(atende(documento, parte) for parte in regra):
                return False
        elif isinstance(regra, dict):
            valor = documento.get(campo)
            if valor is None:
                return False
            if "$gte" in regra and valor < regra["$gte"]:
                return False
            if "$lte" in regra and valor > regra["$lte"]:
                return False
        elif documento.get(campo) != regra:
            return False
    return True


class CursorFalso:
    def __init__(self, documentos):
        self.documentos = documentos

    def sort(self, ordenacao):
        for campo, direcao in reversed(ordenacao):
            self.documentos = sorted(
                self.documentos,
                key=lambda documento: documento[campo],
                reverse=direcao == -1,
            )
        return self

    def skip(self, quantidade):
        self.documentos = self.documentos[quantidade:]
        return self

    def limit(self, quantidade):
        self.documentos = self.documentos[:quantidade]
        return self

    async def to_list(self, length):
        return self.documentos[:length]


class ColecaoFalsa:
    def __init__(self, documentos):
        self.documentos = documentos

    def filtrar(self, filtro):
        return [doc for doc in self.documentos if atende(doc, filtro)]

    def find(self, filtro):
        return CursorFalso(self.filtrar(filtro))

    async def count_documents(self, filtro):
        return len(self.filtrar(filtro))


def ids(resposta):
    assert resposta.status_code == 200, resposta.text
    return [item["id"] for item in resposta.json()["itens"]]


@pytest.fixture
def auditoria_client(admin_client):
    app.dependency_overrides[get_mongo_db] = lambda: {
        "logs_auditoria": ColecaoFalsa(LOGS)
    }
    return admin_client


def test_sem_token_nao_acessa(client):
    resposta = client.get(ROTA)

    assert resposta.status_code in (401, 403)


def test_token_invalido_retorna_401(client):
    resposta = client.get(ROTA, headers={"Authorization": "Bearer token-falso"})

    assert resposta.status_code == 401


def test_cliente_comum_recebe_403(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "cliente@hotel.com", "senha": "cliente123"},
    )
    token = login.json()["access_token"]

    resposta = client.get(ROTA, headers={"Authorization": f"Bearer {token}"})

    assert resposta.status_code == 403
    assert resposta.json()["codigo"] == "acesso_negado"


def test_admin_recebe_do_mais_recente_ao_mais_antigo(auditoria_client):
    resposta = auditoria_client.get(ROTA)

    assert ids(resposta) == ["2", "3", "1"]
    assert resposta.json()["total"] == 3
    assert resposta.json()["total_paginas"] == 1


def test_ordem_ascendente(auditoria_client):
    resposta = auditoria_client.get(ROTA, params={"ordem": "asc"})

    assert ids(resposta) == ["1", "3", "2"]


def test_formato_do_registro_de_disciplina(auditoria_client):
    itens = auditoria_client.get(ROTA, params={"ordem": "asc"}).json()["itens"]

    assert itens[0]["operacao"] == "disciplina.criada"
    assert itens[0]["responsavel"] is None
    assert itens[0]["data_hora"].startswith("2026-12-01T10:00:00")
    assert itens[0]["dados"] == {
        "disciplina_id": "d-1",
        "nome": "Desenvolvimento Web",
        "ano": 2026,
        "semestre": 2,
        "professor_id": "p-1",
    }


def test_formato_do_registro_de_cancelamento(auditoria_client):
    itens = auditoria_client.get(ROTA).json()["itens"]

    assert itens[0]["id"] == "2"
    assert itens[0]["operacao"] == "reserva_cancelada_pelo_cliente"
    assert itens[0]["responsavel"] == "cliente@hotel.com"
    assert itens[0]["dados"]["reserva_id"] == "r-1"
    assert itens[0]["dados"]["valor_multa"] == "180.00"
    assert "tipo_evento" not in itens[0]["dados"]
    assert "cliente_email" not in itens[0]["dados"]


def test_paginacao(auditoria_client):
    resposta = auditoria_client.get(ROTA, params={"pagina": 2, "por_pagina": 2})

    assert ids(resposta) == ["1"]
    assert resposta.json()["pagina"] == 2
    assert resposta.json()["tamanho"] == 2
    assert resposta.json()["total"] == 3
    assert resposta.json()["total_paginas"] == 2


@pytest.mark.parametrize(
    "params,esperados",
    [
        ({"operacao": "disciplina.criada"}, ["1"]),
        ({"operacao": "reserva_cancelada_pelo_cliente"}, ["2", "3"]),
        ({"responsavel": "cliente@hotel.com"}, ["2"]),
        (
            {
                "operacao": "reserva_cancelada_pelo_cliente",
                "responsavel": "outro@hotel.com",
            },
            ["3"],
        ),
        ({"data_inicio": "2026-12-03", "data_fim": "2026-12-05"}, ["2", "3"]),
        ({"data_fim": "2026-12-01"}, ["1"]),
        ({"operacao": "nao.existe"}, []),
    ],
)
def test_filtros(auditoria_client, params, esperados):
    resposta = auditoria_client.get(ROTA, params=params)

    assert ids(resposta) == esperados


@pytest.mark.parametrize(
    "params",
    [
        {"ordem": "aleatoria"},
        {"data_inicio": "ontem"},
        {"por_pagina": 0},
    ],
)
def test_parametros_invalidos_retornam_422(auditoria_client, params):
    resposta = auditoria_client.get(ROTA, params=params)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "validacao"