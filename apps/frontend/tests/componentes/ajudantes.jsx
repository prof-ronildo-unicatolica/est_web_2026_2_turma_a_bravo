import { render } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { vi } from 'vitest'

// Mostra a rota atual para os testes conferirem a navegacao.
function LocalAtual() {
  const { pathname } = useLocation()
  return <div data-testid="rota-atual">{pathname}</div>
}

// Renderiza `elemento` em `caminho` (rota `padrao`, com :parametros) e deixa
// as rotas /login, /minhas-reservas e /reservas/:id como destinos de teste.
export function renderizarNaRota(elemento, { caminho = '/', padrao = '/' } = {}) {
  return render(
    <MemoryRouter initialEntries={[caminho]}>
      <Routes>
        <Route path={padrao} element={elemento} />
        <Route path="*" element={<div>Outra tela</div>} />
      </Routes>
      <LocalAtual />
    </MemoryRouter>,
  )
}

export function rotaAtual(tela) {
  return tela.getByTestId('rota-atual').textContent
}

// Simula a API: `rotas` mapeia "METODO /caminho" para o corpo da resposta ou
// para uma funcao ({ corpo, url }) => corpo | { status, corpo }.
// Rota nao prevista responde 404 e aparece em `chamadas`, para o teste falhar com clareza.
export function simularApi(rotas = {}) {
  const chamadas = []

  const fetchFalso = vi.fn(async (url, opcoes = {}) => {
    const metodo = (opcoes.method || 'GET').toUpperCase()
    const caminho = String(url).replace(/^https?:\/\/[^/]+\/api\/v1/, '').split('?')[0]
    const corpo = opcoes.body ? JSON.parse(opcoes.body) : undefined
    chamadas.push({ metodo, caminho, url: String(url), corpo, opcoes })

    const rota = rotas[`${metodo} ${caminho}`]
    if (rota === undefined) {
      return resposta(404, { detail: `Rota nao simulada: ${metodo} ${caminho}` })
    }

    const resultado = typeof rota === 'function' ? rota({ corpo, url: String(url) }) : rota
    if (resultado && typeof resultado === 'object' && typeof resultado.status === 'number') {
      return resposta(resultado.status, resultado.corpo)
    }
    return resposta(200, resultado)
  })

  vi.stubGlobal('fetch', fetchFalso)

  return {
    chamadas,
    chamadasPara: (metodo, caminho) =>
      chamadas.filter((c) => c.metodo === metodo && c.caminho === caminho),
  }
}

function resposta(status, corpo) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => corpo,
  }
}
