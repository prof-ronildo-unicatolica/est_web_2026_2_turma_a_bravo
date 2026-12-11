# Sprint 10 — Auditoria (frontend) e testes de integração

## Tela de auditoria

- Rota: `/admin/auditoria` (dentro de `ProtectedRoute adminOnly`), com atalho "Auditoria" no painel `/admin`.
- Chamada: `GET /api/v1/auditoria?operacao=&responsavel=&data_inicio=&data_fim=&pagina=&por_pagina=`.
  Filtros vazios não são enviados. `data_inicio` e `data_fim` vão como `AAAA-MM-DD`.
- Contrato real (backend, `docs/auditoria-api.md`): a resposta é
  `{ "itens": [...], "total": 45, "pagina": 1, "tamanho": 20, "total_paginas": 3 }` e cada item é
  `{ "id", "operacao", "responsavel", "data_hora", "dados" }`. A tela também aceita uma lista simples.
- Cada registro é normalizado para as colunas da tabela:

| Coluna | Origem |
|---|---|
| Data e hora | `data_hora` (UTC, ISO 8601), exibida no horário local |
| Operação | `operacao` |
| Responsável | `responsavel` (e-mail; `null` aparece como "-") |
| Detalhes | campos de `dados`, em um bloco expansível (variam conforme a operação) |

- Filtros: `operacao` e `responsavel` são correspondência exata (o campo de operação sugere as operações conhecidas).
  O período recusa início posterior ao fim antes de chamar a API (o backend também devolve 422 `periodo_invalido`).
- Estados: carregando, sem registros (com e sem filtro), erro com "Tentar novamente"
  (403 mostra "somente administradores"; 401 volta para o login).

## Testes executados

### 1. Testes unitários do frontend (`npm test`)
`tests/auditoria.test.mjs` cobre a normalização dos logs no formato do backend (com `dados`) e nos formatos antigos,
a página paginada (`tamanho`, `total_paginas`) e a lista simples, a montagem da query, a validação do período,
a data sem fuso e a paginação.
Resultado: **83 passando, 0 falhas**, junto com os testes anteriores. `eslint` sem avisos e `vite build` ok.

### 2. Integração da tela com a API simulada (jsdom, `fetch` simulado)

| # | Cenário | Resultado |
|---|---|---|
| 1 | Admin abre a tela: 20 linhas e "45 registro(s) · página 1 de 3" | OK |
| 2 | Chamada `GET /auditoria?pagina=1&por_pagina=20` | OK |
| 3 | Operação e responsável aparecem na tabela | OK |
| 4 | "Próxima" pede a página 2 | OK |
| 5 | Filtros enviam `operacao`, `data_inicio`, `data_fim` e voltam para a página 1 | OK |
| 6 | Período inválido (início > fim) mostra erro e não chama a API | OK |
| 7 | "Limpar" remove os filtros | OK |
| 8 | Sem registros (sem filtro e com filtro) mostra a mensagem correta | OK |
| 9 | Estado de carregamento | OK |
| 10 | Erro 500: mensagem do backend e "Tentar novamente" | OK |
| 11 | Erro 403: mensagem de acesso negado, sem retry | OK |
| 12 | Erro 401: redireciona para `/login` | OK |
| 13 | Usuário não admin: "Acesso restrito a administradores" e nenhuma chamada a `/auditoria` | OK |
| 14 | Sem token: redireciona para `/login` sem chamar a API | OK |
| 15 | Resposta como lista simples | OK |

### 3. Backend
A branch foi atualizada com a `develop` (que já inclui o endpoint `GET /auditoria`) e a suíte do `core-service`
foi executada: **552 passando e 2 falhando**. As 2 falhas são em `tests/test_avaliacoes_api.py`
(`test_sem_autenticacao_retorna_401` e `test_minhas_sem_autenticacao_retorna_401`: esperam 401 e recebem 403).
Não têm relação com este PR e provavelmente dependem da versão do FastAPI do ambiente de teste.

## Ainda não testado (dependências)

- Tela de auditoria contra o backend real (com MongoDB e `docker compose up`): foi testada só com respostas simuladas no formato do contrato.
- Painel de tarifas, serviços e comodidades (Integrante 3): ainda não está na `develop`.
  Quando entrar, repetir o roteiro: criar, editar, excluir (com confirmação), mensagens de erro e acesso só de admin.
- Roteiro manual de ponta a ponta (com `docker compose up`): login como admin → `/admin/auditoria` →
  cancelar uma reserva em outra aba → atualizar a auditoria e conferir o novo registro.
