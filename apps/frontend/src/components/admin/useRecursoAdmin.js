import { useCallback, useEffect, useState } from 'react'
import { apiFetch } from '../../services/api'
import { mensagemDeErro } from '../../utils/admin'

// Listagem + operacoes de escrita de um recurso REST administrativo.
// estado: 'carregando' | 'pronto' | 'erro'
export function useRecursoAdmin(caminho) {
  const [itens, setItens] = useState([])
  const [estado, setEstado] = useState('carregando')
  const [erro, setErro] = useState('')

  const recarregar = useCallback(async () => {
    try {
      setItens(await apiFetch(caminho))
      setErro('')
      setEstado('pronto')
    } catch (e) {
      setErro(mensagemDeErro(e))
      setEstado('erro')
    }
  }, [caminho])

  useEffect(() => {
    recarregar()
  }, [recarregar])

  const criar = (corpo) =>
    apiFetch(caminho, { method: 'POST', body: JSON.stringify(corpo) })

  const atualizar = (id, corpo) =>
    apiFetch(`${caminho}/${id}`, { method: 'PUT', body: JSON.stringify(corpo) })

  const excluir = (id) => apiFetch(`${caminho}/${id}`, { method: 'DELETE' })

  return { itens, estado, erro, recarregar, criar, atualizar, excluir }
}