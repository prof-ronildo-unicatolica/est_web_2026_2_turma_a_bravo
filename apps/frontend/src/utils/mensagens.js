// Converte um erro de apiFetch em texto amigavel para a tela.
// - 401: sessao expirada.
// - Resposta do backend com mensagem propria (detail): usa a mensagem do backend.
// - Falha de rede, erro generico ("Erro na API: 500") ou sem mensagem: usa o texto padrao.
export function mensagemDeErro(erro, padrao) {
  if (!erro || erro.status === undefined) return padrao
  if (erro.status === 401) return 'Sua sessão expirou. Entre novamente.'

  const mensagem = String(erro.message ?? '').trim()
  if (!mensagem || mensagem.startsWith('Erro na API')) return padrao
  return mensagem
}
