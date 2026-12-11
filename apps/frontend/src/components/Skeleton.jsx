// Indicadores de carregamento (skeletons). O texto visivel apenas para leitores
// de tela fica no wrapper; os blocos cinzas sao decorativos.

export function Skeleton({ className = '', style }) {
  return <span className={`skeleton ${className}`} style={style} aria-hidden="true" />
}

export function CarregandoSkeleton({ rotulo = 'Carregando...', children }) {
  return (
    <div role="status" aria-live="polite" aria-busy="true">
      <span className="visually-hidden">{rotulo}</span>
      <div aria-hidden="true">{children}</div>
    </div>
  )
}

// Lista de itens (usada no lugar de tabelas e listas enquanto carrega).
export function SkeletonLista({ linhas = 4 }) {
  return (
    <div className="d-flex flex-column gap-3">
      {Array.from({ length: linhas }, (_, i) => (
        <div className="skeleton-item" key={i}>
          <Skeleton className="skeleton-linha w-50" />
          <Skeleton className="skeleton-linha w-75 mb-0" />
        </div>
      ))}
    </div>
  )
}

// Cartao com titulo e algumas linhas (perfil, voucher, resumo).
export function SkeletonCartao({ linhas = 4 }) {
  return (
    <div className="card shadow-sm">
      <div className="card-body">
        <Skeleton className="skeleton-titulo w-50" />
        {Array.from({ length: linhas }, (_, i) => (
          <Skeleton key={i} className={`skeleton-linha ${i % 2 ? 'w-75' : 'w-100'}`} />
        ))}
      </div>
    </div>
  )
}

// Pagina de formulario + resumo (checkout).
export function SkeletonPagina() {
  return (
    <div className="row g-4">
      <div className="col-lg-7">
        <SkeletonCartao linhas={6} />
      </div>
      <div className="col-lg-5">
        <SkeletonCartao linhas={4} />
      </div>
    </div>
  )
}
