import assert from 'node:assert/strict'
import { test } from 'node:test'
import { mensagemDeErro } from '../src/utils/mensagens.js'

const PADRAO = 'Nao foi possivel concluir.'

test('usa a mensagem do backend quando existe', () => {
  const erro = Object.assign(new Error('Cidade ja cadastrada'), { status: 409 })
  assert.equal(mensagemDeErro(erro, PADRAO), 'Cidade ja cadastrada')
})

test('erro generico da API, sem mensagem ou falha de rede usam o texto padrao', () => {
  assert.equal(mensagemDeErro(Object.assign(new Error('Erro na API: 500'), { status: 500 }), PADRAO), PADRAO)
  assert.equal(mensagemDeErro(Object.assign(new Error(''), { status: 500 }), PADRAO), PADRAO)
  assert.equal(mensagemDeErro(new TypeError('Failed to fetch'), PADRAO), PADRAO)
  assert.equal(mensagemDeErro(null, PADRAO), PADRAO)
})

test('401 vira aviso de sessao expirada', () => {
  const erro = Object.assign(new Error('401'), { status: 401 })
  assert.match(mensagemDeErro(erro, PADRAO), /sessão expirou/)
})
