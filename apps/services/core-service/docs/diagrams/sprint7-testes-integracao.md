Sprint 7 — Integração, Testes e Escopo do MVP

Resumo

O fluxo login → reserva → voucher funciona de ponta a ponta e o backend de reservas está correto. O último passo, "Minhas reservas", falha por incompatibilidade entre o front do integrante 3 e a API (rota errada), além de um conflito de merge no App.jsx.
• Validado: login, reserva assíncrona (Pendente → Confirmada), voucher, GET /reservas e GET /reservas/{id} com JWT.
• Problemas achados: 3 (detalhados na seção Problemas de integração), 1 já corrigido na develop.
• Testes automatizados e erros esperados: 290 testes do pytest passaram e os passos 10 e 11 confirmaram os erros 409 (quarto ocupado) e 422 (capacidade excedida).
Roteiro de testes de ponta a ponta
Usuário de teste: cliente@hotel.com. 11 de 12 passos executados e aprovados, 1 falhou, 0 estão a executar.

#
Passo
Resultado esperado
Resultado obtido
Status
1
Login na API (POST /auth/login)
Token JWT
Token gerado; autorização no Swagger funcionou
OK

2
Login pelo front e acesso ao /checkout
Rota protegida abre logado
Checkout abriu
OK

3
Escolher hotel e quarto no checkout
Hotéis e quartos carregados da API
Hotel Praia, quarto standard listados
OK

4
Confirmar reserva (POST /reservas)
Resposta 202 e redirecionamento para /reservas/{id}
Redirecionou com a tela de processamento
OK

5
Acompanhar status (polling de 3 s)
Pendente vira Confirmada ou Cancelada
Voucher exibido com hotel, datas e valor
OK

6
Listar reservas (GET /reservas)
Só as reservas do usuário logado
3 reservas, todas Confirmada
OK

7
Consultar uma reserva (GET /reservas/{id})
Dados da reserva
Usado pelo voucher, sem erro
OK

8
Tela "Minhas reservas" (/minhas-reservas)
Lista com badge de status
Erro "Não foi possível carregar suas reservas"
Falhou

9
Repetir passo 8 com a rota corrigida para /reservas
Lista das 3 reservas com badge
Lista carregou com a rota corrigida para `/reservas`
OK

10
Reservar o mesmo quarto e período duas vezes
Segunda recusada com 409
Segunda tentativa recusada com 409 Conflict
OK

11
Passar mais adultos do que o quarto comporta
Recusado com 422
422 capacidade_adultos_excedida: "O quarto comporta no maximo 3 adulto(s)" (informado: 50)
OK

12
Rodar a suíte completa (pytest) na develop
Todos os testes passam
290 testes passaram, 1 aviso, em 1 min 46 s
OK
Problemas de integração
Três problemas encontrados; um já está corrigido na develop e dois dependem do integrante 3.

#
Problema
Causa
Correção
Situação

1
Backend não sobe: SyntaxError em reservas.py
Marcas de conflito de merge (<<<<<<<) commitadas na develop (commit 3bd21af)
Remover as marcas e manter listar_reservas e consultar_reserva (commit 0f93eaf)
Corrigido

2
"Minhas reservas" mostra erro ao carregar
MinhasReservas.jsx chama GET /reservas/minhas, rota que não existe; o FastAPI lê minhas como {reserva_id} e recusa o UUID inválido. A rota entregue é GET /reservas
Trocar ENDPOINT_RESERVAS para '/reservas'
Aberto (integrante 3); correção testada localmente e funcionou

3
PR da página "Minhas reservas" não pode ser mergeado
Conflito no App.jsx entre feature/minhas-reservas-frontend e a develop (import e rota de ReservaStatus)
Manter os dois lados: importar MinhasReservas e ReservaStatus, e declarar as rotas /minhas-reservas e /reservas/:id
Aberto (integrante 3); resolvido só localmente para o teste

Observações:
• O GET /reservas/{id} permite que um admin veja a reserva de qualquer usuário; um cliente comum recebe 404 para reserva alheia. Se o escopo exigir bloqueio total, remover a exceção de admin.
• Ao subir tudo com docker compose up -d --build, o RabbitMQ pode demorar a ficar saudável e o Compose aborta no meio. Rodar docker compose up -d de novo resolve; aumentar o start_period do healthcheck evitaria o problema.
Escopo congelado do MVP
O MVP cobre o ciclo completo do cliente: entrar, escolher quarto, reservar, acompanhar e consultar suas reservas. O que não está na lista "Dentro" fica fora até o mid-term.

Dentro do MVP
• Login e cadastro com JWT; rotas protegidas por usuário.
• Catálogo de cidades, hotéis e quartos; gestão pelo painel admin.
• Motor de precificação: diárias, crianças, early check-in, late check-out, desconto não reembolsável e tarifas de temporada, com o mesmo resultado no front e no back.
• Reserva assíncrona: POST /reservas com status Pendente, Outbox, RabbitMQ e worker que evita overbooking e simula o pagamento.
• Checkout, tela de processamento (consulta a cada 3 s) e voucher ou erro.
• GET /reservas e GET /reservas/{id}, com acesso só às reservas do próprio usuário.
• Validações de capacidade, período e disponibilidade, com erros padronizados da API.
• Página "Minhas reservas" com badge de status (depende do merge do PR do integrante 3).

Fora do MVP (depois do mid-term)
• Serviços adicionais enviados na reserva e somados ao valor_total (hoje aparecem só no resumo do checkout).
• Motivo do cancelamento exibido ao cliente.
• Histórico e auditoria das reservas no MongoDB e testes de concorrência (Parte 4 da Sprint 6).
• Guardar na reserva as idades das crianças, a opção não reembolsável e os horários de check-in e check-out.
• Pagamento real: o pagamento continua simulado (90% de aprovação).

Pendências antes do congelamento
[ ] Integrante 3 corrige a rota para /reservas e resolve o conflito do App.jsx no PR.
[ ] Rodar pytest na develop e registrar o resultado (passo 12): feito, 290 passaram.
[ ] Executar os passos 10 e 11 do roteiro e atualizar a tabela: feito, 409 e 422 confirmados.
[ ] Decidir se o admin pode ver reservas de outros usuários.