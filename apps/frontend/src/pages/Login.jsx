import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiFetch } from '../services/api'
import { mensagemDeErro } from '../utils/mensagens'

export default function Login() {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const navigate = useNavigate()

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