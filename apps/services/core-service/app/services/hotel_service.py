
import uuid

from sqlalchemy.orm import Session

from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.repositories.cidade_repository import CidadeRepository
from app.repositories.hotel_repository import HotelRepository


# Excecoes de dominio.


class RegraDeNegocioError(Exception):
    """Base das excecoes de regras de negocio."""


class CidadeJaExisteError(RegraDeNegocioError):
    pass


class CidadeNaoEncontradaError(RegraDeNegocioError):
    pass


class HotelNaoEncontradoError(RegraDeNegocioError):
    pass


# Servico de cidades.


class CidadeService:
    def __init__(self, db: Session):
        self.repository = CidadeRepository(db)

    def criar(
        self,
        nome: str,
        uf: str,
        limite_territorial: dict | None = None,
    ) -> Cidade:
        nome = nome.strip()
        uf = uf.strip().upper()

        if self.repository.get_by_nome(nome):
            raise CidadeJaExisteError(
                f"Ja existe uma cidade chamada '{nome}'."
            )

        return self.repository.create(
            nome=nome,
            uf=uf,
            limite_territorial=limite_territorial,
        )

    def listar(self) -> list[Cidade]:
        return self.repository.list()

    def obter(self, cidade_id: uuid.UUID) -> Cidade:
        cidade = self.repository.get_by_id(cidade_id)

        if cidade is None:
            raise CidadeNaoEncontradaError(
                f"Nao existe cidade com id '{cidade_id}'."
            )

        return cidade

    def atualizar(
        self,
        cidade_id: uuid.UUID,
        nome: str | None = None,
        uf: str | None = None,
        limite_territorial: dict | None = None,
    ) -> Cidade:
        cidade = self.obter(cidade_id)

        if nome is not None:
            nome = nome.strip()
            existente = self.repository.get_by_nome(nome)

            if existente is not None and existente.id != cidade.id:
                raise CidadeJaExisteError(
                    f"Ja existe uma cidade chamada '{nome}'."
                )

        if uf is not None:
            uf = uf.strip().upper()

        return self.repository.update(
            cidade=cidade,
            nome=nome,
            uf=uf,
            limite_territorial=limite_territorial,
        )

    def excluir(self, cidade_id: uuid.UUID) -> None:
        cidade = self.obter(cidade_id)
        self.repository.delete(cidade)


# Servico de hoteis.


class HotelService:
    def __init__(self, db: Session):
        self.repository = HotelRepository(db)
        self.cidades = CidadeRepository(db)

    def criar(
        self,
        nome: str,
        cidade_id: uuid.UUID,
        endereco: str,
        estrelas: int,
        diaria: str = "R$ 0",
    ) -> Hotel:
        nome = nome.strip()
        endereco = endereco.strip()

        if not self.cidades.get_by_id(cidade_id):
            raise CidadeNaoEncontradaError(
                f"Nao existe cidade com id '{cidade_id}'."
            )

        return self.repository.create(
            nome=nome,
            cidade_id=cidade_id,
            endereco=endereco,
            estrelas=estrelas,
            diaria=diaria,
        )

    def listar(
        self,
        cidade_id: uuid.UUID | None = None,
    ) -> list[Hotel]:
        if cidade_id is not None:
            if not self.cidades.get_by_id(cidade_id):
                raise CidadeNaoEncontradaError(
                    f"Nao existe cidade com id '{cidade_id}'."
                )

            return self.repository.list_by_cidade(cidade_id)

        return self.repository.list()

    def obter(self, hotel_id: uuid.UUID) -> Hotel:
        hotel = self.repository.get_by_id(hotel_id)

        if hotel is None:
            raise HotelNaoEncontradoError(
                f"Nao existe hotel com id '{hotel_id}'."
            )

        return hotel

    def atualizar(
        self,
        hotel_id: uuid.UUID,
        nome: str | None = None,
        cidade_id: uuid.UUID | None = None,
        endereco: str | None = None,
        estrelas: int | None = None,
        diaria: str | None = None,
    ) -> Hotel:
        hotel = self.obter(hotel_id)

        if cidade_id is not None:
            if not self.cidades.get_by_id(cidade_id):
                raise CidadeNaoEncontradaError(
                    f"Nao existe cidade com id '{cidade_id}'."
                )

        if nome is not None:
            nome = nome.strip()

        if endereco is not None:
            endereco = endereco.strip()

        return self.repository.update(
            hotel=hotel,
            nome=nome,
            cidade_id=cidade_id,
            endereco=endereco,
            estrelas=estrelas,
            diaria=diaria,
        )

    def excluir(self, hotel_id: uuid.UUID) -> None:
        hotel = self.obter(hotel_id)
        self.repository.delete(hotel)
