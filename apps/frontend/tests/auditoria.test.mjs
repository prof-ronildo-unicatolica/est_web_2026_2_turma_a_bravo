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

test('normalizarLog le o contrato do backend e abre o objeto dados em detalhes', () => {
  const log = normalizarLog({
    id: '6756a1c2f4a1b2c3d4e5f607',
    operacao: 'reserva_cancelada_pelo_cliente',
    responsavel: 'cliente@hotel.com',
    data_hora: '2026-12-08T14:20:31.512000Z',
    dados: { reserva_id: 'abc', valor_multa: '180.00', aninhado: { a: 1 } },
  })
  assert.equal(log.id, '6756a1c2f4a1b2c3d4e5f607')
  assert.equal(log.operacao, 'reserva_cancelada_pelo_cliente')
  assert.equal(log.responsavel, 'cliente@hotel.com')
  assert.equal(log.data, '2026-12-08T14:20:31.512000Z')
  assert.deepEqual(log.detalhes, [
    { campo: 'reserva_id', valor: 'abc' },
    { campo: 'valor_multa', valor: '180.00' },
    { campo: 'aninhado', valor: '{"a":1}' },
  ])
})

test('normalizarLog: responsavel e data nulos viram "-" e "null"; dados ausente nao quebra', () => {
  const log = normalizarLog({ id: 'x', operacao: 'disciplina.criada', responsavel: null, data_hora: null, dados: {} })
  assert.equal(log.responsavel, '-')
  assert.equal(log.data, null)
  assert.deepEqual(log.detalhes, [])
  assert.deepEqual(normalizarLog({ id: 'y', operacao: 'o' }).detalhes, [])
})

test('normalizarLog ainda aceita registros antigos com campos soltos', () => {
  const log = normalizarLog({ _id: 'a1', tipo_evento: 'x', cliente_email: 'ana@x.com', valor_multa: '10.00', timestamp: '2026-12-01T10:00:00' }, 3)
  assert.equal(log.id, 'a1')
  assert.equal(log.operacao, 'x')
  assert.equal(log.responsavel, 'ana@x.com')
  assert.deepEqual(log.detalhes, [{ campo: 'valor_multa', valor: '10.00' }])
  assert.equal(normalizarLog({ operacao: 'o' }, 3).id, 'linha-3')
})

test('normalizarPagina usa tamanho e total_paginas do backend', () => {
  const pag = normalizarPagina({ itens: [{ id: '1' }, { id: '2' }], total: 45, pagina: 2, tamanho: 20, total_paginas: 3 })
  assert.equal(pag.itens.length, 2)
  assert.equal(pag.total, 45)
  assert.equal(pag.pagina, 2)
  assert.equal(pag.porPagina, 20)
  assert.equal(pag.totalPaginas, 3)
})

test('normalizarPagina: sem resultados (total_paginas 0) mostra 1 pagina; aceita lista simples', () => {
  const vazia = normalizarPagina({ itens: [], total: 0, pagina: 1, tamanho: 20, total_paginas: 0 })
  assert.equal(vazia.totalPaginas, 1)
  assert.equal(vazia.itens.length, 0)

  const lista = normalizarPagina([{ id: '1' }])
  assert.equal(lista.total, 1)
  assert.equal(lista.totalPaginas, 1)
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
