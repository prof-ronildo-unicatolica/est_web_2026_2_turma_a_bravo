import { screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import Admin from '../../src/pages/Admin'
import Perfil from '../../src/pages/Perfil'
import { renderizarNaRota, rotaAtual, simularApi } from './ajudantes.jsx'

const ANA = { id: 'u1', nome: 'Ana Silva', email: 'ana@x.com', is_admin: false }

describe('Perfil', () => {
  it('mostra nome, e-mail e tipo de usuario', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': ANA })
    renderizarNaRota(<Perfil />)

    expect(await screen.findByText('Ana Silva')).toBeInTheDocument()
    expect(screen.getByText('ana@x.com')).toBeInTheDocument()
    expect(screen.getByText('Cliente')).toBeInTheDocument()
  })

  it('identifica o administrador', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': { ...ANA, is_admin: true } })
    renderizarNaRota(<Perfil />)

    expect(await screen.findByText('Administrador')).toBeInTheDocument()
  })

  it('sem token vai para o login', async () => {
    const api = simularApi()
    const tela = renderizarNaRota(<Perfil />)

    await waitFor(() => expect(rotaAtual(tela)).toBe('/login'))
    expect(api.chamadas).toHaveLength(0)
  })

  it('sessao expirada vai para o login', async () => {
    localStorage.setItem('token', 'velho')
    simularApi({ 'GET /auth/me': { status: 401, corpo: {} } })
    const tela = renderizarNaRota(<Perfil />)

    await waitFor(() => expect(rotaAtual(tela)).toBe('/login'))
  })

  it('falha do servidor mostra aviso anunciado por leitores de tela', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': { status: 500, corpo: {} } })
    renderizarNaRota(<Perfil />)

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível carregar o perfil')
  })
})

describe('Painel administrativo', () => {
  it('cumprimenta o administrador e oferece o atalho para o perfil', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': { ...ANA, is_admin: true } })
    renderizarNaRota(<Admin />)

    expect(await screen.findByText('Olá, Ana Silva.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ver perfil' })).toHaveAttribute('href', '/perfil')
    expect(screen.getByRole('heading', { name: 'Bem-vindo ao console da rede' })).toBeInTheDocument()
  })

  it('avisa quando nao consegue carregar os dados do administrador', async () => {
    localStorage.setItem('token', 't')
    simularApi({ 'GET /auth/me': { status: 500, corpo: {} } })
    renderizarNaRota(<Admin />)

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível carregar os dados do administrador.')
  })
})
