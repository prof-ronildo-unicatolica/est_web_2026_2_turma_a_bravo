import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import ProtectedRoute from '../../src/components/ProtectedRoute'
import Login from '../../src/pages/Login'
import { renderizarNaRota, rotaAtual, simularApi } from './ajudantes.jsx'

const USUARIO = { id: 'u1', nome: 'Ana', email: 'ana@x.com', is_admin: false }
const ADMIN = { ...USUARIO, is_admin: true }

describe('ProtectedRoute', () => {
  it('sem token redireciona para o login sem chamar a API', () => {
    const api = simularApi()
    const tela = renderizarNaRota(
      <ProtectedRoute><p>Area privada</p></ProtectedRoute>,
      { caminho: '/perfil', padrao: '/perfil' },
    )

    expect(rotaAtual(tela)).toBe('/login')
    expect(api.chamadas).toHaveLength(0)
  })

  it('com sessao valida mostra o conteudo', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': USUARIO })
    renderizarNaRota(<ProtectedRoute><p>Area privada</p></ProtectedRoute>)

    expect(await screen.findByText('Area privada')).toBeInTheDocument()
  })

  it('mostra aviso de verificacao enquanto consulta o usuario', () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': () => new Promise(() => {}) })
    renderizarNaRota(<ProtectedRoute><p>Area privada</p></ProtectedRoute>)

    expect(screen.getByText('Verificando acesso...')).toBeInTheDocument()
    expect(screen.queryByText('Area privada')).not.toBeInTheDocument()
  })

  it('token expirado (401) volta para o login e limpa o token', async () => {
    localStorage.setItem('token', 'velho')
    simularApi({ 'GET /auth/me': { status: 401, corpo: { detail: 'expirado' } } })
    const tela = renderizarNaRota(<ProtectedRoute><p>Area privada</p></ProtectedRoute>, { padrao: '/' })

    await waitFor(() => expect(rotaAtual(tela)).toBe('/login'))
    expect(localStorage.getItem('token')).toBeNull()
  })

  it('area de admin bloqueia usuario comum com mensagem de acesso restrito', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': USUARIO })
    renderizarNaRota(<ProtectedRoute adminOnly><p>Painel</p></ProtectedRoute>)

    expect(await screen.findByText('Acesso restrito a administradores.')).toBeInTheDocument()
    expect(screen.queryByText('Painel')).not.toBeInTheDocument()
  })

  it('area de admin libera o administrador', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': ADMIN })
    renderizarNaRota(<ProtectedRoute adminOnly><p>Painel</p></ProtectedRoute>)

    expect(await screen.findByText('Painel')).toBeInTheDocument()
  })
})

describe('Login', () => {
  async function preencherEEnviar(usuario, email = 'ana@x.com', senha = 'segredo1') {
    await usuario.type(screen.getByLabelText('E-mail'), email)
    await usuario.type(screen.getByLabelText('Senha'), senha)
    await usuario.click(screen.getByRole('button', { name: 'Entrar' }))
  }

  it('login valido guarda o token e vai para Minhas reservas', async () => {
    const usuario = userEvent.setup()
    const api = simularApi({ 'POST /auth/login': { access_token: 'tok-123', token_type: 'bearer' } })
    const tela = renderizarNaRota(<Login />, { caminho: '/login', padrao: '/login' })

    await preencherEEnviar(usuario)

    await waitFor(() => expect(rotaAtual(tela)).toBe('/minhas-reservas'))
    expect(localStorage.getItem('token')).toBe('tok-123')
    expect(api.chamadasPara('POST', '/auth/login')[0].corpo).toEqual({ email: 'ana@x.com', senha: 'segredo1' })
  })

  it('credenciais invalidas mostram a mensagem na tela, sem alert, e nao guardam token', async () => {
    const usuario = userEvent.setup()
    simularApi({ 'POST /auth/login': { status: 401, corpo: { detail: 'Credenciais invalidas' } } })
    const tela = renderizarNaRota(<Login />, { caminho: '/login', padrao: '/login' })

    await preencherEEnviar(usuario)

    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ou senha incorretos.')
    expect(rotaAtual(tela)).toBe('/login')
    expect(localStorage.getItem('token')).toBeNull()
  })

  it('erro do servidor mostra aviso generico e permite tentar de novo', async () => {
    const usuario = userEvent.setup()
    simularApi({ 'POST /auth/login': { status: 503, corpo: {} } })
    renderizarNaRota(<Login />, { caminho: '/login', padrao: '/login' })

    await preencherEEnviar(usuario)

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível entrar. Tente novamente.')
    expect(screen.getByRole('button', { name: 'Entrar' })).toBeEnabled()
  })

  it('desabilita o botao enquanto envia', async () => {
    const usuario = userEvent.setup()
    simularApi({ 'POST /auth/login': () => new Promise(() => {}) })
    renderizarNaRota(<Login />, { caminho: '/login', padrao: '/login' })

    await preencherEEnviar(usuario)

    expect(await screen.findByRole('button', { name: 'Entrando...' })).toBeDisabled()
  })

  it('campos tem rotulo associado e autocompletar adequado', () => {
    renderizarNaRota(<Login />)
    expect(screen.getByLabelText('E-mail')).toHaveAttribute('autocomplete', 'email')
    expect(screen.getByLabelText('Senha')).toHaveAttribute('autocomplete', 'current-password')
  })
})
