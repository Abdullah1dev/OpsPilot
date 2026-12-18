
"""add google account identity and oauth nonce

Revision ID: 33a872d63efe
Revises: 6070b841c0ed
Create Date: 2026-12-18 20:51:27.055576
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "33a872d63efe"
down_revision: Union[str, Sequence[str], None] = "6070b841c0ed"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "google_integrations",
        sa.Column(
            "google_account_id",
            sa.String(length=255),
            nullable=True,
        ),
    )

    op.add_column(
        "google_oauth_transactions",
        sa.Column(
            "nonce_hash",
            sa.String(length=64),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column(
        "google_oauth_transactions",
        "nonce_hash",
    )

    op.drop_column(
        "google_integrations",
        "google_account_id",
    )
