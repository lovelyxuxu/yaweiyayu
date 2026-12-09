"""Posts, replies, attachments and shared counter."""

import sqlalchemy as sa
from alembic import op

revision = "0001_forum"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "posts",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("nickname", sa.String(24), nullable=False),
        sa.Column("author_key", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reply_count", sa.Integer(), nullable=False),
    )
    op.create_index("ix_posts_created_at", "posts", ["created_at"])
    op.create_index("ix_posts_active_at", "posts", ["active_at"])
    op.create_table(
        "replies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("post_id", sa.String(32), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("nickname", sa.String(24), nullable=False),
        sa.Column("author_key", sa.String(64), nullable=False),
        sa.Column("anon_number", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_replies_post_id", "replies", ["post_id"])
    op.create_table(
        "attachments",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("post_id", sa.String(32), sa.ForeignKey("posts.id", ondelete="CASCADE")),
        sa.Column("reply_id", sa.Integer(), sa.ForeignKey("replies.id", ondelete="CASCADE")),
        sa.Column("filename", sa.String(180), nullable=False),
        sa.Column("mime_type", sa.String(30), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("(post_id IS NULL) <> (reply_id IS NULL)", name="attachment_has_one_owner"),
    )
    op.create_index("ix_attachments_post_id", "attachments", ["post_id"])
    op.create_index("ix_attachments_reply_id", "attachments", ["reply_id"])
    counters = op.create_table(
        "counters",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kicks", sa.Integer(), nullable=False),
        sa.Column("stomps", sa.Integer(), nullable=False),
    )
    op.bulk_insert(counters, [{"id": 1, "kicks": 0, "stomps": 0}])


def downgrade():
    for table in ("counters", "attachments", "replies", "posts"):
        op.drop_table(table)
