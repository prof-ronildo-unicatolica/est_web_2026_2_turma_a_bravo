import { fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Checkout from '../../src/pages/Checkout'
import { renderizarNaRota, rotaAtual, simularApi } from './ajudantes.jsx'

const HOTEL = { id: 'h1', nome: 'Hotel Mar Azul', status: 'Ativo', media_avaliacoes: null, total_avaliacoes: 0 }
const QUARTO = { id: 'q1', hotel_id: 'h1', tipo: 'Suíte Master', preco_diaria: '100.00', max_adultos: 2, max_criancas: 2 }

function rotasBase(extra = {}) {
  return {
    'GET /hoteis': [HOTEL, { id: 'h2', nome: 'Hotel Fechado', status: 'Inativo' }],
    'GET /quartos': [QUARTO],
    'GET /tarifas-temporada': [],
    'GET /servicos-adicionais': [],
    ...extra,
  }
}

async function escolherQuartoEDatas(usuario, { entrada = '2999-01-10', saida = '2999-01-12' } = {}) {
  await usuario.selectOptions(await screen.findByLabelText('Hotel'), 'h1')
  await usuario.selectOptions(screen.getByLabelText('Quarto'), 'q1')
  fireEvent.change(screen.getByLabelText('Check-in'), { target: { value: entrada } })
  fireEvent.change(screen.getByLabelText('Check-out'), { target: { value: saida } })
}

describe('Checkout - criacao de reserva', () => {
  it('lista so hoteis ativos e bloqueia a confirmacao ate o pedido estar completo', async () => {
    simularApi(rotasBase())
    renderizarNaRota(<Checkout />)

    const hotel = await screen.findByLabelText('Hotel')
    expect(hotel).toHaveTextContent('Hotel Mar Azul')
    expect(hotel).not.toHaveTextContent('Hotel Fechado')
    expect(screen.getByLabelText('Quarto')).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Confirmar reserva' })).toBeDisabled()
  })

  it('calcula o total conforme quarto e datas e libera a confirmacao', async () => {
    simularApi(rotasBase())
    const usuario = userEvent.setup()
    renderizarNaRota(<Checkout />)

    await escolherQuartoEDatas(usuario)

    // 2 noites x R$ 100,00 x 1 adulto
    expect(await screen.findByText('R$ 200,00', { selector: 'span.fs-3' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Confirmar reserva' })).toBeEnabled()
  })

  it('confirma a reserva, envia os dados esperados e abre a tela da reserva', async () => {
    const api = simularApi(rotasBase({ 'POST /reservas': { status: 201, corpo: { id: 'r-123' } } }))
    const usuario = userEvent.setup()
    const tela = renderizarNaRota(<Checkout />, { caminho: '/checkout', padrao: '/checkout' })

    await escolherQuartoEDatas(usuario)
    await usuario.click(screen.getByRole('button', { name: 'Confirmar reserva' }))

    await waitFor(() => expect(rotaAtual(tela)).toBe('/reservas/r-123'))
    expect(api.chamadasPara('POST', '/reservas')[0].corpo).toMatchObject({
      quarto_id: 'q1',
      data_entrada: '2999-01-10',
      data_saida: '2999-01-12',
      quantidade_adultos: 1,
      idades_criancas: [],
      nao_reembolsavel: false,
    })
  })

  it('crianca adicionada entra na reserva e o campo de idade tem nome acessivel', async () => {
    const api = simularApi(rotasBase({ 'POST /reservas': { status: 201, corpo: { id: 'r-1' } } }))
    const usuario = userEvent.setup()
    renderizarNaRota(<Checkout />, { caminho: '/checkout', padrao: '/checkout' })

    await escolherQuartoEDatas(usuario)
    await usuario.click(screen.getByRole('button', { name: 'Adicionar criança' }))
    await usuario.type(screen.getByLabelText('Idade da criança 1'), '7')
    await usuario.click(screen.getByRole('button', { name: 'Confirmar reserva' }))

    await waitFor(() => expect(api.chamadasPara('POST', '/reservas')).toHaveLength(1))
    expect(api.chamadasPara('POST', '/reservas')[0].corpo.idades_criancas).toEqual([7])
  })

  it('mostra a mensagem do backend quando a reserva e recusada e permite tentar de novo', async () => {
    simularApi(rotasBase({
      'POST /reservas': { status: 409, corpo: { detail: 'Quarto indisponivel nas datas escolhidas' } },
    }))
    const usuario = userEvent.setup()
    const tela = renderizarNaRota(<Checkout />, { caminho: '/checkout', padrao: '/checkout' })

    await escolherQuartoEDatas(usuario)
    await usuario.click(screen.getByRole('button', { name: 'Confirmar reserva' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Quarto indisponivel nas datas escolhidas')
    expect(rotaAtual(tela)).toBe('/checkout')
    expect(screen.getByRole('button', { name: 'Confirmar reserva' })).toBeEnabled()
  })

  it('falha sem mensagem do backend mostra aviso generico', async () => {
    simularApi(rotasBase({ 'POST /reservas': { status: 503, corpo: {} } }))
    const usuario = userEvent.setup()
    renderizarNaRota(<Checkout />, { caminho: '/checkout', padrao: '/checkout' })

    await escolherQuartoEDatas(usuario)
    await usuario.click(screen.getByRole('button', { name: 'Confirmar reserva' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível confirmar a reserva. Tente novamente.')
  })

  it('sessao expirada ao confirmar leva ao login em vez de mostrar "401"', async () => {
    simularApi(rotasBase({ 'POST /reservas': { status: 401, corpo: {} } }))
    const usuario = userEvent.setup()
    const tela = renderizarNaRota(<Checkout />, { caminho: '/checkout', padrao: '/checkout' })

    await escolherQuartoEDatas(usuario)
    await usuario.click(screen.getByRole('button', { name: 'Confirmar reserva' }))

    await waitFor(() => expect(rotaAtual(tela)).toBe('/login'))
  })

  it('avisa quando nao consegue carregar hoteis, quartos e tarifas', async () => {
    simularApi({ 'GET /hoteis': { status: 500, corpo: {} } })
    renderizarNaRota(<Checkout />)

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível carregar hotéis, quartos e tarifas.')
  })
})
