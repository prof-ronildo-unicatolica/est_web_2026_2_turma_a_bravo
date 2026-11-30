from __future__ import annotations


import uuid

from sqlalchemy.orm import Session, joinedload

from app.models.hotel import Hotel


class HotelRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        nome: str,
        cidade_id: uuid.UUID,
        endereco: str,
        estrelas: int,
        diaria: str = "R$ 0",
    ) -> Hotel:
        hotel = Hotel(
            nome=nome,
            cidade_id=cidade_id,
            endereco=endereco,
            estrelas=estrelas,
            diaria=diaria,
        )

        self.db.add(hotel)
        self.db.commit()
        self.db.refresh(hotel)

        return hotel

    def list(self, cidade_id: uuid.UUID | None = None) -> list[Hotel]:
        query = self.db.query(Hotel).options(joinedload(Hotel.cidade))

        if cidade_id is not None:
            query = query.filter(Hotel.cidade_id == cidade_id)

        return query.order_by(Hotel.nome).all()

    def list_by_cidade(self, cidade_id: uuid.UUID) -> list[Hotel]:
        return self.list(cidade_id=cidade_id)

    def get_by_id(self, hotel_id: uuid.UUID) -> Hotel | None:
        return (
            self.db.query(Hotel)
            .options(joinedload(Hotel.cidade))
            .filter(Hotel.id == hotel_id)
            .first()
        )

    def update(
        self,
        hotel: Hotel,
        nome: str | None = None,
        cidade_id: uuid.UUID | None = None,
        endereco: str | None = None,
        estrelas: int | None = None,
        diaria: str | None = None,
    ) -> Hotel:
        if nome is not None:
            hotel.nome = nome

        if cidade_id is not None:
            hotel.cidade_id = cidade_id

        if endereco is not None:
            hotel.endereco = endereco

        if estrelas is not None:
            hotel.estrelas = estrelas

        if diaria is not None:
            hotel.diaria = diaria

        self.db.commit()
        self.db.refresh(hotel)

        return hotel

    def delete(self, hotel: Hotel) -> None:
        self.db.delete(hotel)
        self.db.commit()
