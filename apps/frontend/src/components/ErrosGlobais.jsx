import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  apiFetch,
  EVENTO_DISPONIVEL,
  EVENTO_INDISPONIVEL,
  EVENTO_SESSAO_EXPIRADA,
} from '../services/api'

// Faixa de aviso exibida enquanto a API estiver indisponivel (503 ou sem conexao).
// Some sozinha assim que qualquer requisicao voltar a funcionar.
export function AvisoIndisponibilidade() {
  const [mensagem, setMensagem] = useState('')
  const [verificando, setVerificando] = useState(false)

  useEffect(() => {
    const aoFalhar = (evento) => setMensagem(evento.detail?.mensagem || 'Servidor indisponível.')
    const aoRecuperar = () => setMensagem('')

    window.addEventListener(EVENTO_INDISPONIVEL, aoFalhar)
    window.addEventListener(EVENTO_DISPONIVEL, aoRecuperar)

    return () => {
      window.removeEventListener(EVENTO_INDISPONIVEL, aoFalhar)
      window.removeEventListener(EVENTO_DISPONIVEL, aoRecuperar)
    }
  }, [])

  async function verificarNovamente() {
    setVerificando(true)
    try {
      // Se responder, o evento de recuperacao esconde o aviso.
      await apiFetch('/health', { atrasosMs: [] })
    } catch {
      // O proprio apiFetch ja atualiza o aviso.
    } finally {
      setVerificando(false)
    }
  }

  if (!mensagem) return null

  return (
    <div className="alert alert-warning d-flex flex-column flex-sm-row align-items-sm-center gap-2" role="alert">
      <div className="flex-grow-1">
        <strong>Sistema com instabilidade.</strong> {mensagem}
      </div>
      <button
        type="button"
        className="btn btn-outline-dark btn-sm"
        onClick={verificarNovamente}
        disabled={verificando}
      >
        {verificando ? 'Verificando...' : 'Verificar novamente'}
      </button>
    </div>
  )
}

// Quando o token expira em qualquer tela, leva para o login e volta para ela depois.
export function OuvinteSessao() {
  const navigate = useNavigate()

  useEffect(() => {
    function aoExpirar() {
      navigate('/login', {
        replace: true,
        state: { motivo: 'sessao_expirada', de: window.location.pathname },
      })
    }

    window.addEventListener(EVENTO_SESSAO_EXPIRADA, aoExpirar)
    return () => window.removeEventListener(EVENTO_SESSAO_EXPIRADA, aoExpirar)
  }, [navigate])

  return null
}