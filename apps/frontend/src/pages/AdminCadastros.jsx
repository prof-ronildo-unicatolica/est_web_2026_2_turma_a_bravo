import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import CrudAdmin from '../components/admin/CrudAdmin'
import {
  CamposComodidade,
  CamposServico,
  CamposTarifa,
} from '../components/admin/Campos'
import { apiFetch } from '../services/api'
import {
  formatarPercentual,
  formatarPreco,
  montarComodidade,
  montarServico,
  montarTarifa,
  nomeDoHotel,
  rotuloCobranca,
  validarComodidade,
  validarServico,
  validarTarifa,
} from '../utils/admin'
import { formatarDataIso } from '../utils/reservas'

function configTarifas(hoteis) {
  return {
    titulo: 'Tarifas de temporada',
    singular: 'tarifa',
    vazio: 'Nenhuma tarifa de temporada cadastrada.',
    caminho: '/tarifas-temporada',
    contexto: { hoteis },
    Campos: CamposTarifa,
    colunas: [
      { titulo: 'Hotel', render: (t) => nomeDoHotel(hoteis, t.hotel_id) },
      { titulo: 'Nome', render: (t) => t.nome },
      {
        titulo: 'Período',
        render: (t) => `${formatarDataIso(t.data_inicio)} a ${formatarDataIso(t.data_fim)}`,
      },
      { titulo: 'Ajuste', render: (t) => formatarPercentual(t.percentual_ajuste) },
    ],
    formularioVazio: {
      hotel_id: '',
      nome: '',
      data_inicio: '',
      data_fim: '',
      percentual_ajuste: '',
    },
    paraFormulario: (t) => ({
      hotel_id: t.hotel_id,
      nome: t.nome,
      data_inicio: t.data_inicio,
      data_fim: t.data_fim,
      percentual_ajuste: String(t.percentual_ajuste),
    }),
    validar: validarTarifa,
    montarPayload: montarTarifa,
    nomeDoItem: (t) => t.nome,
    textos: {
      criado: 'Tarifa cadastrada com sucesso.',
      atualizado: 'Tarifa atualizada com sucesso.',
      excluido: 'Tarifa excluída com sucesso.',
    },
  }
}

function configServicos(hoteis) {
  return {
    titulo: 'Serviços adicionais',
    singular: 'serviço',
    vazio: 'Nenhum serviço adicional cadastrado.',
    caminho: '/servicos-adicionais',
    contexto: { hoteis },
    Campos: CamposServico,
    colunas: [
      { titulo: 'Hotel', render: (s) => nomeDoHotel(hoteis, s.hotel_id) },
      { titulo: 'Nome', render: (s) => s.nome },
      { titulo: 'Descrição', render: (s) => s.descricao || '-' },
      { titulo: 'Preço', render: (s) => formatarPreco(s.preco) },
      { titulo: 'Cobrança', render: (s) => rotuloCobranca(s.tipo_cobranca) },
    ],
    formularioVazio: {
      hotel_id: '',
      nome: '',
      descricao: '',
      preco: '',
      tipo_cobranca: 'por_servico',
    },
    paraFormulario: (s) => ({
      hotel_id: s.hotel_id,
      nome: s.nome,
      descricao: s.descricao ?? '',
      preco: String(s.preco),
      tipo_cobranca: s.tipo_cobranca,
    }),
    validar: validarServico,
    montarPayload: montarServico,
    nomeDoItem: (s) => s.nome,
    textos: {
      criado: 'Serviço cadastrado com sucesso.',
      atualizado: 'Serviço atualizado com sucesso.',
      excluido: 'Serviço excluído com sucesso.',
    },
  }
}

const CONFIG_COMODIDADES = {
  titulo: 'Comodidades',
  singular: 'comodidade',
  vazio: 'Nenhuma comodidade cadastrada.',
  caminho: '/comodidades',
  contexto: {},
  Campos: CamposComodidade,
  colunas: [
    { titulo: 'Nome', render: (c) => c.nome },
    { titulo: 'Descrição', render: (c) => c.descricao || '-' },
  ],
  formularioVazio: { nome: '', descricao: '' },
  paraFormulario: (c) => ({ nome: c.nome, descricao: c.descricao ?? '' }),
  validar: validarComodidade,
  montarPayload: montarComodidade,
  nomeDoItem: (c) => c.nome,
  textos: {
    criado: 'Comodidade cadastrada com sucesso.',
    atualizado: 'Comodidade atualizada com sucesso.',
    excluido: 'Comodidade excluída com sucesso.',
  },
}

const ABAS = [
  { id: 'tarifas', rotulo: 'Tarifas de temporada' },
  { id: 'servicos', rotulo: 'Serviços adicionais' },
  { id: 'comodidades', rotulo: 'Comodidades' },
]

function useHoteis() {
  const [hoteis, setHoteis] = useState([])
  const [falhou, setFalhou] = useState(false)

  useEffect(() => {
    apiFetch('/hoteis')
      .then(setHoteis)
      .catch(() => setFalhou(true))
  }, [])

  return { hoteis, falhou }
}

export default function AdminCadastros() {
  const [aba, setAba] = useState('tarifas')
  const { hoteis, falhou } = useHoteis()

  const configs = useMemo(
    () => ({
      tarifas: configTarifas(hoteis),
      servicos: configServicos(hoteis),
      comodidades: CONFIG_COMODIDADES,
    }),
    [hoteis],
  )

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h2 className="mb-0">Cadastros administrativos</h2>
        <Link to="/admin" className="btn btn-outline-secondary btn-sm">
          Voltar ao painel
        </Link>
      </div>

      {falhou && (
        <div className="alert alert-warning" role="alert">
          Não foi possível carregar a lista de hotéis. Os nomes dos hotéis e o campo de
          seleção podem ficar indisponíveis.
        </div>
      )}

      <ul className="nav nav-tabs mb-4" role="tablist">
        {ABAS.map((item) => (
          <li className="nav-item" key={item.id} role="presentation">
            <button
              type="button"
              role="tab"
              aria-selected={aba === item.id}
              className={`nav-link${aba === item.id ? ' active' : ''}`}
              onClick={() => setAba(item.id)}
            >
              {item.rotulo}
            </button>
          </li>
        ))}
      </ul>

      <CrudAdmin key={aba} config={configs[aba]} />
    </div>
  )
}