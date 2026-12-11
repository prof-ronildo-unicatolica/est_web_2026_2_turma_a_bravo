
# Sprint 10 — CRUDs Administrativos

## 1. Objetivo

Documentar os endpoints administrativos de tarifas de
temporada, serviços adicionais e comodidades, facilitando
a integração entre backend e frontend.

## 2. Autenticação e autorização

As operações de consulta são públicas.

As operações de cadastro, atualização, exclusão e associação
de comodidades exigem autenticação JWT e permissão
administrativa (is_admin).

O token é obtido através de:

POST /api/v1/auth/login

Nas requisições administrativas, enviar o cabeçalho:

Authorization: Bearer TOKEN

Para requisições com corpo JSON, enviar também:

Content-Type: application/json

## 3. Tarifas de temporada

### Endpoints

| Método | Rota | Acesso | Sucesso |
|---|---|---|---|
| GET | /api/v1/tarifas-temporada | Público | 200 |
| GET | /api/v1/tarifas-temporada/{id} | Público | 200 |
| POST | /api/v1/tarifas-temporada | Admin | 201 |
| PUT | /api/v1/tarifas-temporada/{id} | Admin | 200 |
| DELETE | /api/v1/tarifas-temporada/{id} | Admin | 204 |

### Exemplo de cadastro

```json
{
  "hotel_id": "UUID_DO_HOTEL",
  "nome": "Alta temporada",
  "data_inicio": "2027-01-01",
  "data_fim": "2027-01-31",
  "percentual_ajuste": "20.00"
}
```

### Exemplo de atualização

```json
{
  "nome": "Temporada de férias",
  "percentual_ajuste": "25.00"
}
```

### Regras de validação

- O hotel informado deve existir.
- Todos os campos são obrigatórios no cadastro.
- O nome deve possuir entre 1 e 100 caracteres.
- Espaços nas extremidades do nome são removidos.
- Nomes vazios ou compostos por espaços são rejeitados.
- As datas devem seguir o formato AAAA-MM-DD.
- A data final não pode ser anterior à inicial.
- O percentual deve estar entre -100 e 999,99.
- São permitidas até duas casas decimais significativas.
- Não são permitidos períodos sobrepostos no mesmo hotel.
- As datas inicial e final são consideradas inclusivas.
- A atualização não gera conflito com a própria tarifa.
- Campos obrigatórios não podem receber valores nulos.
- Somente os campos enviados no PUT são atualizados.

### Observação para o frontend

A listagem retorna todas as tarifas cadastradas.

Atualmente, esse endpoint não possui filtro por hotel.
Caso necessário, o frontend pode filtrar os registros
utilizando o campo hotel_id.

## 4. Serviços adicionais

### Endpoints

| Método | Rota | Acesso | Sucesso |
|---|---|---|---|
| GET | /api/v1/servicos-adicionais | Público | 200 |
| GET | /api/v1/servicos-adicionais/{id} | Público | 200 |
| POST | /api/v1/servicos-adicionais | Admin | 201 |
| PUT | /api/v1/servicos-adicionais/{id} | Admin | 200 |
| DELETE | /api/v1/servicos-adicionais/{id} | Admin | 204 |

### Filtro por hotel

GET /api/v1/servicos-adicionais?hotel_id=UUID_DO_HOTEL

### Exemplo de cadastro

```json
{
  "hotel_id": "UUID_DO_HOTEL",
  "nome": "Café da manhã",
  "descricao": "Café da manhã completo",
  "preco": "50.00",
  "tipo_cobranca": "por_pessoa_dia"
}
```

### Exemplo de atualização

```json
{
  "nome": "Café da manhã especial",
  "preco": "75.00"
}
```

### Tipos de cobrança

| Valor | Descrição |
|---|---|
| por_pessoa_dia | Cobrança por pessoa e por dia |
| por_diaria | Cobrança por diária |
| por_servico | Cobrança por serviço |

### Regras de validação

- O hotel informado deve existir.
- O nome deve possuir entre 1 e 100 caracteres.
- Espaços nas extremidades do nome são removidos.
- Nomes vazios ou compostos por espaços são rejeitados.
- A descrição é opcional e possui até 255 caracteres.
- O preço deve estar entre 0 e 99.999.999,99.
- São permitidas até duas casas decimais significativas.
- O limite de preço respeita o tipo Numeric(10, 2).
- O tipo de cobrança deve corresponder a um valor permitido.
- Campos obrigatórios não podem receber valores nulos.
- A descrição pode receber null para remover seu conteúdo.
- Somente os campos enviados no PUT são atualizados.

## 5. Comodidades

### Endpoints

| Método | Rota | Acesso | Sucesso |
|---|---|---|---|
| GET | /api/v1/comodidades | Público | 200 |
| GET | /api/v1/comodidades/{id} | Público | 200 |
| POST | /api/v1/comodidades | Admin | 201 |
| PUT | /api/v1/comodidades/{id} | Admin | 200 |
| DELETE | /api/v1/comodidades/{id} | Admin | 204 |

### Exemplo de cadastro

```json
{
  "nome": "Piscina",
  "descricao": "Piscina externa"
}
```

### Exemplo de atualização

```json
{
  "nome": "Piscina aquecida",
  "descricao": "Piscina climatizada"
}
```

### Regras de validação

