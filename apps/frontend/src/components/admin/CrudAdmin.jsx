import { useState } from 'react'
import ConfirmarExclusaoModal from './ConfirmarExclusaoModal'
import { useRecursoAdmin } from './useRecursoAdmin'
import { mensagemDeErro } from '../../utils/admin'

function Tabela({ colunas, itens, onEditar, onExcluir }) {
  return (
    <div className="table-responsive">
      <table className="table table-hover align-middle mb-0">
        <thead>
          <tr>
            {colunas.map((coluna) => (
              <th key={coluna.titulo}>{coluna.titulo}</th>
            ))}
            <th className="text-end">Ações</th>
          </tr>
        </thead>
        <tbody>
          {itens.map((item) => (
            <tr key={item.id}>
              {colunas.map((coluna) => (
                <td key={coluna.titulo}>{coluna.render(item)}</td>
              ))}
              <td className="text-end text-nowrap">
                <button
                  type="button"
                  className="btn btn-outline-primary btn-sm me-2"
                  onClick={() => onEditar(item)}
                >
                  Editar
                </button>
                <button
                  type="button"
                  className="btn btn-outline-danger btn-sm"
                  onClick={() => onExcluir(item)}
                >
                  Excluir
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Formulario({ edicao, config, erros, salvando, onChange, onSalvar, onCancelar }) {
  const { Campos, singular, contexto } = config
  return (
    <form className="card card-body mb-4" onSubmit={onSalvar} noValidate>
      <h5 className="mb-3">
        {edicao.id ? `Editar ${singular}` : `Nova ${singular}`}
      </h5>
      {erros.geral && (
        <div className="alert alert-danger" role="alert">
          {erros.geral}
        </div>
      )}
      <Campos valores={edicao.valores} erros={erros} onChange={onChange} contexto={contexto} />
      <div className="d-flex gap-2">
        <button type="submit" className="btn btn-primary" disabled={salvando}>
          {salvando ? 'Salvando...' : 'Salvar'}
        </button>
        <button
          type="button"
          className="btn btn-outline-secondary"
          onClick={onCancelar}
          disabled={salvando}
        >
          Cancelar
        </button>
      </div>
    </form>
  )
}

function Listagem({ estado, erro, itens, config, onRecarregar, ...acoes }) {
  if (estado === 'carregando') {
    return <div className="alert alert-info mb-0">Carregando...</div>
  }
  if (estado === 'erro') {
    return (
      <div className="alert alert-danger mb-0">
        {erro}{' '}
        <button type="button" className="btn btn-link p-0" onClick={onRecarregar}>
          Tentar novamente
        </button>
      </div>
    )
  }
  if (itens.length === 0) {
    return <div className="alert alert-secondary mb-0">{config.vazio}</div>
  }
  return <Tabela colunas={config.colunas} itens={itens} {...acoes} />
}

// config: { titulo, singular, vazio, caminho, colunas, Campos, contexto, formularioVazio,
//           paraFormulario, validar, montarPayload, nomeDoItem, textos }
export default function CrudAdmin({ config }) {
  const { itens, estado, erro, recarregar, criar, atualizar, excluir } = useRecursoAdmin(
    config.caminho,
  )
  const [edicao, setEdicao] = useState(null)
  const [erros, setErros] = useState({})
  const [salvando, setSalvando] = useState(false)
  const [aviso, setAviso] = useState('')
  const [alvo, setAlvo] = useState(null)
  const [excluindo, setExcluindo] = useState(false)
  const [erroExclusao, setErroExclusao] = useState('')

  function abrirNovo() {
    setAviso('')
    setErros({})
    setEdicao({ id: null, valores: config.formularioVazio })
  }

  function abrirEdicao(item) {
    setAviso('')
    setErros({})
    setEdicao({ id: item.id, valores: config.paraFormulario(item) })
  }

  function alterar(campo, valor) {
    setEdicao((atual) => ({ ...atual, valores: { ...atual.valores, [campo]: valor } }))
  }

  async function salvar(evento) {
    evento.preventDefault()
    const encontrados = config.validar(edicao.valores)
    setErros(encontrados)
    if (Object.keys(encontrados).length > 0) return

    setSalvando(true)
    try {
      const corpo = config.montarPayload(edicao.valores)
      if (edicao.id) {
        await atualizar(edicao.id, corpo)
        setAviso(config.textos.atualizado)
      } else {
        await criar(corpo)
        setAviso(config.textos.criado)
      }
      setEdicao(null)
      await recarregar()
    } catch (e) {
      setErros({ geral: mensagemDeErro(e) })
    } finally {
      setSalvando(false)
    }
  }

  function pedirExclusao(item) {
    setAviso('')
    setErroExclusao('')
    setAlvo(item)
  }

  async function confirmarExclusao() {
    setExcluindo(true)
    try {
      await excluir(alvo.id)
      setAlvo(null)
      setAviso(config.textos.excluido)
      await recarregar()
    } catch (e) {
      setErroExclusao(mensagemDeErro(e))
    } finally {
      setExcluindo(false)
    }
  }

  return (
    <section>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h4 className="mb-0">{config.titulo}</h4>
        {!edicao && (
          <button type="button" className="btn btn-primary" onClick={abrirNovo}>
            Adicionar
          </button>
        )}
      </div>

      {aviso && (
        <div className="alert alert-success" role="status">
          {aviso}
        </div>
      )}

      {edicao && (
        <Formulario
          edicao={edicao}
          config={config}
          erros={erros}
          salvando={salvando}
          onChange={alterar}
          onSalvar={salvar}
          onCancelar={() => setEdicao(null)}
        />
      )}

      <Listagem
        estado={estado}
        erro={erro}
        itens={itens}
        config={config}
        onRecarregar={recarregar}
        onEditar={abrirEdicao}
        onExcluir={pedirExclusao}
      />

      {alvo && (
        <ConfirmarExclusaoModal
          titulo={`Excluir ${config.singular}`}
          nome={config.nomeDoItem(alvo)}
          erro={erroExclusao}
          excluindo={excluindo}
          onConfirmar={confirmarExclusao}
          onFechar={() => setAlvo(null)}
        />
      )}
    </section>
  )
}