
import uuid
from contextlib import contextmanager

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.database import get_db, get_mongo_db
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.schemas.hotel import (
    CidadeCreateSchema,
    CidadeResponseSchema,
    CidadeUpdateSchema,
    HotelCreateSchema,
    HotelResponseSchema,
    HotelUpdateSchema,
)
from app.services.catalogo_hoteis import sincronizar_hoteis_por_ids
from app.services.hotel_service import (
    CidadeJaExisteError,
    CidadeNaoEncontradaError,
    CidadeService,
    HotelNaoEncontradoError,
    HotelService,
)

router = APIRouter(tags=["Gestao"])


@contextmanager
def _tratar_erros_dominio():
    try:
        yield
    except CidadeJaExisteError as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(erro),
        ) from erro
    except CidadeNaoEncontradaError as erro:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cidade nao encontrada",
        ) from erro
    except HotelNaoEncontradoError as erro:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hotel nao encontrado",
        ) from erro


def _resposta_cidade(
    cidade: Cidade,
    situacao: str | None = None,
) -> CidadeResponseSchema:
    return CidadeResponseSchema(
        id=cidade.id,
        nome=cidade.nome,
        uf=cidade.uf,
        limite_territorial=cidade.limite_territorial,
        hoteis=len(cidade.hoteis),
        status=situacao or ("Ativa" if cidade.hoteis else "Inativa"),
    )


def _resposta_hotel(
    hotel: Hotel,
    situacao: str = "Ativo",
) -> HotelResponseSchema:
    return HotelResponseSchema(
        id=hotel.id,
        nome=hotel.nome,
        endereco=hotel.endereco,
        estrelas=hotel.estrelas,
        cidade_id=hotel.cidade_id,
        cidade_nome=hotel.cidade.nome,
        cidade=hotel.cidade,
        status=situacao,
        diaria=hotel.diaria or "R$ 0",
    )

