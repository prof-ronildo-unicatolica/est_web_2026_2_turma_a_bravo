"""Cria tabela de avaliacoes dos hoteis - Sprint 9."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "avaliacoes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("reserva_id", sa.Uuid(), nullable=False),
        sa.Column("hotel_id", sa.Uuid(), nullable=False),
        sa.Column("cliente_email", sa.String(255), nullable=False),
        sa.Column("nota", sa.Integer(), nullable=False),
        sa.Column("comentario", sa.Text(), nullable=True),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["reserva_id"], ["reservas.id"]
        ),
        sa.ForeignKeyConstraint(
            ["hotel_id"], ["hoteis.id"]
        ),
        sa.UniqueConstraint("reserva_id"),
        sa.CheckConstraint(
            "nota >= 1 AND nota <= 5",
            name="ck_avaliacoes_nota",
        ),
    )

    op.create_index(
        "ix_avaliacoes_hotel_id",
        "avaliacoes",
        ["hotel_id"],
    )

    op.create_index(
        "ix_avaliacoes_cliente_email",
        "avaliacoes",
        ["cliente_email"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_avaliacoes_cliente_email",
        table_name="avaliacoes",
    )

    op.drop_index(
        "ix_avaliacoes_hotel_id",
        table_name="avaliacoes",
    )

    op.drop_table("avaliacoes")