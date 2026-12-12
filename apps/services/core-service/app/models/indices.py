from sqlalchemy import Index, text

from app.models.comodidades import hotel_comodidade
from app.models.evento_outbox import EventoOutbox
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.servico_adicional import ServicoAdicional
from app.models.tarifa_temporada import TarifaTemporada

RESERVA_ATIVA = text("status IN ('Confirmada', 'Processando')")
EVENTO_PENDENTE = text("status = 'Pendente'")

Index(
    "ix_reservas_ocupacao",
    Reserva.quarto_id,
    Reserva.data_saida,
    Reserva.data_entrada,
    postgresql_where=RESERVA_ATIVA,
    sqlite_where=RESERVA_ATIVA,
)
Index(
    "ix_reservas_cliente_criado",
    Reserva.cliente_email,
    Reserva.criado_em,
    Reserva.id,
)
Index(
    "ix_eventos_outbox_pendentes",
    EventoOutbox.criado_em,
    EventoOutbox.id,
    postgresql_where=EVENTO_PENDENTE,
    sqlite_where=EVENTO_PENDENTE,
)
Index(
    "ix_tarifas_temporada_hotel_periodo",
    TarifaTemporada.hotel_id,
    TarifaTemporada.data_inicio,
    TarifaTemporada.data_fim,
)
Index("ix_hoteis_cidade_id", Hotel.cidade_id)
Index("ix_quartos_hotel_id", Quarto.hotel_id)
Index("ix_servicos_adicionais_hotel_id", ServicoAdicional.hotel_id)
Index("ix_hotel_comodidade_comodidade_id", hotel_comodidade.c.comodidade_id)