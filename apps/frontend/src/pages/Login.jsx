import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { apiFetch } from '../services/api'
import { mensagemDoErro } from '../utils/erros'

const MENSAGEM_CREDENCIAIS = 'E-mail ou senha incorretos'
import { useNavigate } from 'react-router-dom'
import { apiFetch } from '../services/api'
import { mensagemDeErro } from '../utils/mensagens'

export default function Login() {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const sessaoExpirada = location.state?.motivo === 'sessao_expirada'

  async function handleSubmit(event) {
    event.preventDefault()
    setErro('')
    setEnviando(true)

    try {
      const resposta = await apiFetch('/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          email,
          senha
        })
      })

      localStorage.setItem('token', resposta.access_token)

      // Volta para a tela em que a sessao expirou (ou para o inicio).
      navigate(location.state?.de || '/', { replace: true })
    } catch (erroApi) {
      // So o 401 significa credencial errada; 503 e falha de conexao tem mensagem propria.
      setErro(erroApi.status === 401 ? MENSAGEM_CREDENCIAIS : mensagemDoErro(erroApi))
    } finally {
      navigate('/minhas-reservas')
    } catch (e) {
      setErro(
        e.status === 401 || e.status === 400
          ? 'E-mail ou senha incorretos.'
          : mensagemDeErro(e, 'Não foi possível entrar. Tente novamente.'),
      )
      setEnviando(false)
    }
  }

  return (
    <div className="card shadow-sm">
      <div className="card-body p-4">
        <h2 className="mb-4">Login</h2>

        {sessaoExpirada && !erro && (
          <div className="alert alert-warning" role="alert">
            Sua sessão expirou. Faça login novamente para continuar.
          </div>
        )}

        {erro && (
          <div className="alert alert-danger" role="alert">
            {erro}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label htmlFor="login-email" className="form-label">E-mail</label>
            <input id="login-email"
              type="email"
              autoComplete="email"
              className="form-control"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>

          <div className="mb-3">
            <label htmlFor="login-senha" className="form-label">Senha</label>
            <input id="login-senha"
              type="password"
              autoComplete="current-password"
              className="form-control"
              value={senha}
              onChange={(event) => setSenha(event.target.value)}
              required
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={enviando}>
            {enviando ? 'Entrando...' : 'Entrar'}
          </button>
        </form>
      </div>
    </div>
  )
}