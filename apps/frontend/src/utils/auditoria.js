export const POR_PAGINA_PADRAO = 20

const CAMPOS_OPERACAO = ['operacao', 'tipo_evento', 'evento', 'acao']
const CAMPOS_RESPONSAVEL = ['responsavel', 'usuario_email', 'usuario', 'cliente_email', 'email']
const CAMPOS_DATA = ['timestamp', 'data_hora', 'criado_em', 'data']
const CAMPOS_ID = ['id', '_id']
// Campos que ja aparecem nas colunas da tabela; o restante vai para "detalhes".
const CAMPOS_PRINCIPAIS = new Set([
  ...CAMPOS_OPERACAO,
  ...CAMPOS_RESPONSAVEL,
  ...CAMPOS_DATA,
  ...CAMPOS_ID,
])

function primeiroValor(registro, campos) {
  for (const campo of campos) {
    const valor = registro?.[campo]
    if (valor !== undefined && valor !== null && valor !== '') return valor
  }
  return null
}

// Os registros do MongoDB tem formatos diferentes conforme o evento que os gerou
// (tipo_evento, evento...). Aqui tudo vira o mesmo formato para a tabela.
export function normalizarLog(registro, indice = 0) {
  const detalhes = Object.entries(registro ?? {})
    .filter(([campo]) => !CAMPOS_PRINCIPAIS.has(campo))
    .map(([campo, valor]) => ({
      campo,
      valor: typeof valor === 'object' && valor !== null ? JSON.stringify(valor) : String(valor),
    }))

  return {
    id: String(primeiroValor(registro, CAMPOS_ID) ?? `linha-${indice}`),
    operacao: primeiroValor(registro, CAMPOS_OPERACAO) ?? '-',
    responsavel: primeiroValor(registro, CAMPOS_RESPONSAVEL) ?? '-',
    data: primeiroValor(registro, CAMPOS_DATA),
    detalhes,
  }
}

// Aceita a resposta paginada ({itens|items|logs|dados, total, pagina, por_pagina})
// ou uma lista simples. Sem total informado, usa a quantidade de itens recebidos.
export function normalizarPagina(resposta, pagina = 1, porPagina = POR_PAGINA_PADRAO) {
  const lista = Array.isArray(resposta)
    ? resposta
    : (resposta?.itens ?? resposta?.items ?? resposta?.logs ?? resposta?.dados ?? [])
  const itens = lista.map(normalizarLog)
  const total = Number(Array.isArray(resposta) ? itens.length : (resposta?.total ?? itens.length))
  const tamanho = Number(
    (Array.isArray(resposta) ? null : (resposta?.por_pagina ?? resposta?.limite)) || porPagina,
  )
  const paginaAtual = Number((Array.isArray(resposta) ? null : resposta?.pagina) || pagina)
  const totalPaginas = Math.max(1, Math.ceil(total / tamanho))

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
