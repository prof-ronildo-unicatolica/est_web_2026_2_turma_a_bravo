export const MENSAGENS = {
  conexao: 'Não foi possível conectar ao servidor. Verifique sua conexão e tente novamente.',
  indisponivel: 'O serviço está temporariamente indisponível. Tente novamente em instantes.',
  interno: 'Ocorreu um erro inesperado no servidor. Tente novamente em instantes.',
  sessao: 'Sua sessão expirou. Faça login novamente.',
  permissao: 'Você não tem permissão para realizar esta operação.',
}

// Status 0 representa falha de rede (a requisicao nem chegou ao servidor).
export function tipoDoStatus(status) {
  if (status === 0) return 'conexao'
  if (status === 401) return 'sessao'
  if (status === 403) return 'permissao'
  if (status === 502 || status === 503 || status === 504) return 'indisponivel'
  if (status >= 500) return 'interno'
  return 'requisicao'
}

export function ehIndisponibilidade(tipo) {
  return tipo === 'conexao' || tipo === 'indisponivel'
}

export function mensagemPadrao(tipo) {
  return MENSAGENS[tipo] ?? null
}

export function mensagemDoErro(erro) {
  if (erro?.tipo === 'sessao') return MENSAGENS.sessao
  return erro?.message || 'Não foi possível concluir a operação.'
}