import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import AvaliacaoForm from '../components/AvaliacaoForm'
import { apiFetch } from '../services/api'
import { listarMinhasAvaliacoes } from '../services/avaliacoes'
import { deveMostrarAvaliacao, idsReservasAvaliadas } from '../utils/avaliacao'
import { formatarMoeda, paraCentavos } from '../utils/precificacao'
import { CarregandoSkeleton, SkeletonCartao } from '../components/Skeleton'

const INTERVALO_MS = 3000
const STATUS_EM_ANDAMENTO = ['Pendente', 'Processando']

function formatarData(dataIso) {
  return dataIso.split('-').reverse().join('/')
}

function emAndamento(reserva) {
  return STATUS_EM_ANDAMENTO.includes(reserva.status)
}

// Erros que nao adianta repetir: sessao expirada (401) e reserva inexistente (404).
function erroDefinitivo(erro) {
  return erro.message === '401' || erro.status === 404
}

function descreverHospedes(reserva) {
  const { quantidade_adultos: adultos, quantidade_criancas: criancas } = reserva
  const criancasTexto = criancas > 0 ? `, ${criancas} criança(s)` : ''
  return `${adultos} adulto(s)${criancasTexto} (${adultos + criancas} no total)`
}

async function buscarHotelEQuarto(quartoId) {
  const [quartos, hoteis] = await Promise.all([apiFetch('/quartos'), apiFetch('/hoteis')])
  const quarto = quartos.find((item) => item.id === quartoId)
  const hotel = quarto ? hoteis.find((item) => item.id === quarto.hotel_id) : null
  return { quarto, hotel }
}

// Consulta a reserva a cada 3 segundos enquanto ela estiver em andamento.
function useReserva(id) {
  const [reserva, setReserva] = useState(null)
  const [erro, setErro] = useState('')

  useEffect(() => {
    let ativo = true
    let temporizador = null

    function agendar() {
      temporizador = setTimeout(consultar, INTERVALO_MS)
    }

    async function consultar() {
      try {
        const dados = await apiFetch(`/reservas/${id}`)
        if (!ativo) return
        setReserva(dados)
        setErro('')
        if (emAndamento(dados)) agendar()
      } catch (e) {
        if (!ativo) return
        setErro(e.message)
        if (!erroDefinitivo(e)) agendar()
      }
    }

    consultar()

    return () => {
      ativo = false
      clearTimeout(temporizador)
    }
  }, [id])

  return { reserva, erro }
}

// Quando a reserva e confirmada, busca hotel e tipo do quarto para o voucher.
function useDetalhesDoQuarto(reserva) {
  const [detalhes, setDetalhes] = useState(null)
  const confirmada = reserva?.status === 'Confirmada'
  const quartoId = reserva?.quarto_id

  useEffect(() => {
    if (!confirmada) return undefined
    let ativo = true

    buscarHotelEQuarto(quartoId)
      .then((dados) => {
        if (ativo) setDetalhes(dados)
      })
      .catch(() => {
        // O voucher funciona sem esses detalhes.
      })

    return () => {
      ativo = false
    }
  }, [confirmada, quartoId])

  return detalhes
}

// Para reservas confirmadas, consulta se o usuario ja avaliou (GET /avaliacoes/minhas).
// Se a consulta falhar, o formulario nao e exibido (nao da para saber se ja avaliou).
function useReservasAvaliadas(reserva) {
  const [avaliadas, setAvaliadas] = useState(null)
  const confirmada = reserva?.status === 'Confirmada'

  useEffect(() => {
    if (!confirmada) return undefined
    let ativo = true

    listarMinhasAvaliacoes()
      .then((lista) => {
        if (ativo) setAvaliadas(idsReservasAvaliadas(lista))
      })
      .catch(() => {})

    return () => {
      ativo = false
    }
  }, [confirmada])

  return [avaliadas, setAvaliadas]
}

function ErroConsulta({ mensagem }) {
  return (
    <div className="alert alert-danger">
      Não foi possível consultar a reserva: {mensagem}
      <div className="mt-3">
        <Link className="btn btn-outline-primary btn-sm" to="/checkout">
          Voltar ao checkout
        </Link>
      </div>
    </div>
  )
}

