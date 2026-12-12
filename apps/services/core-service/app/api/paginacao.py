from dataclasses import dataclass
from math import ceil

from fastapi import Query, Response

TAMANHO_PADRAO = 20
TAMANHO_MAXIMO = 100
CABECALHOS_PAGINACAO = [
    "X-Total-Count",
    "X-Pagina",
    "X-Por-Pagina",
    "X-Total-Paginas",
]


@dataclass(frozen=True)
class Paginacao:
    pagina: int | None
    por_pagina: int | None


def parametros_paginacao(
    pagina: int | None = Query(default=None, ge=1),
    por_pagina: int | None = Query(default=None, ge=1, le=TAMANHO_MAXIMO),
) -> Paginacao:
    return Paginacao(pagina, por_pagina)


def paginar(consulta, paginacao: Paginacao, response: Response) -> list:
    if paginacao.pagina is None and paginacao.por_pagina is None:
        itens = consulta.all()
        response.headers["X-Total-Count"] = str(len(itens))
        return itens

    pagina = paginacao.pagina or 1
    por_pagina = paginacao.por_pagina or TAMANHO_PADRAO
    total = consulta.order_by(None).count()

    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Pagina"] = str(pagina)
    response.headers["X-Por-Pagina"] = str(por_pagina)
    response.headers["X-Total-Paginas"] = str(ceil(total / por_pagina))

    return consulta.offset((pagina - 1) * por_pagina).limit(por_pagina).all()