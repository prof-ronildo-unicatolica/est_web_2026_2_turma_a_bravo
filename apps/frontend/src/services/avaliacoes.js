import { apiFetch } from './api'
import { montarPayloadAvaliacao } from '../utils/avaliacao'

// POST /avaliacoes. Em caso de erro, a Error lancada traz a mensagem (detail) do backend.
export function enviarAvaliacao(reservaId, dados) {
  return apiFetch('/avaliacoes', {
    method: 'POST',
    body: JSON.stringify(montarPayloadAvaliacao(reservaId, dados)),
  })
}

// GET /avaliacoes/minhas.
export function listarMinhasAvaliacoes() {
  return apiFetch('/avaliacoes/minhas')
}
