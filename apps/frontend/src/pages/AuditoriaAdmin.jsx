import { useCallback, useEffect, useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { listarAuditoria } from '../services/auditoria'
import {
  formatarDataHoraLog,
  paginasVisiveis,
  POR_PAGINA_PADRAO,
  validarPeriodo,
} from '../utils/auditoria'

const FILTROS_VAZIOS = { operacao: '', responsavel: '', dataInicio: '', dataFim: '' }

function mensagemDeErro(erro) {
  if (erro.status === 403) return 'Acesso negado: somente administradores podem ver a auditoria.'
  return `Não foi possível carregar a auditoria: ${erro.message}`
}

function LinhaLog({ log }) {
  return (
    <tr>
      <td className="text-nowrap">{formatarDataHoraLog(log.data)}</td>
      <td>
        <span className="badge text-bg-secondary">{log.operacao}</span>
      </td>
      <td>{log.responsavel}</td>
      <td>
        {log.detalhes.length === 0 ? (
          <span className="text-secondary">—</span>
        ) : (
          <details>
            <summary className="small">{log.detalhes.length} campo(s)</summary>
            <dl className="row small mb-0 mt-2">
              {log.detalhes.map((item) => (
                <div className="d-contents" key={item.campo}>
                  <dt className="col-sm-4">{item.campo}</dt>
                  <dd className="col-sm-8 text-break">{item.valor}</dd>
                </div>
              ))}
            </dl>
          </details>
        )}
      </td>
    </tr>
  )
}

function Paginacao({ pagina, totalPaginas, onMudar, desabilitado }) {
  const numeros = paginasVisiveis(pagina, totalPaginas)
  return (
    <nav aria-label="Paginação da auditoria">
      <ul className="pagination pagination-sm mb-0 flex-wrap">
        <li className={`page-item ${pagina <= 1 ? 'disabled' : ''}`}>
          <button type="button" className="page-link" disabled={desabilitado || pagina <= 1} onClick={() => onMudar(pagina - 1)}>
            Anterior
          </button>
        </li>
        {numeros.map((n, i) => (
          <li key={n} className={`page-item ${n === pagina ? 'active' : ''}`}>
            {i > 0 && n - numeros[i - 1] > 1 && <span className="px-1">…</span>}
            <button type="button" className="page-link d-inline-block" disabled={desabilitado} onClick={() => onMudar(n)}>
              {n}
            </button>
          </li>
        ))}
        <li className={`page-item ${pagina >= totalPaginas ? 'disabled' : ''}`}>
          <button type="button" className="page-link" disabled={desabilitado || pagina >= totalPaginas} onClick={() => onMudar(pagina + 1)}>
            Próxima
          </button>
        </li>
      </ul>
    </nav>
  )
}

export default function AuditoriaAdmin() {
  const [formulario, setFormulario] = useState(FILTROS_VAZIOS)
  const [filtros, setFiltros] = useState(FILTROS_VAZIOS)
  const [pagina, setPagina] = useState(1)
  const [dados, setDados] = useState(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)
  const [erroPeriodo, setErroPeriodo] = useState('')
  const [tentativa, setTentativa] = useState(0)

  const carregar = useCallback(async () => {
    setCarregando(true)
    setErro(null)
    try {
      setDados(await listarAuditoria(filtros, pagina, POR_PAGINA_PADRAO))
    } catch (e) {
      setErro(e)
    } finally {
      setCarregando(false)
    }
  }, [filtros, pagina])

  useEffect(() => {
    carregar()
  }, [carregar, tentativa])

  if (erro?.message === '401') return <Navigate to="/login" replace />

  function alterar(campo, valor) {
    setFormulario((atual) => ({ ...atual, [campo]: valor }))
  }

  function aplicar(evento) {
    evento.preventDefault()
    const mensagem = validarPeriodo(formulario)
    setErroPeriodo(mensagem)
    if (mensagem) return
    setPagina(1)
    setFiltros(formulario)
  }

  function limpar() {
    setErroPeriodo('')
    setFormulario(FILTROS_VAZIOS)
    setPagina(1)
    setFiltros(FILTROS_VAZIOS)
  }

  const itens = dados?.itens ?? []
  const filtrando = Object.values(filtros).some(Boolean)

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <div>
          <h2 className="h4 mb-0">Auditoria</h2>
          <p className="text-secondary small mb-0">Registro das operações realizadas no sistema.</p>
        </div>
        <Link className="btn btn-outline-secondary btn-sm" to="/admin">
          Voltar ao painel
        </Link>
      </div>

      <form className="card card-body shadow-sm mb-3" onSubmit={aplicar} noValidate>
        <div className="row g-2 align-items-end">
          <div className="col-md-3">
            <label className="form-label small mb-1" htmlFor="f-operacao">Operação</label>
            <input id="f-operacao" className="form-control form-control-sm" list="operacoes-conhecidas" placeholder="Nome exato da operação" value={formulario.operacao} onChange={(e) => alterar('operacao', e.target.value)} />
            <datalist id="operacoes-conhecidas">
              <option value="reserva_cancelada_pelo_cliente" />
              <option value="disciplina.criada" />
            </datalist>
          </div>
          <div className="col-md-3">
            <label className="form-label small mb-1" htmlFor="f-responsavel">Responsável</label>
            <input id="f-responsavel" type="email" className="form-control form-control-sm" placeholder="E-mail exato" value={formulario.responsavel} onChange={(e) => alterar('responsavel', e.target.value)} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1" htmlFor="f-inicio">De</label>
            <input id="f-inicio" type="date" className="form-control form-control-sm" value={formulario.dataInicio} onChange={(e) => alterar('dataInicio', e.target.value)} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1" htmlFor="f-fim">Até</label>
            <input id="f-fim" type="date" className="form-control form-control-sm" value={formulario.dataFim} onChange={(e) => alterar('dataFim', e.target.value)} />
          </div>
          <div className="col-md-2 d-flex gap-2">
            <button type="submit" className="btn btn-primary btn-sm" disabled={carregando}>Filtrar</button>
            <button type="button" className="btn btn-outline-secondary btn-sm" onClick={limpar} disabled={carregando}>Limpar</button>
          </div>
        </div>
        {erroPeriodo && <div className="text-danger small mt-2">{erroPeriodo}</div>}
      </form>

      {erro && (
        <div className="alert alert-danger d-flex justify-content-between align-items-center" role="alert">
          <span>{mensagemDeErro(erro)}</span>
          {erro.status !== 403 && (
            <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => setTentativa((n) => n + 1)}>
              Tentar novamente
            </button>
          )}
        </div>
      )}

      {carregando && !dados && <div className="alert alert-info">Carregando registros...</div>}

      {!erro && dados && (
        <div className="card shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead>
                <tr>
                  <th>Data e hora</th>
                  <th>Operação</th>
                  <th>Responsável</th>
                  <th>Detalhes</th>
                </tr>
              </thead>
              <tbody className={carregando ? 'opacity-50' : ''}>
                {itens.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="text-center text-secondary py-4">
                      {filtrando ? 'Nenhum registro encontrado para os filtros informados.' : 'Nenhum registro de auditoria ainda.'}
                    </td>
                  </tr>
                ) : (
                  itens.map((log) => <LinhaLog key={log.id} log={log} />)
                )}
              </tbody>
            </table>
          </div>
          {itens.length > 0 && (
            <div className="card-footer d-flex flex-wrap justify-content-between align-items-center gap-2">
              <small className="text-secondary">
                {dados.total} registro(s) · página {dados.pagina} de {dados.totalPaginas}
              </small>
              <Paginacao pagina={dados.pagina} totalPaginas={dados.totalPaginas} onMudar={setPagina} desabilitado={carregando} />
            </div>
          )}
        </div>
      )}
    </div>
  )
}
