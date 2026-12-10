"""Create immutable security audit chain storage."""
# covers: BAS-033
from alembic import op
import sqlalchemy as sa

revision = "d103a03a2026"
down_revision = "c4e9a17b8d33"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # covers: BAS-033
    dialect = op.get_bind().dialect.name
    ident = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
    op.create_table(
        "security_audit_log",
        sa.Column("id", ident, primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.String(36), nullable=False, unique=True),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("event_kind", sa.Text(), nullable=False),
        sa.Column("event_time_utc", sa.Text(), nullable=False),
        sa.Column("actor_user_id", sa.String(36)), sa.Column("subject_user_id", sa.String(36)),
        sa.Column("scope_id", sa.Text(), nullable=False), sa.Column("capability", sa.Text()),
        sa.Column("before", sa.JSON()), sa.Column("after", sa.JSON()), sa.Column("reason_code", sa.Text()),
        sa.Column("source_ip", sa.Text()), sa.Column("user_agent", sa.Text()),
        sa.Column("http_method", sa.Text()), sa.Column("route_template", sa.Text()),
        sa.Column("http_status", sa.Integer()), sa.Column("prev_hash", sa.String(64), nullable=False),
        sa.Column("integrity_hash", sa.String(64), nullable=False),
    )
    for name, column in (("request_id", "request_id"), ("event_kind", "event_kind"),
                         ("actor_user_id", "actor_user_id"), ("subject_user_id", "subject_user_id")):
        op.create_index("ix_security_audit_log_" + name, "security_audit_log", [column])
    op.create_table("security_audit_head",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("last_id", sa.BigInteger()), sa.Column("last_hash", sa.String(64), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_security_audit_head_singleton"))
    op.execute("INSERT INTO security_audit_head (id, last_id, last_hash) VALUES (1, NULL, 'GENESIS')")
    if dialect == "sqlite":
        op.execute("CREATE TRIGGER security_audit_no_update BEFORE UPDATE ON security_audit_log BEGIN SELECT RAISE(ABORT, 'security audit entries are immutable'); END")
        op.execute("CREATE TRIGGER security_audit_no_delete BEFORE DELETE ON security_audit_log BEGIN SELECT RAISE(ABORT, 'security audit entries are immutable'); END")
    elif dialect == "postgresql":
        op.execute("CREATE FUNCTION security_audit_reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'security audit entries are immutable'; END; $$")
        op.execute("CREATE TRIGGER security_audit_no_update_delete BEFORE UPDATE OR DELETE ON security_audit_log FOR EACH ROW EXECUTE FUNCTION security_audit_reject_mutation()")
        op.execute("CREATE TRIGGER security_audit_no_truncate BEFORE TRUNCATE ON security_audit_log FOR EACH STATEMENT EXECUTE FUNCTION security_audit_reject_mutation()")


def downgrade() -> None:
    # covers: BAS-033
    bind = op.get_bind()
    dialect = bind.dialect.name
    if dialect == "postgresql":
        op.execute("LOCK TABLE security_audit_head IN ACCESS EXCLUSIVE MODE")
        op.execute("LOCK TABLE security_audit_log IN ACCESS EXCLUSIVE MODE")
    else:
        op.execute("UPDATE security_audit_head SET last_hash = last_hash WHERE id = 1")
    if bind.execute(sa.text("SELECT 1 FROM security_audit_log LIMIT 1")).first():
        raise RuntimeError("security audit history is nonempty; refusing destructive downgrade")
    if dialect == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS security_audit_no_update_delete ON security_audit_log")
        op.execute("DROP TRIGGER IF EXISTS security_audit_no_truncate ON security_audit_log")
        op.execute("DROP FUNCTION IF EXISTS security_audit_reject_mutation()")
    elif dialect == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS security_audit_no_update")
        op.execute("DROP TRIGGER IF EXISTS security_audit_no_delete")
    op.drop_table("security_audit_head")
    op.drop_table("security_audit_log")
