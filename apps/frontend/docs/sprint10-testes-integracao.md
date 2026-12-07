# Sprint 10 — Auditoria (frontend) e testes de integração

## Tela de auditoria

- Rota: `/admin/auditoria` (dentro de `ProtectedRoute adminOnly`), com atalho "Auditoria" no painel `/admin`.
- Chamada: `GET /api/v1/auditoria?operacao=&responsavel=&data_inicio=&data_fim=&pagina=&por_pagina=`.
  Filtros vazios não são enviados. `data_inicio` e `data_fim` vão como `AAAA-MM-DD`.
- Resposta aceita:
  - paginada: `{ "itens": [...], "total": 45, "pagina": 1, "por_pagina": 20 }`
    (também lê `items`, `logs` ou `dados` no lugar de `itens`);
  - ou uma lista simples `[...]` (uma única página).
- Cada registro do MongoDB (`logs_auditoria`) é normalizado para as colunas da tabela:

| Coluna | Campos lidos (primeiro que existir) |
|---|---|
| Data e hora | `timestamp`, `data_hora`, `criado_em`, `data` (sem fuso é tratado como UTC) |
| Operação | `operacao`, `tipo_evento`, `evento`, `acao` |
| Responsável | `responsavel`, `usuario_email`, `usuario`, `cliente_email`, `email` |
| Detalhes | todos os demais campos, em um bloco expansível |

- Estados: carregando, sem registros (com e sem filtro), erro com "Tentar novamente"
  (403 mostra "somente administradores"; 401 volta para o login).
- Pendência de contrato: o endpoint `GET /auditoria` (Integrante 2) ainda não existe na `develop`.
  Se os nomes dos parâmetros ou da resposta forem diferentes, o ajuste fica em
  `src/utils/auditoria.js` (`montarQueryAuditoria` e `normalizarPagina`).

## Testes executados

### 1. Testes unitários do frontend (`npm test`)
`tests/auditoria.test.mjs` cobre normalização dos logs (formatos `tipo_evento` e `evento`),
resposta paginada e lista simples, montagem da query, validação do período, data sem fuso e paginação.
Resultado: **81 passando, 0 falhas**, junto com os testes anteriores. `eslint` sem avisos e `vite build` ok.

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

### 3. Backend da Sprint 10 (CRUDs administrativos)
A branch `feature/sprint10-cruds-admin` foi mesclada sobre a branch de integração (#76) e a suíte
completa do `core-service` foi executada: **460 testes passando**, sem conflitos de merge.
Isso inclui `test_sprint10_endpoints.py`, `test_sprint10_seguranca.py` e `test_sprint10_validacoes.py`
(tarifas, serviços adicionais e comodidades: cadastro, consulta, edição, exclusão, validação e acesso só de admin).

## Ainda não testado (dependências)

- Tela de auditoria contra o backend real: depende do endpoint `GET /auditoria` (Integrante 2).
- Painel de tarifas, serviços e comodidades (Integrante 3): ainda não está na `develop`.
  Quando entrar, repetir o roteiro: criar, editar, excluir (com confirmação), mensagens de erro e acesso só de admin.
- Roteiro manual de ponta a ponta (com `docker compose up`): login como admin → `/admin/auditoria` →
  cancelar uma reserva em outra aba → atualizar a auditoria e conferir o novo registro.
