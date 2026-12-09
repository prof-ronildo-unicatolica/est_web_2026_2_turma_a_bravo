"""Servico de avaliacao de hospedagens - Sprint 9 (RFO12)."""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflitoError,
    RecursoNaoEncontradoError,
    RegraDeNegocioError,
)
from app.models.avaliacao import Avaliacao
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.repositories.avaliacao_repository import AvaliacaoRepository
from app.schemas.avaliacao import AvaliacaoCreateSchema

# Mesmo fuso da politica de cancelamento: o "hoje" do hospede.
FUSO = timezone(timedelta(hours=-3))


def _reserva_ja_avaliada() -> ConflitoError:
    return ConflitoError(
        "Esta reserva ja foi avaliada",
        codigo="reserva_ja_avaliada",
    )


class AvaliacaoService:
    """Regras: reserva do proprio usuario, Confirmada, check-out ja passado e
    uma unica avaliacao por reserva."""

    def __init__(self, db: Session):
        self.db = db
        self.repository = AvaliacaoRepository(db)

    def avaliar(
        self,
        cliente_email: str,
        dados: AvaliacaoCreateSchema,
    ) -> Avaliacao:
        reserva = self._buscar_reserva_do_cliente(dados.reserva_id, cliente_email)
        self._validar_reserva_avaliavel(reserva)

        if self.repository.get_by_reserva(reserva.id) is not None:
            raise _reserva_ja_avaliada()

        # A Reserva nao guarda o hotel: ele vem do Quarto.
        quarto = self.db.get(Quarto, reserva.quarto_id)
        if quarto is None:
            raise RecursoNaoEncontradoError(
                "Quarto da reserva nao encontrado",
                codigo="quarto_nao_encontrado",
            )

        comentario = (dados.comentario or "").strip() or None

        try:
            return self.repository.create(
                reserva_id=reserva.id,
                hotel_id=quarto.hotel_id,
                cliente_email=cliente_email,
                nota=dados.nota,
                comentario=comentario,
            )
        except IntegrityError as erro:
            # Duas requisicoes simultaneas passaram pela checagem acima:
            # a restricao unica de reserva_id garante a regra mesmo assim.
            raise _reserva_ja_avaliada() from erro

    def listar_do_cliente(self, cliente_email: str) -> list[Avaliacao]:
        return self.repository.list_by_cliente(cliente_email)

    def _buscar_reserva_do_cliente(
        self,
        reserva_id: uuid.UUID,
        cliente_email: str,
    ) -> Reserva:
        reserva = (
            self.db.query(Reserva)
            .filter(
                Reserva.id == reserva_id,
                Reserva.cliente_email == cliente_email,
            )
            .first()
        )

        # Reserva de outro usuario responde igual a inexistente (nao vaza dados).
        if reserva is None:
            raise RecursoNaoEncontradoError(
                "Reserva nao encontrada",
                codigo="reserva_nao_encontrada",
            )

        return reserva

    @staticmethod
    def _validar_reserva_avaliavel(reserva: Reserva) -> None:
        if reserva.status != "Confirmada":
            raise RegraDeNegocioError(
                "Somente reservas confirmadas podem ser avaliadas",
                codigo="reserva_nao_confirmada",
                status=reserva.status,
            )

        # So depois do dia do check-out; no proprio dia a estadia ainda nao acabou.
        if reserva.data_saida >= datetime.now(FUSO).date():
            raise RegraDeNegocioError(
                "A reserva so pode ser avaliada depois do check-out",
                codigo="estadia_nao_concluida",
                data_saida=reserva.data_saida.isoformat(),
            )