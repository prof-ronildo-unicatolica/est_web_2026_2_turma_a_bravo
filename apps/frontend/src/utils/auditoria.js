export const POR_PAGINA_PADRAO = 20

// Contrato de GET /auditoria (docs/auditoria-api.md do backend):
// item = { id, operacao, responsavel, data_hora, dados }
// pagina = { itens, total, pagina, tamanho, total_paginas }
const CAMPOS_OPERACAO = ['operacao', 'tipo_evento', 'evento', 'acao']
const CAMPOS_RESPONSAVEL = ['responsavel', 'usuario_email', 'cliente_email', 'email']
const CAMPOS_DATA = ['data_hora', 'timestamp', 'criado_em', 'data']
const CAMPOS_ID = ['id', '_id']
// Campos que ja aparecem nas colunas da tabela; o restante vai para "detalhes".
const CAMPOS_PRINCIPAIS = new Set([
  ...CAMPOS_OPERACAO,
  ...CAMPOS_RESPONSAVEL,
  ...CAMPOS_DATA,
  ...CAMPOS_ID,
  'dados',
])

function primeiroValor(registro, campos) {
  for (const campo of campos) {
    const valor = registro?.[campo]
    if (valor !== undefined && valor !== null && valor !== '') return valor
  }
  return null
}

function textoDoValor(valor) {
  if (valor === null || valor === undefined) return '-'
  return typeof valor === 'object' ? JSON.stringify(valor) : String(valor)
}

// Os dados especificos de cada operacao vem em `dados`; campos soltos no proprio
// registro (formato antigo) tambem sao aceitos.
export function normalizarLog(registro, indice = 0) {
  const dados = registro?.dados && typeof registro.dados === 'object' ? registro.dados : {}
  const soltos = Object.fromEntries(
    Object.entries(registro ?? {}).filter(([campo]) => !CAMPOS_PRINCIPAIS.has(campo)),
  )
  const detalhes = Object.entries({ ...soltos, ...dados }).map(([campo, valor]) => ({
    campo,
    valor: textoDoValor(valor),
  }))

  return {
    id: String(primeiroValor(registro, CAMPOS_ID) ?? `linha-${indice}`),
    operacao: primeiroValor(registro, CAMPOS_OPERACAO) ?? '-',
    responsavel: primeiroValor(registro, CAMPOS_RESPONSAVEL) ?? '-',
    data: primeiroValor(registro, CAMPOS_DATA),
    detalhes,
  }
}

// Usa os campos da pagina enviados pelo backend (`tamanho`, `total_paginas`).
// Tambem aceita uma lista simples. `total_paginas` vem 0 sem resultados; a tela mostra 1.
export function normalizarPagina(resposta, pagina = 1, porPagina = POR_PAGINA_PADRAO) {
  const lista = Array.isArray(resposta) ? resposta : (resposta?.itens ?? [])
  const itens = lista.map(normalizarLog)
  const paginada = !Array.isArray(resposta) && resposta
  const total = Number(paginada?.total ?? itens.length)
  const tamanho = Number(paginada?.tamanho || porPagina)
  const paginaAtual = Number(paginada?.pagina || pagina)
  const totalPaginas = Math.max(1, Number(paginada?.total_paginas) || Math.ceil(total / tamanho))

  return { itens, total, pagina: paginaAtual, porPagina: tamanho, totalPaginas }
}

// Query string de GET /auditoria. Filtros vazios nao sao enviados.
export function montarQueryAuditoria(filtros = {}, pagina = 1, porPagina = POR_PAGINA_PADRAO) {
  const params = new URLSearchParams()
  const mapa = {
    operacao: filtros.operacao,
    responsavel: filtros.responsavel,
    data_inicio: filtros.dataInicio,
    data_fim: filtros.dataFim,
  }
  for (const [chave, valor] of Object.entries(mapa)) {
    const texto = (valor ?? '').trim()
    if (texto) params.set(chave, texto)
  }
  params.set('pagina', String(pagina))
  params.set('por_pagina', String(porPagina))
  return params.toString()
}

// Datas do periodo: inicio nao pode ser depois do fim.
export function validarPeriodo({ dataInicio, dataFim }) {
  if (dataInicio && dataFim && dataInicio > dataFim) {
    return 'A data inicial não pode ser posterior à data final.'
  }
  return ''
}

// O worker grava utcnow() sem fuso; sem sufixo o navegador leria como hora local.
export function formatarDataHoraLog(valor) {
  if (!valor) return '-'
  const texto = String(valor)
  const temFuso = /(Z|[+-]\d{2}:?\d{2})$/.test(texto)
  const data = new Date(temFuso ? texto : `${texto}Z`)
  if (Number.isNaN(data.getTime())) return '-'
  return data.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'medium' })
}

// Numeros de pagina a exibir: sempre a primeira, a ultima e a vizinhanca da atual.
export function paginasVisiveis(atual, totalPaginas, vizinhos = 2) {
  const numeros = []
  for (let n = 1; n <= totalPaginas; n += 1) {
    if (n === 1 || n === totalPaginas || Math.abs(n - atual) <= vizinhos) numeros.push(n)
  }
  return numeros
}
