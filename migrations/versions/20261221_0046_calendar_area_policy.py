"""Persist calendar area policy and doctor scheduling category.

Existing calendars retain three areas, and existing doctors remain operational.
This migration does not classify the nine confirmed doctors or activate the new mode.

Revision ID: 20261221_0046
Revises: 20261116_0045
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261221_0046"
down_revision: str | None = "20261116_0045"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "calendars",
        sa.Column(
            "area_policy", sa.String(length=30), nullable=False,
            server_default="three_areas",
        ),
    )
    op.add_column("calendars", sa.Column("area_policy_changed_by", sa.String(length=36)))
    op.add_column(
        "calendars", sa.Column("area_policy_changed_at", sa.DateTime(timezone=True))
    )
    op.create_check_constraint(
        "ck_calendars_area_policy",
        "calendars",
        "area_policy IN ('three_areas', 'pista_disponible')",
    )

    op.add_column(
        "doctors",
        sa.Column(
            "scheduling_category", sa.String(length=30), nullable=False,
            server_default="calendar",
        ),
    )
    op.add_column("doctors", sa.Column("scheduling_category_changed_by", sa.String(length=36)))
    op.add_column(
        "doctors", sa.Column("scheduling_category_changed_at", sa.DateTime(timezone=True))
    )
    op.create_check_constraint(
        "ck_doctors_scheduling_category",
        "doctors",
        "scheduling_category IN ('calendar', 'emergency_informational')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_doctors_scheduling_category", "doctors", type_="check")
    op.drop_column("doctors", "scheduling_category_changed_at")
    op.drop_column("doctors", "scheduling_category_changed_by")
    op.drop_column("doctors", "scheduling_category")
    op.drop_constraint("ck_calendars_area_policy", "calendars", type_="check")
    op.drop_column("calendars", "area_policy_changed_at")
    op.drop_column("calendars", "area_policy_changed_by")
    op.drop_column("calendars", "area_policy")
