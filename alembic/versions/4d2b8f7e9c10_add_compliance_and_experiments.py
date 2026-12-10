"""add compliance and experiments

Revision ID: 4d2b8f7e9c10
Revises: f3a8b9c2d1e0
Create Date: 2026-04-16 21:45:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "4d2b8f7e9c10"
down_revision = "f3a8b9c2d1e0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "experiments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("flag_code", sa.String(length=128), nullable=False),
        sa.Column("variants", sa.JSON(), nullable=False),
        sa.Column("traffic_percentage", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("allocation_mode", sa.String(length=32), nullable=False, server_default="fixed"),
        sa.Column("significance_level", sa.Float(), nullable=False, server_default="0.05"),
        sa.Column("start_at", sa.DateTime(), nullable=True),
        sa.Column("end_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_experiments_name", "experiments", ["name"], unique=True)
    op.create_index("ix_experiments_flag_code", "experiments", ["flag_code"], unique=False)

    op.create_table(
        "experiment_assignments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("experiment_name", sa.String(length=128), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("variant_name", sa.String(length=128), nullable=False),
        sa.Column("assigned_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("experiment_name", "user_id", name="uq_experiment_assignment"),
    )
    op.create_index("ix_experiment_assignments_experiment_name", "experiment_assignments", ["experiment_name"], unique=False)
    op.create_index("ix_experiment_assignments_user_id", "experiment_assignments", ["user_id"], unique=False)

    op.create_table(
        "experiment_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("experiment_name", sa.String(length=128), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("variant_name", sa.String(length=128), nullable=False),
        sa.Column("event_name", sa.String(length=128), nullable=False),
        sa.Column("value", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_experiment_events_experiment_name", "experiment_events", ["experiment_name"], unique=False)
    op.create_index("ix_experiment_events_user_id", "experiment_events", ["user_id"], unique=False)
    op.create_index("ix_experiment_events_variant_name", "experiment_events", ["variant_name"], unique=False)
    op.create_index("ix_experiment_events_event_name", "experiment_events", ["event_name"], unique=False)

    op.create_table(
        "webhook_queue_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("endpoint_id", sa.String(length=36), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["endpoint_id"], ["webhook_endpoints.id"]),
    )
    op.create_index("ix_webhook_queue_items_endpoint_id", "webhook_queue_items", ["endpoint_id"], unique=False)
    op.create_index("ix_webhook_queue_items_event_type", "webhook_queue_items", ["event_type"], unique=False)
    op.create_index("ix_webhook_queue_items_status", "webhook_queue_items", ["status"], unique=False)
    op.create_index("ix_webhook_queue_items_available_at", "webhook_queue_items", ["available_at"], unique=False)

    op.create_table(
        "audit_stream_targets",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("sink_type", sa.String(length=32), nullable=False, server_default="http"),
        sa.Column("target_url", sa.String(length=2048), nullable=True),
        sa.Column("secret", sa.String(length=255), nullable=True),
        sa.Column("event_types", sa.JSON(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("timeout_ms", sa.Integer(), nullable=False, server_default="5000"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_audit_stream_targets_name", "audit_stream_targets", ["name"], unique=True)

    op.create_table(
        "data_processing_agreements",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("subprocessor_summary", sa.JSON(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
    )
    op.create_index("ix_data_processing_agreements_version", "data_processing_agreements", ["version"], unique=True)

    op.create_table(
        "data_processing_agreement_acceptances",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("dpa_id", sa.String(length=36), nullable=False),
        sa.Column("accepted_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("team_id", sa.String(length=36), nullable=True),
        sa.Column("accepted_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(["accepted_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["dpa_id"], ["data_processing_agreements.id"]),
        sa.ForeignKeyConstraint(["team_id"], ["teams.id"]),
    )
    op.create_index("ix_data_processing_agreement_acceptances_dpa_id", "data_processing_agreement_acceptances", ["dpa_id"], unique=False)
    op.create_index("ix_data_processing_agreement_acceptances_accepted_by_user_id", "data_processing_agreement_acceptances", ["accepted_by_user_id"], unique=False)
    op.create_index("ix_data_processing_agreement_acceptances_team_id", "data_processing_agreement_acceptances", ["team_id"], unique=False)

    op.create_table(
        "compliance_status",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("framework", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="not_certified"),
        sa.Column("operator_acknowledged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("controls", sa.JSON(), nullable=True),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"]),
    )
    op.create_index("ix_compliance_status_framework", "compliance_status", ["framework"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_webhook_queue_items_available_at", table_name="webhook_queue_items")
    op.drop_index("ix_webhook_queue_items_status", table_name="webhook_queue_items")
    op.drop_index("ix_webhook_queue_items_event_type", table_name="webhook_queue_items")
    op.drop_index("ix_webhook_queue_items_endpoint_id", table_name="webhook_queue_items")
    op.drop_table("webhook_queue_items")
    op.drop_index("ix_compliance_status_framework", table_name="compliance_status")
    op.drop_table("compliance_status")
    op.drop_index("ix_data_processing_agreement_acceptances_team_id", table_name="data_processing_agreement_acceptances")
    op.drop_index("ix_data_processing_agreement_acceptances_accepted_by_user_id", table_name="data_processing_agreement_acceptances")
    op.drop_index("ix_data_processing_agreement_acceptances_dpa_id", table_name="data_processing_agreement_acceptances")
    op.drop_table("data_processing_agreement_acceptances")
    op.drop_index("ix_data_processing_agreements_version", table_name="data_processing_agreements")
    op.drop_table("data_processing_agreements")
    op.drop_index("ix_audit_stream_targets_name", table_name="audit_stream_targets")
    op.drop_table("audit_stream_targets")
    op.drop_index("ix_experiment_events_event_name", table_name="experiment_events")
    op.drop_index("ix_experiment_events_variant_name", table_name="experiment_events")
    op.drop_index("ix_experiment_events_user_id", table_name="experiment_events")
    op.drop_index("ix_experiment_events_experiment_name", table_name="experiment_events")
    op.drop_table("experiment_events")
    op.drop_index("ix_experiment_assignments_user_id", table_name="experiment_assignments")
    op.drop_index("ix_experiment_assignments_experiment_name", table_name="experiment_assignments")
    op.drop_table("experiment_assignments")
    op.drop_index("ix_experiments_flag_code", table_name="experiments")
    op.drop_index("ix_experiments_name", table_name="experiments")
    op.drop_table("experiments")