- O nome deve possuir entre 1 e 80 caracteres.
- Espaços nas extremidades do nome são removidos.
- Nomes vazios ou compostos por espaços são rejeitados.
- Não são permitidos nomes idênticos duplicados.
- O nome não pode receber null.
- A descrição é opcional e possui até 255 caracteres.
- A descrição pode receber null.
- A atualização e a exclusão acionam a sincronização
  dos hotéis afetados com o catálogo MongoDB.

## 6. Associação de comodidades aos hotéis

### Endpoints

| Método | Rota | Acesso | Sucesso |
|---|---|---|---|
| GET | /api/v1/hoteis/{hotel_id}/comodidades | Público | 200 |
| PUT | /api/v1/hoteis/{hotel_id}/comodidades | Admin | 200 |

### Exemplo de associação

```json
{
  "comodidade_ids": [
    "UUID_COMODIDADE_1",
    "UUID_COMODIDADE_2"
  ]
}
```

### Exemplo para remover todas as associações

```json
{
  "comodidade_ids": []
}
```

### Regras

- O hotel deve existir.
- Todas as comodidades informadas devem existir.
- IDs duplicados são rejeitados.
- O PUT substitui o conjunto de comodidades do hotel.
- Uma lista vazia remove todas as associações.
- A alteração aciona a sincronização do catálogo MongoDB.

## 7. Códigos de resposta HTTP

| Código | Significado |
|---|---|
| 200 | Consulta ou atualização realizada |
| 201 | Cadastro realizado |
| 204 | Exclusão realizada, sem corpo na resposta |
| 400 | Hotel informado não encontrado em tarifas ou serviços |
| 401 | Token inválido ou falha de autenticação |
| 403 | Acesso não autorizado |
| 404 | Registro solicitado não encontrado |
| 409 | Conflito de cadastro ou período sobreposto |
| 422 | Dados inválidos |

A ausência de autenticação pode retornar 401 ou 403,
conforme o mecanismo de segurança utilizado.

## 8. Orientações para integração com o frontend

- Utilizar o cliente HTTP existente no projeto.
- Enviar o token nas operações administrativas.
- Exibir mensagens de sucesso e erro.
- Validar os campos antes do envio.
- Manter as validações do backend como fonte de autoridade.
- Solicitar confirmação antes de excluir registros.
- Atualizar a listagem após cadastro, edição ou exclusão.
- Tratar respostas 204 sem tentar interpretar JSON.
- Tratar respostas 401 e 403 adequadamente.
- Exibir mensagens de conflito para respostas 409.
- Apresentar os erros de validação retornados com status 422.
- Enviar valores decimais preferencialmente como strings,
  utilizando ponto como separador decimal.
- Utilizar UUIDs reais retornados pela API nos exemplos.

## 9. Testes automatizados

### Testes existentes

| Arquivo | Quantidade |
|---|---:|
| test_tarifas_temporada.py | 8 |
| test_servicos_adicionais.py | 7 |
| test_comodidades.py | 6 |
| test_comodidade_service.py | 20 |
| Total | 41 |

### Novos testes da Sprint 10

| Arquivo | Quantidade |
|---|---:|
| test_sprint10_validacoes.py | 31 |
| test_sprint10_seguranca.py | 33 |
| test_sprint10_endpoints.py | 26 |
| Total | 90 |

### Resultados

- 41 testes existentes aprovados.
- 90 novos testes aprovados.
- 131 testes específicos aprovados em execução conjunta.
- 451 testes da suíte completa do backend aprovados.
- Nenhuma falha na execução final.
- 862 avisos registrados na suíte completa, pendentes de análise.

### Cenários contemplados

- Validação de nomes e valores.
- Limites de preços e percentuais.
- Autenticação JWT.
- Autorização administrativa.
- Rejeição de tokens inválidos.
- Cadastro, consulta, atualização e exclusão.
- Conflitos de períodos de tarifas.
- Associação e remoção de comodidades.
- Rejeição de campos nulos e IDs duplicados.

## 10. Execução dos testes

A partir da pasta apps/services/core-service:

```bash
python -m pytest tests/test_tarifas_temporada.py tests/test_servicos_adicionais.py tests/test_comodidades.py tests/test_comodidade_service.py tests/test_sprint10_validacoes.py tests/test_sprint10_seguranca.py tests/test_sprint10_endpoints.py -v
```

## 11. Situação da implementação

- CRUDs administrativos existentes revisados.
- Schemas aprimorados.
- Testes complementares implementados.
- Contratos dos endpoints preservados.
- Documentação disponibilizada para integração.

## 12. Pendências de validação

- Testes conjuntos dos três CRUDs concluídos: 131 aprovados.
- Suíte completa do backend concluída: 451 aprovados.
- Validar a integração com PostgreSQL e MongoDB reais.
- Validar a execução no ambiente Docker.
- Integrar com o painel administrativo do frontend.
- Resolver a dependência da correção de gestao.py.
- Revisar os avisos de compatibilidade das dependências.

Os testes locais foram realizados utilizando SQLite
e MongoDB simulado.

As credenciais demonstrativas existentes no mecanismo
de autenticação deverão ser revisadas antes de uma
implantação em produção.

## 13. Escopo

Este documento contempla a parte 1 da Sprint 10:
CRUDs administrativos de tarifas de temporada,
serviços adicionais e comodidades.

A implementação da trilha de auditoria (UC11) e dos
painéis administrativos pertence às demais partes
da Sprint 10.
