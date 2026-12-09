from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    body: Mapped[str] = mapped_column(Text)
    nickname: Mapped[str] = mapped_column(String(24))
    author_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    reply_count: Mapped[int] = mapped_column(default=0)
    attachments: Mapped[list["Attachment"]] = relationship(order_by="Attachment.position")


class Reply(Base):
    __tablename__ = "replies"

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[str] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    body: Mapped[str] = mapped_column(Text)
    nickname: Mapped[str] = mapped_column(String(24))
    author_key: Mapped[str] = mapped_column(String(64))
    anon_number: Mapped[int] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    attachments: Mapped[list["Attachment"]] = relationship(order_by="Attachment.position")


class Attachment(Base):
    __tablename__ = "attachments"
    __table_args__ = (CheckConstraint("(post_id IS NULL) <> (reply_id IS NULL)", name="attachment_has_one_owner"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    post_id: Mapped[str | None] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    reply_id: Mapped[int | None] = mapped_column(ForeignKey("replies.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(180))
    mime_type: Mapped[str] = mapped_column(String(30))
    position: Mapped[int] = mapped_column()


class Counter(Base):
    __tablename__ = "counters"

    id: Mapped[int] = mapped_column(primary_key=True)
    kicks: Mapped[int] = mapped_column(default=0)
    stomps: Mapped[int] = mapped_column(default=0)
