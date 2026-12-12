import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import CancelarReservaModal from '../../src/components/CancelarReservaModal'
import MinhasReservas from '../../src/pages/MinhasReservas'
import { renderizarNaRota, rotaAtual, simularApi } from './ajudantes.jsx'

const ID = 'abcdef12-0000-0000-0000-000000000001'

const RESERVA = {
  id: ID,
  quarto_id: 'q1',
  status: 'Confirmada',
  data_entrada: '2999-01-10',
  data_saida: '2999-01-15',
  quantidade_adultos: 2,
  quantidade_criancas: 0,
  valor_total: '1000.00',
  valor_multa: '0',
  criado_em: '2026-12-01T10:00:00Z',
}

const MULTA = {
  reserva_id: ID,
  prazo_limite: '2998-12-01T12:00:00Z',
  dentro_do_prazo: true,
  nao_reembolsavel: false,
  valor_total: '1000.00',
  valor_multa: '0.00',
  percentual_multa: 0,
  valor_reembolso: '1000.00',
}

function rotasBase(extra = {}) {
  return {
    'GET /reservas': [RESERVA],
    'GET /quartos': [{ id: 'q1', hotel_id: 'h1', tipo: 'Suíte Master' }],
    'GET /hoteis': [{ id: 'h1', nome: 'Hotel Mar Azul' }],
    ...extra,
  }
}

async function abrirModal(usuario) {
  const botao = await screen.findByRole('button', { name: 'Cancelar reserva' })
  await usuario.click(botao)
  return screen.findByRole('dialog')
}

