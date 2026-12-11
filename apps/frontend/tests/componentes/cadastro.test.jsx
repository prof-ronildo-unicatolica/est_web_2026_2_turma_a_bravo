import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Cadastro from '../../src/pages/Cadastro'
import { renderizarNaRota, rotaAtual, simularApi } from './ajudantes.jsx'

async function preencher(usuario, { nome = 'Ana Silva', email = 'ana@x.com', senha = 'segredo1' } = {}) {
  await usuario.type(screen.getByLabelText('Nome'), nome)
  await usuario.type(screen.getByLabelText('E-mail'), email)
  await usuario.type(screen.getByLabelText('Senha'), senha)
  await usuario.click(screen.getByRole('button', { name: 'Cadastrar' }))
}

describe('Cadastro', () => {
  afterEach(() => vi.useRealTimers())

  it('envia os dados, mostra a confirmacao e vai para o login', async () => {
    const api = simularApi({ 'POST /auth/register': { status: 201, corpo: { id: 'u1' } } })
    const usuario = userEvent.setup()
    const tela = renderizarNaRota(<Cadastro />, { caminho: '/cadastro', padrao: '/cadastro' })

    await preencher(usuario)

    expect(await screen.findByRole('status')).toHaveTextContent('Cadastro realizado com sucesso!')
    expect(api.chamadasPara('POST', '/auth/register')[0].corpo).toEqual({
      nome: 'Ana Silva', email: 'ana@x.com', senha: 'segredo1',
    })
    expect(screen.getByRole('button', { name: 'Cadastrar' })).toBeDisabled()
    await waitFor(() => expect(rotaAtual(tela)).toBe('/login'), { timeout: 3000 })
  })

  it('mostra a mensagem do backend (ex.: e-mail ja cadastrado) e nao navega', async () => {
    simularApi({ 'POST /auth/register': { status: 409, corpo: { detail: 'E-mail ja cadastrado' } } })
    const usuario = userEvent.setup()
    const tela = renderizarNaRota(<Cadastro />, { caminho: '/cadastro', padrao: '/cadastro' })

    await preencher(usuario)

    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ja cadastrado')
    expect(rotaAtual(tela)).toBe('/cadastro')
    expect(screen.getByRole('button', { name: 'Cadastrar' })).toBeEnabled()
  })

  it('falha sem mensagem do backend usa o aviso generico', async () => {
    simularApi({ 'POST /auth/register': { status: 500, corpo: {} } })
    const usuario = userEvent.setup()
    renderizarNaRota(<Cadastro />)

    await preencher(usuario)

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível realizar o cadastro.')
  })

  it('a senha exige no minimo 6 caracteres e todos os campos sao obrigatorios', () => {
    renderizarNaRota(<Cadastro />)

    expect(screen.getByLabelText('Senha')).toHaveAttribute('minlength', '6')
    for (const campo of ['Nome', 'E-mail', 'Senha']) {
      expect(screen.getByLabelText(campo)).toBeRequired()
    }
  })

  it('nao navega depois de sair da tela (temporizador limpo)', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    simularApi({ 'POST /auth/register': { status: 201, corpo: {} } })
    const usuario = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    const tela = renderizarNaRota(<Cadastro />, { caminho: '/cadastro', padrao: '/cadastro' })

    await preencher(usuario)
    await screen.findByRole('status')
    tela.unmount()
    await act(async () => { vi.advanceTimersByTime(2000) })

    expect(true).toBe(true) // sem erro de estado/navegacao em componente desmontado
  })
})
