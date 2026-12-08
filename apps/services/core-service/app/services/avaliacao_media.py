import uuid
from collections.abc import Iterable

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.avaliacao import Avaliacao

MediaHotel = tuple[float | None, int]

SEM_AVALIACOES: MediaHotel = (None, 0)


def medias_por_hotel(
    db: Session,
    hotel_ids: Iterable[uuid.UUID],
) -> dict[uuid.UUID, MediaHotel]:
    ids = list(hotel_ids)

    if not ids:
        return {}

    linhas = (
        db.query(
            Avaliacao.hotel_id,
            func.avg(Avaliacao.nota),
            func.count(),
        )
        .filter(Avaliacao.hotel_id.in_(ids))
        .group_by(Avaliacao.hotel_id)
        .all()
    )

    return {
        hotel_id: (round(float(media), 1), total)
        for hotel_id, media, total in linhas
    }


def media_do_hotel(db: Session, hotel_id: uuid.UUID) -> MediaHotel:
    return medias_por_hotel(db, [hotel_id]).get(hotel_id, SEM_AVALIACOES)