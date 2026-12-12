import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import Cidades from '../../src/pages/Cidades'
import { renderizarNaRota, simularApi } from './ajudantes.jsx'

const CIDADES = [
  { id: 'c1', nome: 'Curitiba', uf: 'PR', hoteis: 3, status: 'Ativa' },
  { id: 'c2', nome: 'Fortaleza', uf: 'CE', hoteis: 5, status: 'Destaque' },
]

// Aceita o nome da cidade ou o elemento ja encontrado.
function linhaDa(nomeOuElemento) {
  const elemento = typeof nomeOuElemento === 'string' ? screen.getByText(nomeOuElemento) : nomeOuElemento
  return elemento.closest('tr')
}

describe('Admin - Cidades', () => {
  it('lista as cidades cadastradas', async () => {
    simularApi({ 'GET /cidades': CIDADES })
    renderizarNaRota(<Cidades />)

    expect(await screen.findByText('Curitiba')).toBeInTheDocument()
    expect(screen.getByText('Fortaleza')).toBeInTheDocument()
  })

  it('mostra aviso quando nao consegue carregar', async () => {
    simularApi({ 'GET /cidades': { status: 500, corpo: {} } })
    renderizarNaRota(<Cidades />)

    expect(await screen.findByRole('alert')).toHaveTextContent('Não foi possível carregar as cidades.')
  })

  it('formulario vazio mostra aviso na tela (sem alert) e nao chama a API', async () => {
    const api = simularApi({ 'GET /cidades': [] })
    const alertaDoNavegador = vi.spyOn(window, 'alert').mockImplementation(() => {})
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.click(await screen.findByRole('button', { name: 'Cadastrar cidade' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Informe o nome e a UF da cidade.')
    expect(alertaDoNavegador).not.toHaveBeenCalled()
    expect(api.chamadasPara('POST', '/cidades')).toHaveLength(0)
  })

  it('cadastra uma cidade (UF em maiusculas), recarrega a lista e confirma o sucesso', async () => {
    let lista = []
    const api = simularApi({
      'GET /cidades': () => lista,
      'POST /cidades': ({ corpo }) => {
        lista = [{ id: 'c9', hoteis: 0, ...corpo }]
        return { status: 201, corpo: lista[0] }
      },
    })
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.type(await screen.findByLabelText('Nome da cidade'), '  Recife ')
    await usuario.type(screen.getByLabelText('UF'), 'pe')
    await usuario.click(screen.getByRole('button', { name: 'Cadastrar cidade' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Cidade cadastrada com sucesso.')
    expect(api.chamadasPara('POST', '/cidades')[0].corpo).toEqual({ nome: 'Recife', uf: 'PE', status: 'Ativa' })
    expect(await screen.findByText('Recife')).toBeInTheDocument()
    expect(screen.getByLabelText('Nome da cidade')).toHaveValue('')
  })

  it('mostra a mensagem do backend quando o cadastro e recusado', async () => {
    simularApi({
      'GET /cidades': [],
      'POST /cidades': { status: 409, corpo: { detail: 'Cidade ja cadastrada' } },
    })
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.type(await screen.findByLabelText('Nome da cidade'), 'Recife')
    await usuario.type(screen.getByLabelText('UF'), 'PE')
    await usuario.click(screen.getByRole('button', { name: 'Cadastrar cidade' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Cidade ja cadastrada')
    expect(screen.getByLabelText('Nome da cidade')).toHaveValue('Recife')
  })

  it('edita uma cidade: preenche o formulario, envia PUT e permite cancelar a edicao', async () => {
    const api = simularApi({
      'GET /cidades': CIDADES,
      'PUT /cidades/c1': { id: 'c1' },
    })
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.click(within(linhaDa(await screen.findByText('Curitiba'))).getByRole('button', { name: 'Editar' }))
    expect(screen.getByRole('heading', { name: 'Editar cidade' })).toBeInTheDocument()
    expect(screen.getByLabelText('Nome da cidade')).toHaveValue('Curitiba')

    await usuario.clear(screen.getByLabelText('Nome da cidade'))
    await usuario.type(screen.getByLabelText('Nome da cidade'), 'Curitiba Centro')
    await usuario.click(screen.getByRole('button', { name: 'Salvar alterações' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Cidade atualizada com sucesso.')
    expect(api.chamadasPara('PUT', '/cidades/c1')[0].corpo).toMatchObject({ nome: 'Curitiba Centro', uf: 'PR' })

    await usuario.click(within(linhaDa('Fortaleza')).getByRole('button', { name: 'Editar' }))
    await usuario.click(screen.getByRole('button', { name: 'Cancelar' }))
    expect(screen.getByRole('heading', { name: 'Nova cidade' })).toBeInTheDocument()
  })

  it('exclusao pede confirmacao: cancelar nao chama a API', async () => {
    const api = simularApi({ 'GET /cidades': CIDADES })
    const confirmar = vi.spyOn(window, 'confirm').mockReturnValue(false)
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.click(within(linhaDa(await screen.findByText('Curitiba'))).getByRole('button', { name: 'Excluir' }))

    expect(confirmar).toHaveBeenCalledWith(expect.stringContaining('Curitiba'))
    expect(api.chamadasPara('DELETE', '/cidades/c1')).toHaveLength(0)
  })

  it('exclusao confirmada remove a cidade e avisa o usuario', async () => {
    let lista = [...CIDADES]
    const api = simularApi({
      'GET /cidades': () => lista,
      'DELETE /cidades/c1': () => {
        lista = lista.filter((c) => c.id !== 'c1')
        return { status: 204, corpo: null }
      },
    })
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.click(within(linhaDa(await screen.findByText('Curitiba'))).getByRole('button', { name: 'Excluir' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Cidade Curitiba excluída.')
    expect(api.chamadasPara('DELETE', '/cidades/c1')).toHaveLength(1)
    expect(screen.queryByText('Curitiba', { selector: 'div.fw-semibold' })).not.toBeInTheDocument()
  })

  it('falha ao excluir mostra o motivo informado pelo backend', async () => {
    simularApi({
      'GET /cidades': CIDADES,
      'DELETE /cidades/c1': { status: 409, corpo: { detail: 'Cidade possui hoteis vinculados' } },
    })
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.click(within(linhaDa(await screen.findByText('Curitiba'))).getByRole('button', { name: 'Excluir' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Cidade possui hoteis vinculados')
  })

  it('o aviso pode ser fechado pelo usuario', async () => {
    simularApi({ 'GET /cidades': [] })
    const usuario = userEvent.setup()
    renderizarNaRota(<Cidades />)

    await usuario.click(await screen.findByRole('button', { name: 'Cadastrar cidade' }))
    await usuario.click(screen.getByRole('button', { name: 'Fechar aviso' }))

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
