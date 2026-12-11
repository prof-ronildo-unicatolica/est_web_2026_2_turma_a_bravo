import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'

// Ambiente de navegador simulado, criado antes de importar o modulo.
class EventoComDetalhe extends Event {
  constructor(tipo, init) {
    super(tipo)
    this.detail = init?.detail
  }
}

const armazenamento = new Map()
globalThis.CustomEvent = EventoComDetalhe
globalThis.window = new EventTarget()
globalThis.localStorage = {
  getItem: (chave) => armazenamento.get(chave) ?? null,
  setItem: (chave, valor) => armazenamento.set(chave, String(valor)),
  removeItem: (chave) => armazenamento.delete(chave),
}

const {
  apiFetch,
  EVENTO_DISPONIVEL,
  EVENTO_INDISPONIVEL,
  EVENTO_SESSAO_EXPIRADA,
} = await import('../src/services/api.js')

let chamadas
let eventos

function resposta(status, corpo) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => {
      if (corpo === undefined) throw new Error('sem corpo')
      return corpo
    },
  }
}

// Cada chamada ao fetch consome a proxima resposta; uma Error vira falha de rede.
function simularFetch(...respostas) {
  globalThis.fetch = async (url, init) => {
    chamadas.push({ url, init })
    const proxima = respostas[Math.min(chamadas.length, respostas.length) - 1]
    if (proxima instanceof Error) throw proxima
    return proxima
  }
}

// Ouvintes registrados uma unica vez; cada teste zera a lista em beforeEach.
for (const nome of [EVENTO_SESSAO_EXPIRADA, EVENTO_INDISPONIVEL, EVENTO_DISPONIVEL]) {
  globalThis.window.addEventListener(nome, () => eventos.push(nome))
}

beforeEach(() => {
  chamadas = []
  eventos = []
  armazenamento.clear()
})

const SEM_ESPERA = { atrasosMs: [0, 0] }

test('sucesso devolve o JSON, envia o token e sinaliza que o sistema esta disponivel', async () => {
  armazenamento.set('token', 'abc')
  simularFetch(resposta(200, { ok: true }))

  const dados = await apiFetch('/health')

  assert.deepEqual(dados, { ok: true })
  assert.equal(chamadas[0].init.headers.Authorization, 'Bearer abc')
  assert.deepEqual(eventos, [EVENTO_DISPONIVEL])
})

test('204 devolve null', async () => {
  simularFetch(resposta(204))
  assert.equal(await apiFetch('/comodidades/1', { method: 'DELETE' }), null)
})

test('401 com token remove a sessao e avisa que ela expirou', async () => {
  armazenamento.set('token', 'abc')
  simularFetch(resposta(401, { detail: 'Token invalido' }))

  await assert.rejects(apiFetch('/reservas'), (erro) => {
    assert.equal(erro.status, 401)
    assert.equal(erro.message, '401')
    assert.equal(erro.tipo, 'sessao')
    return true
  })

  assert.equal(armazenamento.has('token'), false)
  assert.ok(eventos.includes(EVENTO_SESSAO_EXPIRADA))
})

test('401 no login (senha errada) nao dispara sessao expirada', async () => {
  simularFetch(resposta(401, { detail: 'E-mail ou senha incorretos' }))

  await assert.rejects(apiFetch('/auth/login', { method: 'POST', body: '{}' }), { status: 401 })

  assert.equal(eventos.includes(EVENTO_SESSAO_EXPIRADA), false)
})

test('401 sem token nao dispara sessao expirada', async () => {
  simularFetch(resposta(401, {}))

  await assert.rejects(apiFetch('/reservas'), { status: 401 })

  assert.equal(eventos.includes(EVENTO_SESSAO_EXPIRADA), false)
})

test('503 repete a consulta, usa a mensagem do backend e avisa a indisponibilidade', async () => {
  simularFetch(resposta(503, { detail: 'Servico temporariamente indisponivel' }))

  await assert.rejects(apiFetch('/hoteis', SEM_ESPERA), (erro) => {
    assert.equal(erro.status, 503)
    assert.equal(erro.tipo, 'indisponivel')
    assert.equal(erro.message, 'Servico temporariamente indisponivel')
    return true
  })

  assert.equal(chamadas.length, 3)
  assert.ok(eventos.includes(EVENTO_INDISPONIVEL))
})

test('503 sem corpo JSON usa a mensagem padrao', async () => {
  simularFetch(resposta(503))

  await assert.rejects(apiFetch('/hoteis', { atrasosMs: [] }), (erro) => {
    assert.match(erro.message, /temporariamente indisponível/)
    return true
  })
})

test('503 em POST nao e repetido (evita reserva duplicada)', async () => {
  simularFetch(resposta(503, { detail: 'Nao foi possivel registrar a reserva' }))

  await assert.rejects(apiFetch('/reservas', { method: 'POST', body: '{}' }), { status: 503 })

  assert.equal(chamadas.length, 1)
})

test('falha de rede vira erro de conexao com mensagem amigavel', async () => {
  simularFetch(new TypeError('Failed to fetch'))

  await assert.rejects(apiFetch('/hoteis', SEM_ESPERA), (erro) => {
    assert.equal(erro.status, 0)
    assert.equal(erro.tipo, 'conexao')
    assert.match(erro.message, /conectar ao servidor/)
    return true
  })

  assert.equal(chamadas.length, 3)
  assert.ok(eventos.includes(EVENTO_INDISPONIVEL))
})

test('recuperacao: 503 seguido de 200 devolve os dados e limpa o aviso', async () => {
  simularFetch(resposta(503, {}), resposta(200, [{ id: 'h1' }]))

  const dados = await apiFetch('/hoteis', SEM_ESPERA)

  assert.deepEqual(dados, [{ id: 'h1' }])
  assert.equal(chamadas.length, 2)
  assert.deepEqual(eventos, [EVENTO_DISPONIVEL])
})

test('404 nao e repetido, mantem a mensagem do backend e conta como servidor disponivel', async () => {
  simularFetch(resposta(404, { detail: 'Reserva nao encontrada', codigo: 'nao_encontrado' }))

  await assert.rejects(apiFetch('/reservas/x', SEM_ESPERA), (erro) => {
    assert.equal(erro.status, 404)
    assert.equal(erro.message, 'Reserva nao encontrada')
    assert.equal(erro.codigo, 'nao_encontrado')
    return true
  })

  assert.equal(chamadas.length, 1)
  assert.deepEqual(eventos, [EVENTO_DISPONIVEL])
})

test('422 com lista de erros junta as mensagens', async () => {
  simularFetch(resposta(422, { detail: [{ msg: 'campo obrigatorio' }, { msg: 'valor invalido' }] }))

  await assert.rejects(apiFetch('/reservas', { method: 'POST', body: '{}' }), {
    message: 'campo obrigatorio; valor invalido',
  })
})