"""Create durable mail delivery queue and privacy-safe attempt ledger."""
# covers: BAS-035
from alembic import op
import sqlalchemy as sa

revision = "e205a05a2026"
down_revision = "d103a03a2026"
branch_labels = None
depends_on = None


# covers: BAS-035
def upgrade() -> None:
    """Create only the queue and attempt ledger tables and their indexes."""
    op.create_table(
        "mail_delivery_jobs",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("idempotency_key", sa.Text(), nullable=False),
        sa.Column("created_at_utc", sa.Text(), nullable=False),
        sa.Column("next_attempt_at_utc", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("reason_code", sa.Text(), nullable=True),
        sa.Column("provider_message_id", sa.Text(), nullable=True),
        sa.UniqueConstraint("idempotency_key", name="uq_mail_delivery_jobs_idempotency_key"),
    )
    op.create_index("ix_mail_delivery_jobs_status_next_created", "mail_delivery_jobs",
                    ["status", "next_attempt_at_utc", "created_at_utc"])
    op.create_table(
        "mail_delivery_attempts",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("job_id", sa.String(length=36), nullable=False),
        sa.Column("started_at_utc", sa.Text(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("idempotency_key", sa.Text(), nullable=False),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("reason_code", sa.Text(), nullable=True),
        sa.Column("provider_message_id", sa.Text(), nullable=True),
    )
    op.create_index("ix_mail_delivery_attempts_job_id", "mail_delivery_attempts", ["job_id"])
    op.create_index("ix_mail_delivery_attempts_job_started", "mail_delivery_attempts", ["job_id", "started_at_utc"])


# covers: BAS-035
def downgrade() -> None:
    """Refuse destructive rollback while either history table contains rows."""
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        bind.execute(sa.text("LOCK TABLE mail_delivery_jobs IN ACCESS EXCLUSIVE MODE"))
        bind.execute(sa.text("LOCK TABLE mail_delivery_attempts IN ACCESS EXCLUSIVE MODE"))
    jobs = bind.execute(sa.text("SELECT count(*) FROM mail_delivery_jobs")).scalar_one()
    attempts = bind.execute(sa.text("SELECT count(*) FROM mail_delivery_attempts")).scalar_one()
    if jobs or attempts:
        raise RuntimeError("mail_delivery_history_not_empty")
    op.drop_index("ix_mail_delivery_attempts_job_started", table_name="mail_delivery_attempts")
    op.drop_index("ix_mail_delivery_attempts_job_id", table_name="mail_delivery_attempts")
    op.drop_table("mail_delivery_attempts")
    op.drop_index("ix_mail_delivery_jobs_status_next_created", table_name="mail_delivery_jobs")
    op.drop_table("mail_delivery_jobs")
