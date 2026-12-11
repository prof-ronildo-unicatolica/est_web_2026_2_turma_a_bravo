import { useState } from 'react'
import { enviarAvaliacao } from '../services/avaliacoes'
import { NOTA_MAXIMA, NOTA_MINIMA, validarAvaliacao } from '../utils/avaliacao'

const NOTAS = Array.from({ length: NOTA_MAXIMA - NOTA_MINIMA + 1 }, (_, i) => NOTA_MINIMA + i)

export default function AvaliacaoForm({ reservaId, onAvaliada, onSessaoExpirada }) {
  const [nota, setNota] = useState('')
  const [comentario, setComentario] = useState('')
  const [erroNota, setErroNota] = useState('')
  const [erroApi, setErroApi] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function enviar(evento) {
    evento.preventDefault()
    setErroApi('')

    const erros = validarAvaliacao({ nota })
    setErroNota(erros.nota ?? '')
    if (erros.nota) return

    setEnviando(true)
    try {
      await enviarAvaliacao(reservaId, { nota, comentario })
      onAvaliada?.()
    } catch (e) {
      if (e.message === '401') {
        onSessaoExpirada?.()
        return
      }
      setErroApi(e.message)
      setEnviando(false)
    }
  }

  return (
    <form className="card shadow-sm mt-4" onSubmit={enviar} noValidate>
      <div className="card-header">
        <h2 className="h5 mb-0">Avalie sua estadia</h2>
      </div>
      <div className="card-body">
        <fieldset className="mb-3">
          <legend className="form-label fs-6">Nota</legend>
          <div className="d-flex gap-3">
            {NOTAS.map((valor) => (
              <div className="form-check" key={valor}>
                <input
                  className="form-check-input"
                  type="radio"
                  name="nota"
                  id={`nota-${valor}`}
                  value={valor}
                  checked={String(valor) === String(nota)}
                  onChange={(e) => setNota(e.target.value)}
                  disabled={enviando}
                />
                <label className="form-check-label" htmlFor={`nota-${valor}`}>
                  {valor}
                </label>
              </div>
            ))}
          </div>
          {erroNota && <div className="text-danger small mt-1">{erroNota}</div>}
        </fieldset>

        <div className="mb-3">
          <label className="form-label" htmlFor="comentario">
            Comentário (opcional)
          </label>
          <textarea
            className="form-control"
            id="comentario"
            rows={3}
            value={comentario}
            onChange={(e) => setComentario(e.target.value)}
            disabled={enviando}
          />
        </div>

        {erroApi && (
          <div className="alert alert-danger mb-0" role="alert">
            {erroApi}
          </div>
        )}
      </div>
      <div className="card-footer">
        <button type="submit" className="btn btn-primary" disabled={enviando}>
          {enviando ? 'Enviando...' : 'Enviar avaliação'}
        </button>
      </div>
    </form>
  )
}