@router.put(
    "/cidades/{cidade_id}",
    response_model=CidadeResponseSchema,
    responses={404: {"description": "Cidade não encontrada"}},

@router.get(
    "/cidades/",
    response_model=list[CidadeResponseSchema],
    include_in_schema=False,
)
@router.get(
    "/cidades",
    response_model=list[CidadeResponseSchema],
)
def listar_cidades(db: Session = Depends(get_db)):
    service = CidadeService(db)

    return [
        _resposta_cidade(cidade)
        for cidade in service.listar()
    ]


@router.get(
    "/cidades/{cidade_id}",
    responses={404: {"description": "Cidade nao encontrada"}},
    response_model=CidadeResponseSchema,
)
def buscar_cidade(
    cidade_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    service = CidadeService(db)

    with _tratar_erros_dominio():
        cidade = service.obter(cidade_id)

    return _resposta_cidade(cidade)


@router.post(
    "/cidades/",
    responses={409: {"description": "Cidade ja cadastrada"}},
    response_model=CidadeResponseSchema,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
    dependencies=[Depends(get_current_admin)],
)
@router.post(
    "/cidades",
    responses={409: {"description": "Cidade ja cadastrada"}},
    response_model=CidadeResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
)
def criar_cidade(
    payload: CidadeCreateSchema,
    db: Session = Depends(get_db),
):
    service = CidadeService(db)

    with _tratar_erros_dominio():
        cidade = service.criar(
            nome=payload.nome,
            uf=payload.uf,
            limite_territorial=payload.limite_territorial,
        )

    return _resposta_cidade(
        cidade,
        payload.status or "Ativa",
    )


@router.put(
    "/cidades/{cidade_id}",
    responses={404: {"description": "Cidade nao encontrada"}, 409: {"description": "Cidade ja cadastrada"}},
    response_model=CidadeResponseSchema,
    dependencies=[Depends(get_current_admin)],
)
async def atualizar_cidade(
    cidade_id: uuid.UUID,
    payload: CidadeUpdateSchema,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    service = CidadeService(db)

    with _tratar_erros_dominio():
        cidade = service.obter(cidade_id)

        hotel_ids = {hotel.id for hotel in cidade.hoteis}

        cidade = service.atualizar(
            cidade_id=cidade_id,
            nome=payload.nome,
            uf=payload.uf,
            limite_territorial=payload.limite_territorial,
        )

    await sincronizar_hoteis_por_ids(
        db, mongo_db, hotel_ids
    )

@router.delete(
    "/cidades/{cidade_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Cidade não encontrada"}},
    return _resposta_cidade(cidade, payload.status)


@router.delete(
    "/cidades/{cidade_id}",
    responses={404: {"description": "Cidade nao encontrada"}},
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)],
)
async def excluir_cidade(
    cidade_id: uuid.UUID,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    service = CidadeService(db)

    with _tratar_erros_dominio():
        cidade = service.obter(cidade_id)

        hotel_ids = {hotel.id for hotel in cidade.hoteis}

        service.excluir(cidade_id)

    await sincronizar_hoteis_por_ids(
        db, mongo_db, hotel_ids
    )

    return None


@router.get(
    "/hoteis",
    responses={404: {"description": "Cidade nao encontrada"}},
    response_model=list[HotelResponseSchema],
)
def listar_hoteis(
    cidade_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
):
    service = HotelService(db)

    with _tratar_erros_dominio():
        hoteis = service.listar(cidade_id=cidade_id)

    return [
        _resposta_hotel(hotel)
        for hotel in hoteis
    ]

@router.post("/hoteis", response_model=HotelResponseSchema, status_code=status.HTTP_201_CREATED)

@router.get(
    "/hoteis/{hotel_id}",
    responses={404: {"description": "Hotel nao encontrado"}},
    response_model=HotelResponseSchema,
)
def obter_hotel(
    hotel_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    service = HotelService(db)

    with _tratar_erros_dominio():
        hotel = service.obter(hotel_id)

    return _resposta_hotel(hotel)


@router.post(
    "/hoteis",
    responses={404: {"description": "Cidade nao encontrada"}},
    response_model=HotelResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
)
async def criar_hotel(
    payload: HotelCreateSchema,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    service = HotelService(db)

    with _tratar_erros_dominio():
        hotel = service.criar(
            nome=payload.nome,
            endereco=payload.endereco,
            estrelas=payload.estrelas,
            cidade_id=payload.cidade_id,
            diaria=payload.diaria or "R$ 0",
        )

    await sincronizar_hoteis_por_ids(
        db, mongo_db, {hotel.id}
    )

    return _resposta_hotel(
        hotel,
        payload.status or "Ativo",
    )

@router.put(
    "/hoteis/{hotel_id}",
    response_model=HotelResponseSchema,
    responses={404: {"description": "Hotel ou cidade não encontrados"}},

@router.put(
    "/hoteis/{hotel_id}",
    responses={404: {"description": "Hotel ou cidade nao encontrada"}},
    response_model=HotelResponseSchema,
    dependencies=[Depends(get_current_admin)],
)
async def atualizar_hotel(
    hotel_id: uuid.UUID,
    payload: HotelUpdateSchema,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    service = HotelService(db)

    with _tratar_erros_dominio():
        hotel = service.atualizar(
            hotel_id=hotel_id,
            nome=payload.nome,
            endereco=payload.endereco,
            estrelas=payload.estrelas,
            cidade_id=payload.cidade_id,
            diaria=payload.diaria,
        )

    await sincronizar_hoteis_por_ids(
        db, mongo_db, {hotel.id}
    )

    return _resposta_hotel(
        hotel,
        payload.status or "Ativo",
    )

@router.delete(
    "/hoteis/{hotel_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Hotel não encontrado"}},

@router.delete(
    "/hoteis/{hotel_id}",
    responses={404: {"description": "Hotel nao encontrado"}},
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)],
)
async def excluir_hotel(
    hotel_id: uuid.UUID,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    service = HotelService(db)

    with _tratar_erros_dominio():
        service.excluir(hotel_id)

    await sincronizar_hoteis_por_ids(
        db, mongo_db, {hotel_id}
    )

    return None
