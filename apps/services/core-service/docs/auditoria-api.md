# API da trilha de auditoria (UC11)

## 1. Objetivo

Documentar a consulta administrativa dos registros de auditoria, facilitando a integração entre backend e frontend.

## 2. Autenticação e autorização

Somente administradores (`is_admin`) acessam a trilha. O token é obtido em `POST /api/v1/auth/login` e enviado no cabeçalho:

```text
Authorization: Bearer TOKEN
```

## 3. Endpoint

| Método | Rota | Acesso | Sucesso |
| :--- | :--- | :--- | :--- |
| GET | /api/v1/auditoria | Admin | 200 |

### Parâmetros de consulta (todos opcionais)

| Parâmetro | Padrão | Descrição |
| :--- | :--- | :--- |
| `pagina` | 1 | Página, a partir de 1 |
| `por_pagina` | 20 | Itens por página, de 1 a 100 |
| `ordem` | `desc` | `desc` (mais recentes primeiro) ou `asc` |
| `operacao` | | Nome exato da operação, ex.: `disciplina.criada` |
| `responsavel` | | E-mail exato do responsável |
| `data_inicio` | | `AAAA-MM-DD`, em UTC, inclusiva |
| `data_fim` | | `AAAA-MM-DD`, em UTC, inclusiva |

Filtros combinados funcionam como "E": o registro precisa atender a todos.

## 4. Resposta 200

```json
{
  "itens": [
    {
      "id": "6756a1c2f4a1b2c3d4e5f607",
      "operacao": "reserva_cancelada_pelo_cliente",
      "responsavel": "cliente@hotel.com",
      "data_hora": "2026-12-08T14:20:31.512000Z",
      "dados": {
        "reserva_id": "uuid",
        "status_anterior": "Confirmada",
        "status_novo": "Cancelada",
        "valor_total": "900.00",
        "valor_multa": "180.00",
        "valor_reembolso": "720.00",
        "data_cancelamento": "2026-12-08T14:20:31.480000+00:00"
      }
    },
    {
      "id": "6756a0b1f4a1b2c3d4e5f601",
      "operacao": "disciplina.criada",
      "responsavel": null,
      "data_hora": "2026-12-07T13:45:10.123456Z",
      "dados": {
        "disciplina_id": "uuid",
        "nome": "Desenvolvimento Web",
        "ano": 2026,
        "semestre": 2,
        "professor_id": "uuid"
      }
    }
  ],
  "total": 2,
  "pagina": 1,
  "tamanho": 20,
  "total_paginas": 1
}
```

### Campos da página

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `itens` | lista | Registros da página, na ordem pedida |
| `total` | inteiro | Total de registros que atendem aos filtros |
| `pagina` | inteiro | Página retornada |
| `tamanho` | inteiro | Itens por página (corresponde ao parâmetro `por_pagina`) |
| `total_paginas` | inteiro | Total de páginas (`0` quando não há resultados) |

### Campos de cada item

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `id` | texto | Identificador do registro |
| `operacao` | texto ou `null` | Nome da operação realizada |
| `responsavel` | texto ou `null` | E-mail de quem executou a operação |
| `data_hora` | texto ISO 8601 (UTC) ou `null` | Momento em que o log foi gravado |
| `dados` | objeto | Demais campos do registro, que variam conforme a operação |

## 5. Operações registradas

| `operacao` | `responsavel` | Campos em `dados` |
| :--- | :--- | :--- |
| `disciplina.criada` | sempre `null` | `disciplina_id`, `nome`, `ano`, `semestre`, `professor_id` |
| `reserva_cancelada_pelo_cliente` | e-mail do cliente | `reserva_id`, `status_anterior`, `status_novo`, `valor_total`, `valor_multa`, `valor_reembolso`, `data_cancelamento` |

Valores monetários chegam como texto (ex.: `"180.00"`).

## 6. Erros

O corpo do erro segue o padrão `{"detail": "mensagem", "codigo": "codigo_do_erro"}`.

| Status | `codigo` | Quando |
| :--- | :--- | :--- |
| 401 | `nao_autenticado` | Token inválido ou expirado |
| 403 | `acesso_negado` | Sem token ou usuário não administrador |
| 422 | `validacao` | Parâmetro em formato inválido |
| 422 | `periodo_invalido` | `data_fim` anterior a `data_inicio` |
| 500 | `erro_interno` | Falha inesperada, como MongoDB indisponível |

## 7. Uso no frontend

```javascript
import { apiFetch } from '../services/api'

const params = new URLSearchParams({ pagina: 1, por_pagina: 20, ordem: 'desc' })
const resposta = await apiFetch(`/auditoria?${params}`)

for (const item of resposta.itens) {
  const quando = item.data_hora
    ? new Date(item.data_hora).toLocaleString('pt-BR')
    : '-'
  console.log(item.operacao, item.responsavel ?? '-', quando)
}
```

## 8. Origem dos dados

Coleção `logs_auditoria` do MongoDB, gravada pelo `audit_worker` a partir da fila `audit.logs`. A `data_hora` é o momento da gravação do log, que pode ocorrer alguns segundos depois da operação.