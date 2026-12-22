"""Initial 48-table Healthcare AI Platform schema.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-21 22:10:00.000000

"""
from typing import Sequence, Union

from alembic import op

from app.db.base import Base
import app.models  # noqa: F401 - ensure all 48 models are registered


revision: str = "001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind, checkfirst=True)
