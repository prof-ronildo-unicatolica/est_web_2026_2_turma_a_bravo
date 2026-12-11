
import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.tarifa_temporada import (
    TarifaTemporadaCreateSchema,
    TarifaTemporadaUpdateSchema,
)
from app.schemas.servico_adicional import (
    ServicoAdicionalCreateSchema,
    ServicoAdicionalUpdateSchema,
)
from app.schemas.comodidade import (
    ComodidadeCreateSchema,
    ComodidadeUpdateSchema,
    HotelComodidadesUpdateSchema,
)


def dados_tarifa():
    return {
        "hotel_id": uuid.uuid4(),
        "nome": "Alta temporada",
        "data_inicio": "2027-01-01",
        "data_fim": "2027-01-31",
        "percentual_ajuste": "20.00",
    }


def dados_servico():
    return {
        "hotel_id": uuid.uuid4(),
        "nome": "Cafe da manha",
        "preco": "50.00",
        "tipo_cobranca": "por_pessoa_dia",
    }


# TARIFAS DE TEMPORADA


@pytest.mark.parametrize("nome", ["", "   ", "\t\n"])
def test_tarifa_rejeita_nome_vazio(nome):
    dados = dados_tarifa()
    dados["nome"] = nome

    with pytest.raises(ValidationError):
        TarifaTemporadaCreateSchema(**dados)


def test_tarifa_normaliza_nome():
    dados = dados_tarifa()
    dados["nome"] = "  Alta temporada  "

    tarifa = TarifaTemporadaCreateSchema(**dados)

    assert tarifa.nome == "Alta temporada"


def test_atualizacao_tarifa_rejeita_nome_em_branco():
    with pytest.raises(ValidationError):
        TarifaTemporadaUpdateSchema(nome="   ")


@pytest.mark.parametrize(
    "percentual", ["-100.01", "1000.00", "10.123"]
)
def test_tarifa_rejeita_percentual_invalido(percentual):
    dados = dados_tarifa()
    dados["percentual_ajuste"] = percentual

    with pytest.raises(ValidationError):
        TarifaTemporadaCreateSchema(**dados)


# SERVICOS ADICIONAIS


@pytest.mark.parametrize("nome", ["", "   ", "\t\n"])
def test_servico_rejeita_nome_vazio(nome):
    dados = dados_servico()
    dados["nome"] = nome

    with pytest.raises(ValidationError):
        ServicoAdicionalCreateSchema(**dados)


def test_servico_normaliza_nome():
    dados = dados_servico()
    dados["nome"] = "  Cafe da manha  "

    servico = ServicoAdicionalCreateSchema(**dados)

    assert servico.nome == "Cafe da manha"


@pytest.mark.parametrize(
    "preco", ["-0.01", "100000000.00", "10.123"]
)
def test_servico_rejeita_preco_invalido(preco):
    dados = dados_servico()
    dados["preco"] = preco

    with pytest.raises(ValidationError):
        ServicoAdicionalCreateSchema(**dados)


@pytest.mark.parametrize("preco", ["0.00", "99999999.99"])
def test_servico_aceita_limites_de_preco(preco):
    dados = dados_servico()
    dados["preco"] = preco

    servico = ServicoAdicionalCreateSchema(**dados)

    assert servico.preco == Decimal(preco)


def test_atualizacao_servico_rejeita_preco_excessivo():
    with pytest.raises(ValidationError):
        ServicoAdicionalUpdateSchema(preco="100000000.00")


def test_atualizacao_servico_rejeita_nome_em_branco():
    with pytest.raises(ValidationError):
        ServicoAdicionalUpdateSchema(nome="   ")


def test_servico_rejeita_tipo_cobranca_invalido():
    dados = dados_servico()
    dados["tipo_cobranca"] = "invalido"

    with pytest.raises(ValidationError):
        ServicoAdicionalCreateSchema(**dados)


# COMODIDADES


@pytest.mark.parametrize("nome", ["", "   ", "\t\n"])
def test_comodidade_rejeita_nome_vazio(nome):
    with pytest.raises(ValidationError):
        ComodidadeCreateSchema(nome=nome)


def test_comodidade_normaliza_nome():
    comodidade = ComodidadeCreateSchema(nome="  Piscina  ")

    assert comodidade.nome == "Piscina"


def test_atualizacao_comodidade_rejeita_nome_nulo():
    with pytest.raises(ValidationError):
        ComodidadeUpdateSchema(nome=None)


def test_atualizacao_comodidade_rejeita_nome_em_branco():
    with pytest.raises(ValidationError):
        ComodidadeUpdateSchema(nome="   ")


def test_comodidade_permite_atualizar_apenas_descricao():
    dados = ComodidadeUpdateSchema(
        descricao="Nova descricao"
    )

    assert dados.model_dump(exclude_unset=True) == {
        "descricao": "Nova descricao"
    }


def test_comodidade_permite_remover_descricao():
    dados = ComodidadeUpdateSchema(descricao=None)

    assert dados.model_dump(exclude_unset=True) == {
        "descricao": None
    }


def test_associacao_rejeita_ids_duplicados():
    comodidade_id = uuid.uuid4()

    with pytest.raises(ValidationError):
        HotelComodidadesUpdateSchema(
            comodidade_ids=[comodidade_id, comodidade_id]
        )


def test_associacao_aceita_lista_vazia():
    dados = HotelComodidadesUpdateSchema(
        comodidade_ids=[]
    )

    assert dados.comodidade_ids == []


def test_associacao_aceita_ids_distintos():
    ids = [uuid.uuid4(), uuid.uuid4()]

    dados = HotelComodidadesUpdateSchema(
        comodidade_ids=ids
    )

    assert dados.comodidade_ids == ids
