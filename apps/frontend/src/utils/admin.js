export const TIPOS_COBRANCA = [
  { valor: 'por_pessoa_dia', rotulo: 'Por pessoa e por dia' },
  { valor: 'por_diaria', rotulo: 'Por diária' },
  { valor: 'por_servico', rotulo: 'Por serviço' },
]

const DECIMAL = /^-?\d+(\.\d{1,2})?$/
const LIMITE_DESCRICAO = 255
const LIMITE_PRECO = 99999999.99

export function normalizarDecimal(texto) {
  return String(texto ?? '').trim().replace(',', '.')
}

// Devolve o numero ou null quando o texto nao e um decimal com ate 2 casas.
export function lerDecimal(texto) {
  const normalizado = normalizarDecimal(texto)
  return DECIMAL.test(normalizado) ? Number(normalizado) : null
}

function textoOuNulo(texto) {
  const limpo = String(texto ?? '').trim()
  return limpo || null
}

function validarNome(nome, limite, erros) {
  const limpo = String(nome ?? '').trim()
  if (!limpo) {
    erros.nome = 'Informe o nome.'
  } else if (limpo.length > limite) {
    erros.nome = `O nome deve ter no máximo ${limite} caracteres.`
  }
}

function validarDescricao(descricao, erros) {
  if (String(descricao ?? '').length > LIMITE_DESCRICAO) {
    erros.descricao = `A descrição deve ter no máximo ${LIMITE_DESCRICAO} caracteres.`
  }
}

export function validarComodidade(valores) {
  const erros = {}
  validarNome(valores.nome, 80, erros)
  validarDescricao(valores.descricao, erros)
  return erros
}

function validarPreco(texto, erros) {
  const preco = lerDecimal(texto)
  if (preco === null) {
    erros.preco = 'Informe um valor válido, com até 2 casas decimais.'
  } else if (preco < 0 || preco > LIMITE_PRECO) {
    erros.preco = 'O preço deve estar entre 0 e 99.999.999,99.'
  }
}

export function validarServico(valores) {
  const erros = {}
  if (!valores.hotel_id) erros.hotel_id = 'Selecione o hotel.'
  validarNome(valores.nome, 100, erros)
  validarDescricao(valores.descricao, erros)
  validarPreco(valores.preco, erros)
  if (!TIPOS_COBRANCA.some((tipo) => tipo.valor === valores.tipo_cobranca)) {
    erros.tipo_cobranca = 'Selecione o tipo de cobrança.'
  }
  return erros
}

function validarPeriodo(valores, erros) {
  if (!valores.data_inicio) erros.data_inicio = 'Informe a data inicial.'
  if (!valores.data_fim) erros.data_fim = 'Informe a data final.'
  // Datas ISO (AAAA-MM-DD) podem ser comparadas como texto.
  if (valores.data_inicio && valores.data_fim && valores.data_fim < valores.data_inicio) {
    erros.data_fim = 'A data final não pode ser anterior à inicial.'
  }
}

function validarPercentual(texto, erros) {
  const percentual = lerDecimal(texto)
  if (percentual === null) {
    erros.percentual_ajuste = 'Informe um percentual válido, com até 2 casas decimais.'
  } else if (percentual < -100 || percentual > 999.99) {
    erros.percentual_ajuste = 'O percentual deve estar entre -100 e 999,99.'
  }
}

export function validarTarifa(valores) {
  const erros = {}
  if (!valores.hotel_id) erros.hotel_id = 'Selecione o hotel.'
  validarNome(valores.nome, 100, erros)
  validarPeriodo(valores, erros)
  validarPercentual(valores.percentual_ajuste, erros)
  return erros
}

export function montarComodidade(valores) {
  return { nome: valores.nome.trim(), descricao: textoOuNulo(valores.descricao) }
}

export function montarServico(valores) {
  return {
    hotel_id: valores.hotel_id,
    nome: valores.nome.trim(),
    descricao: textoOuNulo(valores.descricao),
    preco: normalizarDecimal(valores.preco),
    tipo_cobranca: valores.tipo_cobranca,
  }
}

export function montarTarifa(valores) {
  return {
    hotel_id: valores.hotel_id,
    nome: valores.nome.trim(),
    data_inicio: valores.data_inicio,
    data_fim: valores.data_fim,
    percentual_ajuste: normalizarDecimal(valores.percentual_ajuste),
  }
}

export function formatarPreco(valor) {
  return Number(valor).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

export function formatarPercentual(valor) {
  const numero = Number(valor)
  const texto = numero.toLocaleString('pt-BR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
  return `${numero > 0 ? '+' : ''}${texto}%`
}

export function rotuloCobranca(valor) {
  return TIPOS_COBRANCA.find((tipo) => tipo.valor === valor)?.rotulo ?? valor
}

export function nomeDoHotel(hoteis, hotelId) {
  return hoteis.find((hotel) => hotel.id === hotelId)?.nome ?? 'Hotel não encontrado'
}

export function mensagemDeErro(erro) {
  if (erro.status === 401) return 'Sua sessão expirou. Faça login novamente.'
  if (erro.status === 403) return 'Você não tem permissão para realizar esta operação.'
  return erro.message || 'Não foi possível concluir a operação.'
}