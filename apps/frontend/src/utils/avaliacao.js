export const NOTA_MINIMA = 1
export const NOTA_MAXIMA = 5

function dataLocalIso(agora) {
  const mes = String(agora.getMonth() + 1).padStart(2, '0')
  const dia = String(agora.getDate()).padStart(2, '0')
  return `${agora.getFullYear()}-${mes}-${dia}`
}

// Ids das reservas que o usuario ja avaliou (resposta de GET /avaliacoes/minhas).
export function idsReservasAvaliadas(avaliacoes) {
  return new Set((avaliacoes ?? []).map((item) => item.reserva_id))
}

// O formulario so aparece quando a avaliacao seria aceita: reserva confirmada,
// check-out ja passado e ainda sem avaliacao do usuario.
export function deveMostrarAvaliacao(reserva, reservasAvaliadas, agora = new Date()) {
  if (!reserva || reserva.status !== 'Confirmada') return false
  if (String(reserva.data_saida).slice(0, 10) >= dataLocalIso(agora)) return false
  return !reservasAvaliadas.has(reserva.id)
}

// Validacao previa para evitar uma chamada que o backend recusaria (nota 1 a 5).
export function validarAvaliacao({ nota }) {
  const valor = Number(nota)
  if (!Number.isInteger(valor) || valor < NOTA_MINIMA || valor > NOTA_MAXIMA) {
    return { nota: `Escolha uma nota de ${NOTA_MINIMA} a ${NOTA_MAXIMA}.` }
  }
  return {}
}

// Corpo de POST /avaliacoes. Comentario vazio vai como null.
export function montarPayloadAvaliacao(reservaId, { nota, comentario }) {
  const texto = (comentario ?? '').trim()
  return {
    reserva_id: reservaId,
    nota: Number(nota),
    comentario: texto === '' ? null : texto,
  }
}
