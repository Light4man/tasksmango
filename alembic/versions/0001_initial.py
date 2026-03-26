"""Initial schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "achievement_definitions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.UniqueConstraint("code"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("telegram_id", sa.Integer(), nullable=False),
        sa.Column("locale", sa.Enum("RU", "EN", name="locale", native_enum=False), nullable=False),
        sa.Column("timezone", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("telegram_id"),
    )
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=False)

    op.create_table(
        "activities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.Enum("HABIT", "TASK", name="activitykind", native_enum=False), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("track_mode", sa.Enum("BINARY", name="trackmode", native_enum=False), nullable=False, server_default="BINARY"),
        sa.Column("value_count_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_activities_user_id", "activities", ["user_id"], unique=False)

    op.create_table(
        "activity_schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("activity_id", sa.Integer(), nullable=False),
        sa.Column("weekdays_mask", sa.Integer(), nullable=False),
        sa.Column("active_from", sa.Date(), nullable=True),
        sa.Column("active_to", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_activity_schedules_activity_id", "activity_schedules", ["activity_id"], unique=False)

    op.create_table(
        "activity_reminders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("activity_id", sa.Integer(), nullable=False),
        sa.Column("reminder_time", sa.Time(), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("activity_id", "reminder_time", name="uq_activity_reminder_time"),
    )
    op.create_index("ix_activity_reminders_activity_id", "activity_reminders", ["activity_id"], unique=False)

    op.create_table(
        "activity_completions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("activity_id", sa.Integer(), nullable=False),
        sa.Column("completion_date", sa.Date(), nullable=False),
        sa.Column("status", sa.Enum("DONE", "MISSED", name="completionstatus", native_enum=False), nullable=False),
        sa.Column("value_count", sa.Integer(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("activity_id", "completion_date", name="uq_activity_completion_date"),
    )
    op.create_index("ix_activity_completions_activity_id", "activity_completions", ["activity_id"], unique=False)

    op.create_table(
        "user_achievements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("achievement_code", sa.String(length=64), nullable=False),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["achievement_code"], ["achievement_definitions.code"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "achievement_code", name="uq_user_achievement_code"),
    )
    op.create_index("ix_user_achievements_user_id", "user_achievements", ["user_id"], unique=False)

    achievement_definitions = sa.table(
        "achievement_definitions",
        sa.column("code", sa.String),
        sa.column("title", sa.String),
        sa.column("description", sa.String),
    )
    op.bulk_insert(
        achievement_definitions,
        [
            {"code": "first_done", "title": "First step", "description": "Complete your first activity."},
            {"code": "streak_3", "title": "3-day streak", "description": "Complete activities 3 days in a row."},
            {"code": "streak_7", "title": "7-day streak", "description": "Complete activities 7 days in a row."},
            {"code": "streak_30", "title": "30-day streak", "description": "Complete activities 30 days in a row."},
            {"code": "done_10", "title": "10 completions", "description": "Complete activities 10 times."},
            {"code": "done_50", "title": "50 completions", "description": "Complete activities 50 times."},
            {"code": "done_100", "title": "100 completions", "description": "Complete activities 100 times."},
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_user_achievements_user_id", table_name="user_achievements")
    op.drop_table("user_achievements")
    op.drop_index("ix_activity_completions_activity_id", table_name="activity_completions")
    op.drop_table("activity_completions")
    op.drop_index("ix_activity_reminders_activity_id", table_name="activity_reminders")
    op.drop_table("activity_reminders")
    op.drop_index("ix_activity_schedules_activity_id", table_name="activity_schedules")
    op.drop_table("activity_schedules")
    op.drop_index("ix_activities_user_id", table_name="activities")
    op.drop_table("activities")
    op.drop_index("ix_users_telegram_id", table_name="users")
    op.drop_table("users")
    op.drop_table("achievement_definitions")
