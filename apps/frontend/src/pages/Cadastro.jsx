import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiFetch } from '../services/api'
import { mensagemDeErro } from '../utils/mensagens'

export default function Cadastro() {
  const [nome, setNome] = useState('')
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [enviando, setEnviando] = useState(false)
  const navigate = useNavigate()
  const temporizador = useRef(null)

  // Evita navegar depois de sair da tela.
  useEffect(() => () => clearTimeout(temporizador.current), [])

  async function handleSubmit(event) {
    event.preventDefault()

    setErro('')
    setSucesso('')
    setEnviando(true)

    try {
      await apiFetch('/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          nome,
          email,
          senha
        })
      })

      setSucesso('Cadastro realizado com sucesso!')
      setEnviando(false)

      temporizador.current = setTimeout(() => {
        navigate('/login')
      }, 1500)
    } catch (e) {
      setErro(mensagemDeErro(e, 'Não foi possível realizar o cadastro.'))
      setEnviando(false)
    }
  }

  return (
    <div className="card shadow-sm">
      <div className="card-body p-4">
        <h2 className="mb-4">Cadastro</h2>

        {erro && (
          <div className="alert alert-danger" role="alert">
            {erro}
          </div>
        )}

        {sucesso && (
          <div className="alert alert-success" role="status">
            {sucesso}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label htmlFor="cadastro-nome" className="form-label">Nome</label>
            <input id="cadastro-nome"
              type="text"
              autoComplete="name"
              className="form-control"
              value={nome}
              onChange={(event) => setNome(event.target.value)}
              required
            />
          </div>

          <div className="mb-3">
            <label htmlFor="cadastro-email" className="form-label">E-mail</label>
            <input id="cadastro-email"
              type="email"
              autoComplete="email"
              className="form-control"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>

          <div className="mb-3">
            <label htmlFor="cadastro-senha" className="form-label">Senha</label>
            <input id="cadastro-senha"
              type="password"
              autoComplete="new-password"
              className="form-control"
              value={senha}
              onChange={(event) => setSenha(event.target.value)}
              minLength="6"
              required
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={enviando || Boolean(sucesso)}>
            {enviando ? 'Cadastrando...' : 'Cadastrar'}
          </button>
        </form>
      </div>
    </div>
  )
}