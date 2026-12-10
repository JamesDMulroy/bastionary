"""Add durable CA-01 alert cursor and source grouping state."""
# covers: BAS-037
from alembic import op
import sqlalchemy as sa

revision = "f301a01a2026"
down_revision = "e205a05a2026"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # covers: BAS-037
    op.create_table(
        "security_alert_cursor",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("start_event_id", sa.BigInteger(), nullable=False),
        sa.Column("last_event_id", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_security_alert_cursor_singleton"),
    )
    op.create_table(
        "security_alert_groups",
        sa.Column("group_key", sa.String(length=64), primary_key=True, nullable=False),
        sa.Column("last_alert_event_time_utc", sa.Text(), nullable=True),
    )
    bind = op.get_bind()
    current_max = bind.execute(sa.text("SELECT coalesce(max(id), 0) FROM security_audit_log")).scalar_one()
    bind.execute(sa.text(
        "INSERT INTO security_alert_cursor (id, start_event_id, last_event_id) VALUES (1, :event_id, :event_id)"
    ), {"event_id": current_max})


def downgrade() -> None:
    # covers: BAS-037
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        bind.execute(sa.text("LOCK TABLE security_alert_cursor IN ACCESS EXCLUSIVE MODE"))
        bind.execute(sa.text("LOCK TABLE security_alert_groups IN ACCESS EXCLUSIVE MODE"))
        bind.execute(sa.text("LOCK TABLE mail_delivery_jobs IN SHARE MODE"))
    cursor = bind.execute(sa.text(
        "SELECT start_event_id, last_event_id FROM security_alert_cursor WHERE id = 1"
    )).first()
    groups = bind.execute(sa.text("SELECT count(*) FROM security_alert_groups")).scalar_one()
    jobs = bind.execute(sa.text(
        "SELECT count(*) FROM mail_delivery_jobs WHERE kind IN ('security_privileged_signin', 'security_repeated_denial')"
    )).scalar_one()
    if cursor is None or cursor.start_event_id != cursor.last_event_id or groups or jobs:
        raise RuntimeError("security_alert_history_not_empty")
    op.drop_table("security_alert_groups")
    op.drop_table("security_alert_cursor")
