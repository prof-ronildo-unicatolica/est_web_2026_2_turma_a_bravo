import argparse
import getpass
import json
import math
import os
import platform
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

API = "http://127.0.0.1:8000/api/v1"
META_MS = 200
QUARTOS = 10
HISTORICO = 5000
CIDADES = 100
ARQUIVO = Path(__file__).resolve().parents[1] / "docs" / "desempenho-rnfo02.md"

LIMPEZA = """
DELETE FROM reservas WHERE quarto_id IN (SELECT id FROM quartos WHERE tipo = 'BENCH');
DELETE FROM quartos WHERE tipo = 'BENCH';
DELETE FROM hoteis WHERE nome LIKE 'BENCH%';
DELETE FROM cidades WHERE nome LIKE 'BENCH%';
"""

CARGA = f"""
INSERT INTO cidades (id, nome, uf)
SELECT gen_random_uuid(), 'BENCH ' || n, 'CE' FROM generate_series(1, {CIDADES}) n;

INSERT INTO hoteis (id, nome, endereco, estrelas, diaria, cidade_id)
SELECT gen_random_uuid(), nome, 'Rua de Teste', 3, 'R$ 100', id
FROM cidades WHERE nome LIKE 'BENCH%';

INSERT INTO quartos (id, hotel_id, tipo, preco_diaria, max_adultos, max_criancas)
SELECT gen_random_uuid(), id, 'BENCH', 100, 2, 0
FROM hoteis WHERE nome LIKE 'BENCH%' LIMIT {QUARTOS};

INSERT INTO reservas (id, cliente_email, quarto_id, data_entrada, data_saida,
    quantidade_adultos, quantidade_criancas, valor_total, status, criado_em)
SELECT gen_random_uuid(), 'historico@bench.local', q.id,
    CURRENT_DATE - n - 1, CURRENT_DATE - n, 1, 0, 100, 'Confirmada', now()
FROM quartos q CROSS JOIN generate_series(1, {HISTORICO}) n
WHERE q.tipo = 'BENCH';

ANALYZE;
"""


def sql(comando):
    resultado = subprocess.run(
        [
            "docker", "exec", "-i", "hotel-postgres",
            "psql", "-U", "postgres", "-d", "hotel_db_dev",
            "-v", "ON_ERROR_STOP=1", "-qtA",
        ],
        input=comando,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if resultado.returncode != 0:
        raise SystemExit(resultado.stderr)
    return resultado.stdout.strip()


def chamar(caminho, token=None, corpo=None):
    cabecalhos = {"Content-Type": "application/json"}
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    dados = json.dumps(corpo).encode() if corpo else None
    requisicao = urllib.request.Request(API + caminho, data=dados, headers=cabecalhos)
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(requisicao, timeout=60) as resposta:
            codigo, conteudo = resposta.status, resposta.read()
    except urllib.error.HTTPError as erro:
        codigo, conteudo = erro.code, erro.read()
    return (time.perf_counter() - inicio) * 1000, codigo, conteudo


def percentil(tempos, p):
    return tempos[math.ceil(len(tempos) * p / 100) - 1]


def medir(nome, funcao, indices, concorrencia, esperado):
    with ThreadPoolExecutor(concorrencia) as executor:
        resultados = list(executor.map(funcao, indices))

    falhas = [r for r in resultados if r[1] != esperado]
    if falhas:
        raise SystemExit(
            f"{nome}: {len(falhas)} falhas. Primeira: {falhas[0][1]} {falhas[0][2][:300]}"
        )

    tempos = sorted(r[0] for r in resultados)
    p95 = percentil(tempos, 95)
    return (
        f"| {nome} | {len(tempos)} | {concorrencia} "
        f"| {statistics.median(tempos):.1f} | {p95:.1f} "
        f"| {percentil(tempos, 99):.1f} | {tempos[-1]:.1f} "
        f"| {'sim' if p95 < META_MS else 'não'} |"
    )


def executar(token):
    quartos = sql("SELECT id FROM quartos WHERE tipo = 'BENCH';").splitlines()
    plano = sql(
        "EXPLAIN ANALYZE SELECT id FROM reservas "
        f"WHERE quarto_id = '{quartos[0]}' "
        "AND status IN ('Confirmada', 'Processando') "
        "AND data_saida > CURRENT_DATE + 2 "
        "AND data_entrada < CURRENT_DATE + 4 LIMIT 1;"
    )

    def reservar(i):
        entrada = date.today() + timedelta(days=2 + i // len(quartos))
        return chamar(
            "/reservas",
            token,
            {
                "quarto_id": quartos[i % len(quartos)],
                "data_entrada": entrada.isoformat(),
                "data_saida": (entrada + timedelta(days=1)).isoformat(),
                "quantidade_adultos": 1,
            },
        )

    for i in range(10):
        reservar(i)

    linhas = [
        medir("POST /reservas", reservar, range(10, 210), 1, 202),
        medir("POST /reservas", reservar, range(210, 410), 10, 202),
    ]
    for caminho in ("/reservas?pagina=1&por_pagina=20", "/cidades", "/hoteis"):
        linhas.append(
            medir(f"GET {caminho}", lambda _: chamar(caminho, token), range(50), 1, 200)
        )

    return linhas, plano


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rotulo", choices=["antes", "depois"])
    rotulo = parser.parse_args().rotulo

    senha = os.environ.get("BENCH_SENHA") or getpass.getpass(
        "Senha do cliente@hotel.com: "
    )
    _, codigo, conteudo = chamar(
        "/auth/login", corpo={"email": "cliente@hotel.com", "senha": senha}
    )
    if codigo != 200:
        raise SystemExit(f"Falha no login: {codigo}")
    token = json.loads(conteudo)["access_token"]

    sql(LIMPEZA)
    try:
        sql(CARGA)
        linhas, plano = executar(token)
    finally:
        sql(LIMPEZA)

    bloco = "\n".join(
        [
            f"\n## Medição: {rotulo} ({datetime.now():%d/%m/%Y %H:%M})\n",
            f"Condições: {platform.system()} {platform.release()}, "
            f"{os.cpu_count()} CPUs lógicas, stack completa no Docker Compose, "
            f"{QUARTOS} quartos com {HISTORICO} reservas confirmadas cada, "
            f"{CIDADES} cidades de teste, 10 requisições de aquecimento descartadas.\n",
            "| Cenário | Requisições | Concorrência | p50 (ms) | p95 (ms) "
            "| p99 (ms) | máx (ms) | p95 < 200 ms |",
            "|---|---|---|---|---|---|---|---|",
            *linhas,
            "\nPlano da consulta de disponibilidade:\n",
            "~~~text",
            plano,
            "~~~\n",
        ]
    )

    ARQUIVO.parent.mkdir(exist_ok=True)
    if not ARQUIVO.exists():
        ARQUIVO.write_text("# Desempenho do backend (RNFO02)\n", encoding="utf-8")
    with ARQUIVO.open("a", encoding="utf-8") as arquivo:
        arquivo.write(bloco)
    print(bloco)


if __name__ == "__main__":
    main()