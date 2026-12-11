import {
  ehIndisponibilidade,
  mensagemPadrao,
  tipoDoStatus,
} from '../utils/erros.js'

const baseURL = 'http://localhost:8000/api/v1'

// Eventos globais: quem quiser reagir (banner, redirecionamento) escuta na window.
const EVENTO_SESSAO_EXPIRADA = 'api:sessao-expirada'
const EVENTO_INDISPONIVEL = 'api:indisponivel'
const EVENTO_DISPONIVEL = 'api:disponivel'

// Consultas (GET) sao repetidas se o servidor estiver reiniciando ou indisponivel.
const ATRASOS_PADRAO_MS = [500, 1500]
const STATUS_TRANSITORIOS = [502, 503, 504]
const ROTAS_DE_AUTENTICACAO = ['/auth/login', '/auth/register']

function emitir(nome, detalhe) {
  if (typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent(nome, { detail: detalhe }))
}

function esperar(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

async function buscarComRetentativas(url, init, atrasos) {
  for (let tentativa = 0; ; tentativa += 1) {
    const ultima = tentativa >= atrasos.length

    try {
      const response = await fetch(url, init)
      if (ultima || !STATUS_TRANSITORIOS.includes(response.status)) return response
    } catch (erroDeRede) {
      if (ultima) throw erroDeRede
    }

    await esperar(atrasos[tentativa])
  }
}

async function lerCorpoDeErro(response) {
  try {
    return await response.json()
  } catch {
    // Resposta sem JSON (ex.: pagina de erro do proxy): usa a mensagem padrao.
    return {}
  }
}

function textoDoDetalhe(corpo) {
  if (typeof corpo?.detail === 'string') return corpo.detail

  if (Array.isArray(corpo?.detail)) {
    return corpo.detail
      .map((item) => item.msg || item.mensagem || '')
      .filter(Boolean)
      .join('; ')
  }

  return ''
}

function criarErro(status, corpo) {
  const tipo = tipoDoStatus(status)
  // O 401 mantem a mensagem '401', usada pelas telas para detectar sessao expirada.
  const mensagem =
    status === 401
      ? '401'
      : textoDoDetalhe(corpo) || mensagemPadrao(tipo) || `Erro na API: ${status}`

  const erro = new Error(mensagem)
  erro.status = status
  erro.tipo = tipo
  erro.codigo = corpo?.codigo
  return erro
}

function sinalizarEstado(erro) {
  if (ehIndisponibilidade(erro.tipo)) {
    emitir(EVENTO_INDISPONIVEL, { mensagem: erro.message })
  } else {
    // Qualquer resposta que nao seja de indisponibilidade prova que o servidor voltou.
    emitir(EVENTO_DISPONIVEL)
  }
}

function tratarSessao(erro, endpoint, tinhaToken) {
  if (erro.status !== 401 || ROTAS_DE_AUTENTICACAO.includes(endpoint)) return

  localStorage.removeItem('token')
  if (tinhaToken) emitir(EVENTO_SESSAO_EXPIRADA)
}

async function apiFetch(endpoint, options = {}) {
  const { atrasosMs, ...opcoes } = options
  const token = localStorage.getItem('token')
  const metodo = (opcoes.method ?? 'GET').toUpperCase()
  const atrasos = atrasosMs ?? (metodo === 'GET' ? ATRASOS_PADRAO_MS : [])

  const headers = {
    'Content-Type': 'application/json',
    ...opcoes.headers,
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response

  try {
    response = await buscarComRetentativas(
      `${baseURL}${endpoint}`,
      { ...opcoes, headers },
      atrasos,
    )
  } catch {
    const erro = criarErro(0, {})
    sinalizarEstado(erro)
    throw erro
  }

  if (!response.ok) {
    const erro = criarErro(response.status, await lerCorpoDeErro(response))
    sinalizarEstado(erro)
    tratarSessao(erro, endpoint, Boolean(token))
    throw erro
  }

  emitir(EVENTO_DISPONIVEL)

  if (response.status === 204 || response.status === 205) {
    return null
  }

  return response.json()
}

export {
  baseURL,
  apiFetch,
  EVENTO_SESSAO_EXPIRADA,
  EVENTO_INDISPONIVEL,
  EVENTO_DISPONIVEL,
}