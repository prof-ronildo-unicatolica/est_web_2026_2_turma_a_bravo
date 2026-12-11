import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  formatarPercentual,
  lerDecimal,
  mensagemDeErro,
  montarComodidade,
  montarServico,
  montarTarifa,
  nomeDoHotel,
  rotuloCobranca,
  validarComodidade,
  validarServico,
  validarTarifa,
} from '../src/utils/admin.js'

const servicoValido = {
  hotel_id: 'h1',
  nome: 'Café da manhã',
  descricao: '',
  preco: '50,00',
  tipo_cobranca: 'por_pessoa_dia',
}

const tarifaValida = {
  hotel_id: 'h1',
  nome: 'Alta temporada',
  data_inicio: '2027-01-01',
  data_fim: '2027-01-31',
  percentual_ajuste: '20,00',
}

test('lerDecimal aceita virgula ou ponto e ate 2 casas', () => {
  assert.equal(lerDecimal('50,5'), 50.5)
  assert.equal(lerDecimal('-10.25'), -10.25)
  assert.equal(lerDecimal('1,234'), null)
  assert.equal(lerDecimal('abc'), null)
  assert.equal(lerDecimal(''), null)
})

test('comodidade exige nome e limita tamanhos', () => {
  assert.deepEqual(validarComodidade({ nome: 'Piscina', descricao: '' }), {})
  assert.ok(validarComodidade({ nome: '   ', descricao: '' }).nome)
  assert.ok(validarComodidade({ nome: 'x'.repeat(81), descricao: '' }).nome)
  assert.ok(validarComodidade({ nome: 'Piscina', descricao: 'x'.repeat(256) }).descricao)
})

test('servico valido nao tem erros', () => {
  assert.deepEqual(validarServico(servicoValido), {})
})

test('servico valida hotel, preco e tipo de cobranca', () => {
  const erros = validarServico({ ...servicoValido, hotel_id: '', preco: '-1', tipo_cobranca: 'x' })
  assert.ok(erros.hotel_id)
  assert.ok(erros.preco)
  assert.ok(erros.tipo_cobranca)
  assert.ok(validarServico({ ...servicoValido, preco: '100000000' }).preco)
  assert.equal(validarServico({ ...servicoValido, preco: '0' }).preco, undefined)
})

test('tarifa valida nao tem erros', () => {
  assert.deepEqual(validarTarifa(tarifaValida), {})
})

test('tarifa rejeita data final anterior a inicial e datas vazias', () => {
  assert.ok(validarTarifa({ ...tarifaValida, data_fim: '2026-12-31' }).data_fim)
  assert.equal(validarTarifa({ ...tarifaValida, data_fim: '2027-01-01' }).data_fim, undefined)
  const vazias = validarTarifa({ ...tarifaValida, data_inicio: '', data_fim: '' })
  assert.ok(vazias.data_inicio)
  assert.ok(vazias.data_fim)
})

test('tarifa limita o percentual entre -100 e 999,99', () => {
  assert.equal(validarTarifa({ ...tarifaValida, percentual_ajuste: '-100' }).percentual_ajuste, undefined)
  assert.ok(validarTarifa({ ...tarifaValida, percentual_ajuste: '-100,01' }).percentual_ajuste)
  assert.ok(validarTarifa({ ...tarifaValida, percentual_ajuste: '1000' }).percentual_ajuste)
  assert.ok(validarTarifa({ ...tarifaValida, percentual_ajuste: '' }).percentual_ajuste)
})

test('payloads enviam decimais como string com ponto e descricao vazia como null', () => {
  assert.deepEqual(montarServico({ ...servicoValido, nome: '  Café  ' }), {
    hotel_id: 'h1',
    nome: 'Café',
    descricao: null,
    preco: '50.00',
    tipo_cobranca: 'por_pessoa_dia',
  })
  assert.equal(montarTarifa(tarifaValida).percentual_ajuste, '20.00')
  assert.deepEqual(montarComodidade({ nome: ' Piscina ', descricao: '  ' }), {
    nome: 'Piscina',
    descricao: null,
  })
})

test('formatarPercentual mostra sinal e duas casas', () => {
  assert.equal(formatarPercentual('20.00'), '+20,00%')
  assert.equal(formatarPercentual('-5'), '-5,00%')
  assert.equal(formatarPercentual('0'), '0,00%')
})

test('rotulos e nomes de hotel', () => {
  assert.equal(rotuloCobranca('por_diaria'), 'Por diária')
  assert.equal(rotuloCobranca('outro'), 'outro')
  assert.equal(nomeDoHotel([{ id: 'h1', nome: 'Hotel A' }], 'h1'), 'Hotel A')
  assert.equal(nomeDoHotel([], 'x'), 'Hotel não encontrado')
})

test('mensagemDeErro trata 401, 403 e mensagem do backend', () => {
  assert.match(mensagemDeErro({ status: 401, message: '401' }), /sessão expirou/)
  assert.match(mensagemDeErro({ status: 403, message: 'x' }), /permissão/)
  assert.equal(mensagemDeErro({ status: 409, message: 'Periodo sobreposto' }), 'Periodo sobreposto')
  assert.match(mensagemDeErro({}), /Não foi possível/)
})