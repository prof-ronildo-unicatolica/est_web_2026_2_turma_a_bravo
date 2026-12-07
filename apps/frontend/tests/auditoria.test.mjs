import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  formatarDataHoraLog,
  montarQueryAuditoria,
  normalizarLog,
  normalizarPagina,
  paginasVisiveis,
  validarPeriodo,
} from '../src/utils/auditoria.js'

test('normalizarLog le os formatos de evento existentes', () => {
  const cancelamento = normalizarLog({
    _id: 'a1',
    tipo_evento: 'reserva_cancelada_pelo_cliente',
    cliente_email: 'ana@x.com',
    valor_multa: '10.00',
    timestamp: '2026-12-01T10:00:00',
  })
  assert.equal(cancelamento.id, 'a1')
  assert.equal(cancelamento.operacao, 'reserva_cancelada_pelo_cliente')
  assert.equal(cancelamento.responsavel, 'ana@x.com')
  assert.deepEqual(cancelamento.detalhes, [{ campo: 'valor_multa', valor: '10.00' }])

  const tutorial = normalizarLog({ evento: 'disciplina.criada', nome: 'Web' })
  assert.equal(tutorial.operacao, 'disciplina.criada')
  assert.equal(tutorial.responsavel, '-')
})

test('normalizarLog serializa objetos aninhados e cria id quando falta', () => {
  const log = normalizarLog({ operacao: 'x', extra: { a: 1 } }, 3)
  assert.equal(log.id, 'linha-3')
  assert.deepEqual(log.detalhes, [{ campo: 'extra', valor: '{"a":1}' }])
})

test('normalizarPagina aceita resposta paginada e lista simples', () => {
  const pag = normalizarPagina({ itens: [{ id: '1' }, { id: '2' }], total: 45, pagina: 2, por_pagina: 20 })
  assert.equal(pag.itens.length, 2)
  assert.equal(pag.total, 45)
  assert.equal(pag.pagina, 2)
  assert.equal(pag.totalPaginas, 3)

  const lista = normalizarPagina([{ id: '1' }])
  assert.equal(lista.total, 1)
  assert.equal(lista.totalPaginas, 1)

  const vazia = normalizarPagina({ itens: [], total: 0 })
  assert.equal(vazia.totalPaginas, 1)
  assert.equal(normalizarPagina(null).itens.length, 0)
})

test('montarQueryAuditoria omite filtros vazios e envia a paginacao', () => {
  assert.equal(montarQueryAuditoria({}, 1, 20), 'pagina=1&por_pagina=20')
  const qs = new URLSearchParams(
    montarQueryAuditoria({ operacao: ' login ', responsavel: '', dataInicio: '2026-12-01', dataFim: '2026-12-07' }, 3, 10),
  )
  assert.equal(qs.get('operacao'), 'login')
  assert.equal(qs.has('responsavel'), false)
  assert.equal(qs.get('data_inicio'), '2026-12-01')
  assert.equal(qs.get('data_fim'), '2026-12-07')
  assert.equal(qs.get('pagina'), '3')
  assert.equal(qs.get('por_pagina'), '10')
})

test('validarPeriodo recusa inicio depois do fim', () => {
  assert.ok(validarPeriodo({ dataInicio: '2026-12-10', dataFim: '2026-12-01' }))
  assert.equal(validarPeriodo({ dataInicio: '2026-12-01', dataFim: '2026-12-01' }), '')
  assert.equal(validarPeriodo({ dataInicio: '', dataFim: '2026-12-01' }), '')
})

test('formatarDataHoraLog trata data sem fuso como UTC e valores invalidos', () => {
  const semFuso = formatarDataHoraLog('2026-12-01T12:00:00')
  const comFuso = formatarDataHoraLog('2026-12-01T12:00:00Z')
  assert.equal(semFuso, comFuso)
  assert.equal(formatarDataHoraLog(null), '-')
  assert.equal(formatarDataHoraLog('lixo'), '-')
})

test('paginasVisiveis mantem primeira, ultima e vizinhanca', () => {
  assert.deepEqual(paginasVisiveis(1, 3), [1, 2, 3])
  assert.deepEqual(paginasVisiveis(10, 20), [1, 8, 9, 10, 11, 12, 20])
})
