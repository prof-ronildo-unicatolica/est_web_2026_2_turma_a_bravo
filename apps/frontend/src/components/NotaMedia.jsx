export default function NotaMedia({ media, total }) {
  if (!total) {
    return <span className="text-secondary small">Sem avaliações</span>
  }

  const nota = Number(media).toFixed(1).replace('.', ',')
  const rotulo = total === 1 ? 'avaliação' : 'avaliações'

  return (
    <span
      className="d-inline-flex align-items-center gap-1"
      role="img"
      aria-label={`Nota média ${nota} de 5, com ${total} ${rotulo}`}
    >
      <span aria-hidden="true">⭐</span>
      <span className="fw-semibold">{nota}</span>
      <span className="text-secondary small">({total})</span>
    </span>
  )
}