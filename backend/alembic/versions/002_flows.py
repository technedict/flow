"""flows: flows, flow_states, flow_transitions

Revision ID: 002
Revises: 001
Create Date: 2026-04-01
"""
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "flows",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("team_id", sa.String(36), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("is_template", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("canvas_layout", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "flow_states",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("flow_id", sa.String(36), sa.ForeignKey("flows.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("shape", sa.String(50), nullable=False),
        sa.Column("color", sa.String(20), nullable=False),
        sa.Column("position_x", sa.Float, nullable=False),
        sa.Column("position_y", sa.Float, nullable=False),
        sa.Column("is_start", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_end", sa.Boolean, nullable=False, server_default="false"),
    )

    op.create_table(
        "flow_transitions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("flow_id", sa.String(36), sa.ForeignKey("flows.id"), nullable=False),
        sa.Column("from_state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=False),
        sa.Column("to_state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=False),
        sa.Column("label", sa.String(255), nullable=True),
        sa.Column("condition", sa.JSON, nullable=False, server_default="{}"),
    )


def downgrade():
    op.drop_table("flow_transitions")
    op.drop_table("flow_states")
    op.drop_table("flows")
