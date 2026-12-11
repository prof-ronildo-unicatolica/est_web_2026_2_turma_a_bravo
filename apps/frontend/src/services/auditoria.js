import { apiFetch } from './api'
import { montarQueryAuditoria, normalizarPagina, POR_PAGINA_PADRAO } from '../utils/auditoria'

// GET /auditoria (somente administradores). Devolve a pagina ja normalizada.
export async function listarAuditoria(filtros = {}, pagina = 1, porPagina = POR_PAGINA_PADRAO) {
  const resposta = await apiFetch(`/auditoria?${montarQueryAuditoria(filtros, pagina, porPagina)}`)
  return normalizarPagina(resposta, pagina, porPagina)
}
