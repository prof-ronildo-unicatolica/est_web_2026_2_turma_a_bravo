import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import Hoteis from '../../src/pages/Hoteis'
import { renderizarNaRota, simularApi } from './ajudantes.jsx'

const CIDADES = [{ id: 'c1', nome: 'Curitiba', uf: 'PR' }]
const HOTEIS = [
  {
    id: 'h1', nome: 'Hotel Centro', cidade_id: 'c1', cidade_nome: 'Curitiba', endereco: 'Rua A, 1',
    estrelas: 4, status: 'Ativo', diaria: 'R$ 300', media_avaliacoes: 4.5, total_avaliacoes: 10,
  },
]

describe('Admin - Hoteis', () => {
  it('lista os hoteis com cidade e nota media', async () => {
    simularApi({ 'GET /hoteis': HOTEIS, 'GET /cidades': CIDADES })
    renderizarNaRota(<Hoteis />)

    const linha = (await screen.findByText('Hotel Centro')).closest('tr')
    expect(within(linha).getByText('Curitiba')).toBeInTheDocument()
    expect(within(linha).getByText('4,5')).toBeInTheDocument()
  })

  it('exige nome, cidade e endereco antes de enviar', async () => {
    const api = simularApi({ 'GET /hoteis': [], 'GET /cidades': CIDADES })
    const usuario = userEvent.setup()
    renderizarNaRota(<Hoteis />)

    await usuario.click(await screen.findByRole('button', { name: 'Cadastrar hotel' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Informe o nome do hotel, a cidade e o endereço.')
    expect(api.chamadasPara('POST', '/hoteis')).toHaveLength(0)
  })

  it('cadastra um hotel e confirma o sucesso', async () => {
    const api = simularApi({
      'GET /hoteis': [],
      'GET /cidades': CIDADES,
      'POST /hoteis': { status: 201, corpo: { id: 'h9' } },
    })
    const usuario = userEvent.setup()
    renderizarNaRota(<Hoteis />)

    await usuario.type(await screen.findByLabelText('Nome do hotel'), 'Hotel Sol')
    await usuario.selectOptions(screen.getByLabelText('Cidade'), 'c1')
    await usuario.type(screen.getByLabelText('Endereço'), 'Rua das Flores, 123')
    await usuario.click(screen.getByRole('button', { name: 'Cadastrar hotel' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Hotel cadastrado com sucesso.')
    expect(api.chamadasPara('POST', '/hoteis')[0].corpo).toMatchObject({
      nome: 'Hotel Sol', cidade_id: 'c1', endereco: 'Rua das Flores, 123', estrelas: 3, status: 'Ativo',
    })
  })

  it('edita um hotel existente com PUT', async () => {
    const api = simularApi({
      'GET /hoteis': HOTEIS,
      'GET /cidades': CIDADES,
      'PUT /hoteis/h1': { id: 'h1' },
    })
    const usuario = userEvent.setup()
    renderizarNaRota(<Hoteis />)

    const linha = (await screen.findByText('Hotel Centro')).closest('tr')
    await usuario.click(within(linha).getByRole('button', { name: 'Editar' }))
    expect(screen.getByLabelText('Nome do hotel')).toHaveValue('Hotel Centro')

    await usuario.clear(screen.getByLabelText('Nome do hotel'))
    await usuario.type(screen.getByLabelText('Nome do hotel'), 'Hotel Centro Plaza')
    await usuario.click(screen.getByRole('button', { name: 'Salvar alterações' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Hotel atualizado com sucesso.')
    expect(api.chamadasPara('PUT', '/hoteis/h1')[0].corpo.nome).toBe('Hotel Centro Plaza')
  })

  it('exclui somente depois da confirmacao e mostra o erro do backend se falhar', async () => {
    const api = simularApi({
      'GET /hoteis': HOTEIS,
      'GET /cidades': CIDADES,
      'DELETE /hoteis/h1': { status: 409, corpo: { detail: 'Hotel possui reservas ativas' } },
    })
    const confirmar = vi.spyOn(window, 'confirm')
    const usuario = userEvent.setup()
    renderizarNaRota(<Hoteis />)

    const linha = (await screen.findByText('Hotel Centro')).closest('tr')
    confirmar.mockReturnValueOnce(false)
    await usuario.click(within(linha).getByRole('button', { name: 'Excluir' }))
    expect(api.chamadasPara('DELETE', '/hoteis/h1')).toHaveLength(0)

    confirmar.mockReturnValueOnce(true)
    await usuario.click(within(linha).getByRole('button', { name: 'Excluir' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Hotel possui reservas ativas')
  })
})
