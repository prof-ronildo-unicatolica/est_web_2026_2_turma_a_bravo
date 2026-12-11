import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  MENSAGENS,
  ehIndisponibilidade,
  mensagemDoErro,
  mensagemPadrao,
  tipoDoStatus,
} from '../src/utils/erros.js'

test('tipoDoStatus classifica os status relevantes', () => {
  assert.equal(tipoDoStatus(0), 'conexao')
  assert.equal(tipoDoStatus(401), 'sessao')
  assert.equal(tipoDoStatus(403), 'permissao')
  assert.equal(tipoDoStatus(503), 'indisponivel')
  assert.equal(tipoDoStatus(502), 'indisponivel')
  assert.equal(tipoDoStatus(504), 'indisponivel')
  assert.equal(tipoDoStatus(500), 'interno')
  assert.equal(tipoDoStatus(404), 'requisicao')
  assert.equal(tipoDoStatus(422), 'requisicao')
})

test('so conexao e indisponibilidade acionam o aviso global', () => {
  assert.equal(ehIndisponibilidade('conexao'), true)
  assert.equal(ehIndisponibilidade('indisponivel'), true)
  assert.equal(ehIndisponibilidade('interno'), false)
  assert.equal(ehIndisponibilidade('sessao'), false)
  assert.equal(ehIndisponibilidade('requisicao'), false)
})

test('mensagemPadrao existe para tipos conhecidos e e nula para os demais', () => {
  assert.equal(mensagemPadrao('indisponivel'), MENSAGENS.indisponivel)
  assert.equal(mensagemPadrao('requisicao'), null)
})

test('mensagemDoErro usa texto amigavel para sessao e a mensagem do erro nos demais casos', () => {
  assert.equal(mensagemDoErro({ tipo: 'sessao', message: '401' }), MENSAGENS.sessao)
  assert.equal(mensagemDoErro({ tipo: 'requisicao', message: 'Reserva nao encontrada' }), 'Reserva nao encontrada')
  assert.match(mensagemDoErro(undefined), /Não foi possível/)
})