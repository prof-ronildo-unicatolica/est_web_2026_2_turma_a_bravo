import { useEffect } from 'react'

export default function ConfirmarExclusaoModal({
  titulo,
  nome,
  erro,
  excluindo,
  onConfirmar,
  onFechar,
}) {
  useEffect(() => {
    function aoTeclar(evento) {
      if (evento.key === 'Escape' && !excluindo) onFechar()
    }
    document.addEventListener('keydown', aoTeclar)
    return () => document.removeEventListener('keydown', aoTeclar)
  }, [excluindo, onFechar])

  return (
    <>
      <div
        className="modal fade show d-block"
        tabIndex="-1"
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-excluir-registro"
      >
        <div className="modal-dialog modal-dialog-centered">
          <div className="modal-content">
            <div className="modal-header">
              <h5 className="modal-title" id="titulo-excluir-registro">
                {titulo}
              </h5>
              <button
                type="button"
                className="btn-close"
                aria-label="Fechar"
                onClick={onFechar}
                disabled={excluindo}
              />
            </div>

            <div className="modal-body">
              <p className="mb-1">
                Deseja realmente excluir <strong>{nome}</strong>?
              </p>
              <p className="text-muted mb-0">Esta ação não pode ser desfeita.</p>
              {erro && (
                <div className="alert alert-danger mt-3 mb-0" role="alert">
                  {erro}
                </div>
              )}
            </div>

            <div className="modal-footer">
              <button
                type="button"
                className="btn btn-outline-secondary"
                onClick={onFechar}
                disabled={excluindo}
              >
                Cancelar
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={onConfirmar}
                disabled={excluindo}
              >
                {excluindo ? 'Excluindo...' : 'Excluir'}
              </button>
            </div>
          </div>
        </div>
      </div>
      <div className="modal-backdrop fade show" />
    </>
  )
}