function Processando({ codigo, erro }) {
  return (
    <div className="card shadow-sm text-center">
      <div className="card-body py-5">
        <output className="spinner-border text-primary mb-3">
          <span className="visually-hidden">Processando...</span>
        </output>
        <h2 className="h4">Processando sua reserva</h2>
        <p className="text-secondary mb-1">
          Estamos verificando a disponibilidade e confirmando o pagamento.
        </p>
        <p className="text-secondary small mb-0">
          Código {codigo} · atualizando a cada 3 segundos
        </p>
        {erro && (
          <div className="alert alert-warning small mt-3 mb-0">
            Falha ao atualizar ({erro}). Tentando novamente...
          </div>
        )}
      </div>
    </div>
  )
}

function Voucher({ reserva, codigo, detalhes }) {
  const hotel = detalhes?.hotel
  const quarto = detalhes?.quarto

  return (
    <div className="card shadow-sm border-success">
      <div className="card-header bg-success text-white">
        <h2 className="h4 mb-0">Reserva confirmada</h2>
      </div>
      <div className="card-body">
        <p className="text-secondary mb-3">Voucher nº {codigo}</p>

        <dl className="row mb-0">
          <dt className="col-sm-4">Hotel</dt>
          <dd className="col-sm-8">{hotel?.nome ?? '—'}</dd>

          <dt className="col-sm-4">Quarto</dt>
          <dd className="col-sm-8">{quarto?.tipo ?? '—'}</dd>

          <dt className="col-sm-4">Entrada</dt>
          <dd className="col-sm-8">{formatarData(reserva.data_entrada)}</dd>

          <dt className="col-sm-4">Saída</dt>
          <dd className="col-sm-8">{formatarData(reserva.data_saida)}</dd>

          <dt className="col-sm-4">Hóspedes</dt>
          <dd className="col-sm-8">{descreverHospedes(reserva)}</dd>

          <dt className="col-sm-4">Valor total</dt>
          <dd className="col-sm-8 fw-bold">
            {formatarMoeda(paraCentavos(reserva.valor_total))}
          </dd>
        </dl>
      </div>
      <div className="card-footer d-grid d-sm-flex gap-2">
        <button type="button" className="btn btn-outline-secondary" onClick={() => window.print()}>
          Imprimir voucher
        </button>
        <Link className="btn btn-primary" to="/checkout">
          Nova reserva
        </Link>
      </div>
    </div>
  )
}

function Cancelada({ codigo }) {
  return (
    <div className="card shadow-sm border-danger">
      <div className="card-header bg-danger text-white">
        <h2 className="h4 mb-0">Não foi possível confirmar a reserva</h2>
      </div>
      <div className="card-body">
        <p className="mb-2">
          Sua reserva {codigo} foi cancelada. Isso acontece quando o período já foi reservado por
          outro cliente ou quando o pagamento é recusado.
        </p>
        <p className="text-secondary small mb-0">Nenhum valor foi cobrado.</p>
      </div>
      <div className="card-footer">
        <Link className="btn btn-primary" to="/checkout">
          Tentar novamente
        </Link>
      </div>
    </div>
  )
}

export default function ReservaStatus() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { reserva, erro } = useReserva(id)
  const detalhes = useDetalhesDoQuarto(reserva)
  const [avaliadas, setAvaliadas] = useReservasAvaliadas(reserva)

  if (erro === '401') return <Navigate to="/login" replace />

  if (!reserva) {
    if (erro) return <ErroConsulta mensagem={erro} />
    return (
      <CarregandoSkeleton rotulo="Carregando reserva...">
        <SkeletonCartao linhas={5} />
      </CarregandoSkeleton>
    )
  }

  const codigo = reserva.id.slice(0, 8).toUpperCase()

  if (emAndamento(reserva)) return <Processando codigo={codigo} erro={erro} />
  if (reserva.status === 'Confirmada') {
    const mostrarForm = avaliadas && deveMostrarAvaliacao(reserva, avaliadas)
    const acabouDeAvaliar = avaliadas?.has(reserva.id) && !mostrarForm
    return (
      <>
        <Voucher reserva={reserva} codigo={codigo} detalhes={detalhes} />
        {mostrarForm && (
          <AvaliacaoForm
            reservaId={reserva.id}
            onAvaliada={() => setAvaliadas(new Set([...avaliadas, reserva.id]))}
            onSessaoExpirada={() => navigate('/login', { replace: true })}
          />
        )}
        {acabouDeAvaliar && (
          <div className="alert alert-success mt-4">Obrigado! Sua avaliação foi registrada.</div>
        )}
      </>
    )
  }
  return <Cancelada codigo={codigo} />
}