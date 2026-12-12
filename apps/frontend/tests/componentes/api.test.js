import { describe, expect, it } from 'vitest'
import { apiFetch } from '../../src/services/api'
import { simularApi } from './ajudantes.jsx'

describe('apiFetch', () => {
  it('envia o token do usuario no cabecalho Authorization', async () => {
    localStorage.setItem('token', 'abc')
    const api = simularApi({ 'GET /ping': { ok: true } })

    expect(await apiFetch('/ping')).toEqual({ ok: true })
    expect(api.chamadas[0].opcoes.headers.Authorization).toBe('Bearer abc')
  })

  it('nao envia Authorization sem token', async () => {
    const api = simularApi({ 'GET /ping': {} })
    await apiFetch('/ping')
    expect(api.chamadas[0].opcoes.headers.Authorization).toBeUndefined()
  })

  it('401: remove o token e lanca erro com status 401', async () => {
    localStorage.setItem('token', 'abc')
    simularApi({ 'GET /privado': { status: 401, corpo: { detail: 'x' } } })

    await expect(apiFetch('/privado')).rejects.toMatchObject({ message: '401', status: 401 })
    expect(localStorage.getItem('token')).toBeNull()
  })

  it('usa o detail do backend como mensagem de erro', async () => {
    simularApi({ 'POST /x': { status: 409, corpo: { detail: 'Quarto indisponivel' } } })
    await expect(apiFetch('/x', { method: 'POST' })).rejects.toMatchObject({
      message: 'Quarto indisponivel',
      status: 409,
    })
  })

  it('junta as mensagens quando o detail e uma lista (validacao)', async () => {
    simularApi({
      'POST /x': { status: 422, corpo: { detail: [{ msg: 'campo a invalido' }, { msg: 'campo b invalido' }] } },
    })
    await expect(apiFetch('/x', { method: 'POST' })).rejects.toThrow('campo a invalido; campo b invalido')
  })

  it('usa mensagem padrao quando a resposta nao tem detail', async () => {
    simularApi({ 'GET /x': { status: 503, corpo: {} } })
    await expect(apiFetch('/x')).rejects.toThrow('Erro na API: 503')
  })
})
