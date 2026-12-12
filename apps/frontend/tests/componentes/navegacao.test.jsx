import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import App from '../../src/App'
import { simularApi } from './ajudantes.jsx'

function renderizarApp(caminho = '/') {
  return render(
    <MemoryRouter initialEntries={[caminho]}>
      <App />
    </MemoryRouter>,
  )
}

describe('Navegacao do aplicativo', () => {
  it('menu superior leva as paginas publicas', async () => {
    simularApi({ 'GET /hoteis': [], 'GET /cidades': [] })
    const usuario = userEvent.setup()
    renderizarApp('/')

    const menu = screen.getByRole('navigation')
    await usuario.click(within(menu).getByRole('link', { name: 'Hotéis' }))
    expect(await screen.findByRole('heading', { name: 'Hotéis da rede' })).toBeInTheDocument()

    await usuario.click(within(menu).getByRole('link', { name: 'Cidades' }))
    expect(await screen.findByRole('heading', { name: 'Cidades atendidas' })).toBeInTheDocument()

    await usuario.click(within(menu).getByRole('link', { name: 'Login' }))
    expect(await screen.findByRole('heading', { name: 'Login' })).toBeInTheDocument()
  })

  it.each([
    ['/perfil'],
    ['/checkout'],
    ['/minhas-reservas'],
    ['/reservas/abc'],
    ['/admin'],
  ])('visitante sem login em %s e enviado para o login', async (caminho) => {
    simularApi()
    renderizarApp(caminho)

    expect(await screen.findByRole('heading', { name: 'Login' })).toBeInTheDocument()
  })

  it('usuario comum nao ve o painel administrativo', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': { id: 'u1', nome: 'Ana', is_admin: false } })
    renderizarApp('/admin')

    expect(await screen.findByText('Acesso restrito a administradores.')).toBeInTheDocument()
  })

  it('o botao do menu tem nome acessivel para leitores de tela', () => {
    simularApi()
    renderizarApp('/')
    expect(screen.getByRole('button', { name: /menu|navigation/i })).toBeInTheDocument()
  })
})
