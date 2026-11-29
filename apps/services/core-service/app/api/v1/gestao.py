import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.database import get_db, get_mongo_db
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.repositories.cidade_repository import CidadeRepository
from app.repositories.hotel_repository import HotelRepository
from app.schemas.hotel import (
    CidadeCreateSchema,
    CidadeResponseSchema,
    CidadeUpdateSchema,
    HotelCreateSchema,
    HotelResponseSchema,
    HotelUpdateSchema,
)
from app.services.catalogo_hoteis import sincronizar_hoteis_por_ids

router = APIRouter(tags=["Gestao"])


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


def _buscar_cidade(
    repository: CidadeRepository,
    cidade_id: uuid.UUID,
) -> Cidade:
    cidade = repository.get_by_id(cidade_id)

    if cidade is None:
        raise HTTPException(
            status_code=404,
            detail="Cidade nao encontrada",
        )

    return cidade


def _buscar_hotel(
    repository: HotelRepository,
    hotel_id: uuid.UUID,
) -> Hotel:
    hotel = repository.get_by_id(hotel_id)

    if hotel is None:
        raise HTTPException(
            status_code=404,
            detail="Hotel nao encontrado",
        )

    return hotel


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
    repository = CidadeRepository(db)

    return [
        _resposta_cidade(cidade)
        for cidade in repository.list()
    ]


@router.get(
    "/cidades/{cidade_id}",
    response_model=CidadeResponseSchema,
)
def buscar_cidade(
    cidade_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    repository = CidadeRepository(db)
    cidade = _buscar_cidade(repository, cidade_id)

    return _resposta_cidade(cidade)


@router.post(
    "/cidades/",
    response_model=CidadeResponseSchema,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
    dependencies=[Depends(get_current_admin)],
)
@router.post(
    "/cidades",
    response_model=CidadeResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
)
def criar_cidade(
    payload: CidadeCreateSchema,
    db: Session = Depends(get_db),
):
    repository = CidadeRepository(db)

    cidade = repository.create(
        nome=payload.nome.strip(),
        uf=payload.uf.strip().upper(),
        limite_territorial=payload.limite_territorial,
    )

    return _resposta_cidade(
        cidade,
        payload.status or "Ativa",
    )


@router.put(
    "/cidades/{cidade_id}",
    response_model=CidadeResponseSchema,
    dependencies=[Depends(get_current_admin)],
)
async def atualizar_cidade(
    cidade_id: uuid.UUID,
    payload: CidadeUpdateSchema,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    repository = CidadeRepository(db)
    cidade = _buscar_cidade(repository, cidade_id)

    hotel_ids = {hotel.id for hotel in cidade.hoteis}

    nome = (
        payload.nome.strip()
        if payload.nome is not None
        else None
    )

    uf = (
        payload.uf.strip().upper()
        if payload.uf is not None
        else None
    )

    cidade = repository.update(
        cidade=cidade,
        nome=nome,
        uf=uf,
        limite_territorial=payload.limite_territorial,
    )

    await sincronizar_hoteis_por_ids(
        db, mongo_db, hotel_ids
    )

    return _resposta_cidade(cidade, payload.status)


@router.delete(
    "/cidades/{cidade_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)],
)
async def excluir_cidade(
    cidade_id: uuid.UUID,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    repository = CidadeRepository(db)
    cidade = _buscar_cidade(repository, cidade_id)

    hotel_ids = {hotel.id for hotel in cidade.hoteis}

    repository.delete(cidade)

    await sincronizar_hoteis_por_ids(
        db, mongo_db, hotel_ids
    )

    return None


@router.get(
    "/hoteis",
    response_model=list[HotelResponseSchema],
)
def listar_hoteis(
    cidade_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
):
    repository = HotelRepository(db)

    return [
        _resposta_hotel(hotel)
        for hotel in repository.list(cidade_id=cidade_id)
    ]


@router.get(
    "/hoteis/{hotel_id}",
    response_model=HotelResponseSchema,
)
def obter_hotel(
    hotel_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    repository = HotelRepository(db)
    hotel = _buscar_hotel(repository, hotel_id)

    return _resposta_hotel(hotel)


@router.post(
    "/hoteis",
    response_model=HotelResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
)
async def criar_hotel(
    payload: HotelCreateSchema,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    cidade_repository = CidadeRepository(db)
    hotel_repository = HotelRepository(db)

    cidade = _buscar_cidade(
        cidade_repository,
        payload.cidade_id,
    )

    hotel = hotel_repository.create(
        nome=payload.nome.strip(),
        endereco=payload.endereco.strip(),
        estrelas=payload.estrelas,
        cidade_id=cidade.id,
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
    dependencies=[Depends(get_current_admin)],
)
async def atualizar_hotel(
    hotel_id: uuid.UUID,
    payload: HotelUpdateSchema,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    hotel_repository = HotelRepository(db)
    cidade_repository = CidadeRepository(db)

    hotel = _buscar_hotel(
        hotel_repository,
        hotel_id,
    )

    if payload.cidade_id is not None:
        cidade = _buscar_cidade(
            cidade_repository,
            payload.cidade_id,
        )
        hotel.cidade_id = cidade.id

    if payload.nome is not None:
        hotel.nome = payload.nome.strip()

    if payload.endereco is not None:
        hotel.endereco = payload.endereco.strip()

    if payload.estrelas is not None:
        hotel.estrelas = payload.estrelas

    if payload.diaria is not None:
        hotel.diaria = payload.diaria

    db.commit()
    db.refresh(hotel)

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
    dependencies=[Depends(get_current_admin)],
)
async def excluir_hotel(
    hotel_id: uuid.UUID,
    db: Session = Depends(get_db),
    mongo_db=Depends(get_mongo_db),
):
    repository = HotelRepository(db)
    hotel = _buscar_hotel(repository, hotel_id)

    db.delete(hotel)
    db.commit()

    await sincronizar_hoteis_por_ids(
        db, mongo_db, {hotel_id}
    )

    return None