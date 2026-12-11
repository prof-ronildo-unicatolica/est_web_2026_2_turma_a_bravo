import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  deveMostrarAvaliacao,
  idsReservasAvaliadas,
  montarPayloadAvaliacao,
  validarAvaliacao,
} from '../src/utils/avaliacao.js'

const hoje = new Date(2026, 11, 7)
const reserva = { id: 'r1', status: 'Confirmada', data_saida: '2026-12-01' }

test('mostra o formulario: confirmada, check-out passado, sem avaliacao', () => {
  assert.equal(deveMostrarAvaliacao(reserva, new Set(), hoje), true)
})

test('nao mostra se o check-out e hoje ou futuro', () => {
  assert.equal(deveMostrarAvaliacao({ ...reserva, data_saida: '2026-12-07' }, new Set(), hoje), false)
  assert.equal(deveMostrarAvaliacao({ ...reserva, data_saida: '2026-12-20' }, new Set(), hoje), false)
})

test('nao mostra se nao estiver confirmada', () => {
  for (const status of ['Pendente', 'Processando', 'Cancelada']) {
    assert.equal(deveMostrarAvaliacao({ ...reserva, status }, new Set(), hoje), false)
  }
})

test('nao mostra se ja foi avaliada', () => {
  const avaliadas = idsReservasAvaliadas([{ reserva_id: 'r1' }])
  assert.equal(deveMostrarAvaliacao(reserva, avaliadas, hoje), false)
})

test('reserva ausente ou lista vazia', () => {
  assert.equal(deveMostrarAvaliacao(null, new Set(), hoje), false)
  assert.equal(idsReservasAvaliadas(null).size, 0)
})

test('validarAvaliacao aceita 1 a 5 e recusa o resto', () => {
  for (const nota of ['1', 3, '5']) assert.deepEqual(validarAvaliacao({ nota }), {})
  for (const nota of ['', '0', 6, '2.5', 'abc']) {
    assert.ok(validarAvaliacao({ nota }).nota)
  }
})

test('montarPayloadAvaliacao converte nota e comentario vazio vira null', () => {
  assert.deepEqual(montarPayloadAvaliacao('r1', { nota: '4', comentario: '  ótimo  ' }), {
    reserva_id: 'r1',
    nota: 4,
    comentario: 'ótimo',
  })
  assert.equal(montarPayloadAvaliacao('r1', { nota: '4', comentario: '   ' }).comentario, null)
})
