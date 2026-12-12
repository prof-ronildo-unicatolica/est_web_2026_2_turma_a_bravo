from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "012"
down_revision: Union[str, None] = "011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDICES = (
    (
        "ix_reservas_ocupacao",
        "reservas",
        ["quarto_id", "data_saida", "data_entrada"],
        "status IN ('Confirmada', 'Processando')",
    ),
    (
        "ix_reservas_cliente_criado",
        "reservas",
        ["cliente_email", "criado_em", "id"],
        None,
    ),
    (
        "ix_eventos_outbox_pendentes",
        "eventos_outbox",
        ["criado_em", "id"],
        "status = 'Pendente'",
    ),
    (
        "ix_tarifas_temporada_hotel_periodo",
        "tarifas_temporada",
        ["hotel_id", "data_inicio", "data_fim"],
        None,
    ),
    ("ix_quartos_hotel_id", "quartos", ["hotel_id"], None),
    ("ix_servicos_adicionais_hotel_id", "servicos_adicionais", ["hotel_id"], None),
    (
        "ix_hotel_comodidade_comodidade_id",
        "hotel_comodidade",
        ["comodidade_id"],
        None,
    ),
)


def upgrade() -> None:
    for nome, tabela, colunas, condicao in INDICES:
        op.create_index(
            nome,
            tabela,
            colunas,
            postgresql_where=sa.text(condicao) if condicao else None,
        )

    op.drop_index("ix_reservas_cliente_email", table_name="reservas")
    op.drop_index("ix_eventos_outbox_status", table_name="eventos_outbox")


def downgrade() -> None:
    op.create_index("ix_eventos_outbox_status", "eventos_outbox", ["status"])
    op.create_index("ix_reservas_cliente_email", "reservas", ["cliente_email"])

    for nome, tabela, _, _ in reversed(INDICES):
        op.drop_index(nome, table_name=tabela)