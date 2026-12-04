"""Order queued events independently of tied PostgreSQL transaction timestamps."""

import sqlalchemy as sa
from alembic import op

revision = "0003_event_sequence"
down_revision = "0002_business"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "business_events",
        sa.Column("sequence", sa.BigInteger(), sa.Identity(always=True), nullable=False),
    )
    op.create_unique_constraint("uq_business_events_sequence", "business_events", ["sequence"])


def downgrade() -> None:
    op.drop_constraint("uq_business_events_sequence", "business_events", type_="unique")
    op.drop_column("business_events", "sequence")
