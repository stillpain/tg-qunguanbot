"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-13
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chat_configs",
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("welcome_enabled", sa.Boolean(), nullable=False),
        sa.Column("welcome_text", sa.Text(), nullable=False),
        sa.Column("banned_words_enabled", sa.Boolean(), nullable=False),
        sa.Column("anti_spam_enabled", sa.Boolean(), nullable=False),
        sa.Column("spam_window_seconds", sa.Integer(), nullable=False),
        sa.Column("spam_max_messages", sa.Integer(), nullable=False),
        sa.Column("repeat_max_messages", sa.Integer(), nullable=False),
        sa.Column("sign_points", sa.Integer(), nullable=False),
        sa.Column("message_points", sa.Integer(), nullable=False),
        sa.Column("message_points_cooldown", sa.Integer(), nullable=False),
        sa.Column("invite_points", sa.Integer(), nullable=False),
        sa.Column("check_channel", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("chat_id"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=True),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("actor_id", sa.BigInteger(), nullable=True),
        sa.Column("target_id", sa.BigInteger(), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_logs_chat_id"), "audit_logs", ["chat_id"], unique=False)
    op.create_table(
        "banned_words",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("pattern", sa.String(length=255), nullable=False),
        sa.Column("match_type", sa.String(length=16), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("mute_minutes", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_banned_words_chat_id"), "banned_words", ["chat_id"], unique=False)
    op.create_table(
        "chat_member_stats",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("message_count", sa.Integer(), nullable=False),
        sa.Column("invite_count", sa.Integer(), nullable=False),
        sa.Column("warning_count", sa.Integer(), nullable=False),
        sa.Column("last_sign_date", sa.String(length=10), nullable=True),
        sa.Column("joined_by_user_id", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chat_id", "user_id", name="uq_stats_chat_user"),
    )
    op.create_index(op.f("ix_chat_member_stats_chat_id"), "chat_member_stats", ["chat_id"], unique=False)
    op.create_index(op.f("ix_chat_member_stats_user_id"), "chat_member_stats", ["user_id"], unique=False)
    op.create_table(
        "invite_links",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("invite_link", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chat_id", "invite_link", name="uq_invite_link"),
    )
    op.create_index(op.f("ix_invite_links_chat_id"), "invite_links", ["chat_id"], unique=False)
    op.create_index(op.f("ix_invite_links_user_id"), "invite_links", ["user_id"], unique=False)
    op.create_table(
        "keyword_replies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("pattern", sa.String(length=255), nullable=False),
        sa.Column("match_type", sa.String(length=16), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=True),
        sa.Column("response_photo", sa.String(length=255), nullable=True),
        sa.Column("buttons", sa.Text(), nullable=True),
        sa.Column("delete_trigger", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_keyword_replies_chat_id"), "keyword_replies", ["chat_id"], unique=False)
    op.create_table(
        "lotteries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("lottery_type", sa.String(length=16), nullable=False),
        sa.Column("keyword", sa.String(length=255), nullable=True),
        sa.Column("prize", sa.String(length=255), nullable=False),
        sa.Column("winners_count", sa.Integer(), nullable=False),
        sa.Column("max_participants", sa.Integer(), nullable=True),
        sa.Column("cost_points", sa.Integer(), nullable=False),
        sa.Column("min_messages", sa.Integer(), nullable=False),
        sa.Column("min_invites", sa.Integer(), nullable=False),
        sa.Column("required_channel", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("draw_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_lotteries_chat_id"), "lotteries", ["chat_id"], unique=False)
    op.create_table(
        "lottery_participants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lottery_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lottery_id"], ["lotteries.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lottery_id", "user_id", name="uq_lottery_user"),
    )
    op.create_index(op.f("ix_lottery_participants_lottery_id"), "lottery_participants", ["lottery_id"], unique=False)
    op.create_index(op.f("ix_lottery_participants_user_id"), "lottery_participants", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_lottery_participants_user_id"), table_name="lottery_participants")
    op.drop_index(op.f("ix_lottery_participants_lottery_id"), table_name="lottery_participants")
    op.drop_table("lottery_participants")
    op.drop_index(op.f("ix_lotteries_chat_id"), table_name="lotteries")
    op.drop_table("lotteries")
    op.drop_index(op.f("ix_keyword_replies_chat_id"), table_name="keyword_replies")
    op.drop_table("keyword_replies")
    op.drop_index(op.f("ix_invite_links_user_id"), table_name="invite_links")
    op.drop_index(op.f("ix_invite_links_chat_id"), table_name="invite_links")
    op.drop_table("invite_links")
    op.drop_index(op.f("ix_chat_member_stats_user_id"), table_name="chat_member_stats")
    op.drop_index(op.f("ix_chat_member_stats_chat_id"), table_name="chat_member_stats")
    op.drop_table("chat_member_stats")
    op.drop_index(op.f("ix_banned_words_chat_id"), table_name="banned_words")
    op.drop_table("banned_words")
    op.drop_index(op.f("ix_audit_logs_chat_id"), table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_table("users")
    op.drop_table("chat_configs")

