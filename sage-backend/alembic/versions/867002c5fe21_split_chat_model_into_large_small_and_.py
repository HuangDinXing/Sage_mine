"""split chat_model into large_small and drop embedding_model

Revision ID: 867002c5fe21
Revises: a2b3c4d5e6f7
Create Date: 2026-04-26 06:52:23.905972

This migration only transforms data inside the JSON column
``user_configs.provider_config``; the table schema itself is unchanged.

Upgrade transformation (per row, when provider_config IS NOT NULL):
    {chat_model: X, embedding_model: Y, ...}
        -> {chat_model_large: X, chat_model_small: X, ...}
``embedding_model`` is dropped because the embedding subsystem has been
removed from the application.

Downgrade transformation:
    {chat_model_large: X, chat_model_small: _, ...}
        -> {chat_model: X, ...}
``embedding_model`` cannot be restored on downgrade (the original value
was discarded on upgrade); the key is intentionally left absent so that
Pydantic ``extra="forbid"`` validation under the old schema would still
reject it. Operators downgrading must repopulate ``embedding_model``
manually via the admin UI / API if they intend to roll back fully.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '867002c5fe21'
down_revision: Union[str, None] = 'a2b3c4d5e6f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT id, provider_config FROM user_configs "
            "WHERE provider_config IS NOT NULL"
        )
    ).fetchall()

    for row_id, provider_config in rows:
        if not isinstance(provider_config, dict):
            continue

        new_config = dict(provider_config)
        chat_model = new_config.pop("chat_model", None)
        new_config.pop("embedding_model", None)

        if chat_model is not None:
            new_config["chat_model_large"] = chat_model
            new_config["chat_model_small"] = chat_model

        connection.execute(
            sa.text(
                "UPDATE user_configs SET provider_config = :cfg WHERE id = :id"
            ).bindparams(
                sa.bindparam("cfg", type_=sa.JSON()),
                sa.bindparam("id"),
            ),
            {"cfg": new_config, "id": row_id},
        )


def downgrade() -> None:
    """Downgrade schema."""
    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT id, provider_config FROM user_configs "
            "WHERE provider_config IS NOT NULL"
        )
    ).fetchall()

    for row_id, provider_config in rows:
        if not isinstance(provider_config, dict):
            continue

        new_config = dict(provider_config)
        chat_model_large = new_config.pop("chat_model_large", None)
        new_config.pop("chat_model_small", None)

        if chat_model_large is not None:
            new_config["chat_model"] = chat_model_large

        connection.execute(
            sa.text(
                "UPDATE user_configs SET provider_config = :cfg WHERE id = :id"
            ).bindparams(
                sa.bindparam("cfg", type_=sa.JSON()),
                sa.bindparam("id"),
            ),
            {"cfg": new_config, "id": row_id},
        )
