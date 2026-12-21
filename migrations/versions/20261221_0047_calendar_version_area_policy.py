"""Keep each calendar version's area policy for historical reports.

Revision ID: 20261221_0047
Revises: 20261221_0046
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261221_0047"
down_revision: str | None = "20261221_0046"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "calendar_versions",
        sa.Column("area_policy", sa.String(length=30), nullable=False, server_default="three_areas"),
    )
    op.execute("""
        UPDATE calendar_versions AS v
        SET area_policy = c.area_policy
        FROM calendars AS c
        WHERE v.calendar_id = c.id
    """)
    op.create_check_constraint(
        "ck_calendar_versions_area_policy", "calendar_versions",
        "area_policy IN ('three_areas', 'pista_disponible')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_calendar_versions_area_policy", "calendar_versions", type_="check")
    op.drop_column("calendar_versions", "area_policy")
