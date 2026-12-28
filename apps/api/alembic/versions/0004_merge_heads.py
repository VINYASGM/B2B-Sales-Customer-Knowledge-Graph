"""Merge audit partition helper and runtime territory RLS heads.

Revision ID: 0004_merge_heads
Revises: 0002_audit_partition_helper, 0003_runtime_territory_rls
Create Date: 2026-12-27 21:25:00+00:00
"""
from __future__ import annotations

from typing import Sequence, Union

revision: str = "0004_merge_heads"
down_revision: Union[str, Sequence[str], None] = (
    "0002_audit_partition_helper",
    "0003_runtime_territory_rls",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