describe('Minhas reservas', () => {
  it('lista as reservas com hotel, quarto e status', async () => {
    simularApi(rotasBase())
    renderizarNaRota(<MinhasReservas />)

    expect(await screen.findByText('Hotel Mar Azul')).toBeInTheDocument()
    expect(screen.getByText('Suíte Master')).toBeInTheDocument()
    expect(screen.getByText('Confirmada', { selector: 'span' })).toBeInTheDocument()
  })

  it('mostra orientacao quando ainda nao ha reservas', async () => {
    simularApi(rotasBase({ 'GET /reservas': [] }))
    renderizarNaRota(<MinhasReservas />)

    expect(await screen.findByText('Você ainda não tem reservas.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Fazer uma reserva' })).toHaveAttribute('href', '/checkout')
  })

  it('erro ao carregar oferece tentar novamente', async () => {
    let falhar = true
    simularApi(rotasBase({
      'GET /reservas': () => (falhar ? { status: 500, corpo: {} } : [RESERVA]),
    }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    expect(await screen.findByText(/Não foi possível carregar suas reservas/)).toBeInTheDocument()
    falhar = false
    await usuario.click(screen.getByRole('button', { name: 'Tentar novamente' }))

    expect(await screen.findByText('Hotel Mar Azul')).toBeInTheDocument()
  })

  it('sessao expirada ao carregar leva ao login', async () => {
    const api = simularApi(rotasBase({ 'GET /reservas': { status: 401, corpo: {} } }))
    const tela = renderizarNaRota(<MinhasReservas />)

    await waitFor(() => expect(rotaAtual(tela)).toBe('/login'))
    expect(api.chamadasPara('GET', '/reservas')).toHaveLength(1)
  })

  it('filtra por status', async () => {
    simularApi(rotasBase({
      'GET /reservas': [RESERVA, { ...RESERVA, id: 'zzzzzzzz-1', status: 'Cancelada', criado_em: '2026-11-01T10:00:00Z' }],
    }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    await screen.findByText('Todas (2)')
    await usuario.click(screen.getByRole('button', { name: 'Cancelada (1)' }))

    expect(screen.getAllByRole('row')).toHaveLength(2) // cabecalho + 1 reserva
  })

  it('so oferece cancelar reservas que ainda podem ser canceladas', async () => {
    simularApi(rotasBase({
      'GET /reservas': [
        RESERVA,
        { ...RESERVA, id: 'bbbbbbbb-1', status: 'Cancelada' },
        { ...RESERVA, id: 'cccccccc-1', data_entrada: '2020-01-01', data_saida: '2020-01-05' },
      ],
    }))
    renderizarNaRota(<MinhasReservas />)

    await screen.findByText('Todas (3)')
    expect(screen.getAllByRole('button', { name: 'Cancelar reserva' })).toHaveLength(1)
  })
})

describe('Cancelamento de reserva', () => {
  it('consulta a multa, mostra o aviso e cancela ao confirmar', async () => {
    const api = simularApi(rotasBase({
      [`GET /reservas/${ID}/multa`]: MULTA,
      [`POST /reservas/${ID}/cancelar`]: { status: 'Cancelada', valor_multa: '0.00' },
    }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    const modal = await abrirModal(usuario)
    expect(await within(modal).findByText('Cancelamento sem multa')).toBeInTheDocument()
    expect(within(modal).getByText('Valor a reembolsar')).toBeInTheDocument()
    expect(api.chamadasPara('POST', `/reservas/${ID}/cancelar`)).toHaveLength(0)

    await usuario.click(within(modal).getByRole('button', { name: 'Confirmar cancelamento' }))

    expect(await screen.findByRole('status')).toHaveTextContent('cancelada sem multa')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(api.chamadasPara('POST', `/reservas/${ID}/cancelar`)).toHaveLength(1)
    expect(screen.queryByRole('button', { name: 'Cancelar reserva' })).not.toBeInTheDocument()
  })

  it('cancelamento fora do prazo avisa sobre a multa antes de confirmar', async () => {
    simularApi(rotasBase({
      [`GET /reservas/${ID}/multa`]: { ...MULTA, dentro_do_prazo: false, valor_multa: '200.00', valor_reembolso: '800.00', percentual_multa: 20 },
    }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    const modal = await abrirModal(usuario)

    expect(await within(modal).findByText('Cancelamento fora do prazo gratuito')).toBeInTheDocument()
    expect(within(modal).getByText(/multa de uma diária/)).toBeInTheDocument()
  })

  it('"Manter reserva" fecha o modal sem cancelar', async () => {
    const api = simularApi(rotasBase({ [`GET /reservas/${ID}/multa`]: MULTA }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    const modal = await abrirModal(usuario)
    await within(modal).findByText('Cancelamento sem multa')
    await usuario.click(within(modal).getByRole('button', { name: 'Manter reserva' }))

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(api.chamadasPara('POST', `/reservas/${ID}/cancelar`)).toHaveLength(0)
  })

  it('Esc fecha o modal', async () => {
    simularApi(rotasBase({ [`GET /reservas/${ID}/multa`]: MULTA }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    const modal = await abrirModal(usuario)
    await within(modal).findByText('Cancelamento sem multa')
    await usuario.keyboard('{Escape}')

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('erro ao calcular a multa aparece no modal e impede a confirmacao', async () => {
    simularApi(rotasBase({
      [`GET /reservas/${ID}/multa`]: { status: 409, corpo: { detail: 'Reserva ja iniciada' } },
    }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    const modal = await abrirModal(usuario)

    expect(await within(modal).findByRole('alert')).toHaveTextContent('Reserva ja iniciada')
    expect(within(modal).getByRole('button', { name: 'Confirmar cancelamento' })).toBeDisabled()
  })

  it('erro ao cancelar mostra a mensagem do backend e mantem o modal aberto', async () => {
    simularApi(rotasBase({
      [`GET /reservas/${ID}/multa`]: MULTA,
      [`POST /reservas/${ID}/cancelar`]: { status: 500, corpo: { detail: 'Falha ao processar o estorno' } },
    }))
    const usuario = userEvent.setup()
    renderizarNaRota(<MinhasReservas />)

    const modal = await abrirModal(usuario)
    await within(modal).findByText('Cancelamento sem multa')
    await usuario.click(within(modal).getByRole('button', { name: 'Confirmar cancelamento' }))

    expect(await within(modal).findByText('Falha ao processar o estorno')).toBeInTheDocument()
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(within(modal).getByRole('button', { name: 'Confirmar cancelamento' })).toBeEnabled()
  })

  it('sessao expirada ao cancelar leva ao login', async () => {
    simularApi(rotasBase({
      [`GET /reservas/${ID}/multa`]: MULTA,
      [`POST /reservas/${ID}/cancelar`]: { status: 401, corpo: {} },
    }))
    const usuario = userEvent.setup()
    const tela = renderizarNaRota(<MinhasReservas />)

    const modal = await abrirModal(usuario)
    await within(modal).findByText('Cancelamento sem multa')
    await usuario.click(within(modal).getByRole('button', { name: 'Confirmar cancelamento' }))

    await waitFor(() => expect(rotaAtual(tela)).toBe('/login'))
  })
})

describe('CancelarReservaModal (acessibilidade)', () => {
  const props = {
    codigo: 'ABCDEF12',
    descricao: { hotel: 'Hotel Mar Azul', tipo: 'Suíte' },
    reserva: RESERVA,
    estado: 'pronto',
    multa: null,
    erro: '',
    onConfirmar: () => {},
    onFechar: () => {},
  }

  it('e um dialogo modal com titulo associado', () => {
    renderizarNaRota(<CancelarReservaModal {...props} estado="carregando" />)

    const dialogo = screen.getByRole('dialog', { name: 'Cancelar reserva #ABCDEF12' })
    expect(dialogo).toHaveAttribute('aria-modal', 'true')
  })

  it('move o foco para o modal ao abrir e devolve ao botao de origem ao fechar', () => {
    const origem = document.createElement('button')
    document.body.appendChild(origem)
    origem.focus()

    const tela = renderizarNaRota(<CancelarReservaModal {...props} estado="carregando" />)
    expect(screen.getByRole('dialog')).toHaveFocus()

    tela.unmount()
    expect(origem).toHaveFocus()
    origem.remove()
  })

  it('o aviso de calculo em andamento e anunciado (role=status) e os botoes ficam bloqueados', () => {
    renderizarNaRota(<CancelarReservaModal {...props} estado="carregando" />)

    expect(screen.getByRole('status')).toHaveTextContent('Calculando a multa aplicável...')
    expect(screen.getByRole('button', { name: 'Manter reserva' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Confirmar cancelamento' })).toBeDisabled()
  })
})
