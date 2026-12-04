# Stack: Python, SQLAlchemy, PostgreSQL
# Tool: GitHub Copilot Agent mode
# Prompt summary: Update the post and comment models for verified ownership,
# moderation state, encrypted notes, and security audit events.
# Estimated AI contribution: 80%
# Human verification: I reviewed the model fields and ran the integration suite
# covering ownership, moderation, and audit events. All 12 tests passed.


from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class DiscussionPost(Base):
    __tablename__ = "discussion_posts"

    post_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Project Update Blogs",
    )
    scope_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="project",
    )
    scope_id: Mapped[UUID] = mapped_column(Uuid, nullable=False, index=True)
    author_handle: Mapped[str | None] = mapped_column(String(100), nullable=True)
    author_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    moderation_state: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        server_default="active",
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    moderation_note_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    moderation_actor_sub: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class DiscussionComment(Base):
    __tablename__ = "discussion_comments"

    comment_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    post_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("discussion_posts.post_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_comment_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("discussion_comments.comment_id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    author_handle: Mapped[str] = mapped_column(String(100), nullable=False)
    author_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    moderation_state: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        server_default="active",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    moderation_note_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    moderation_actor_sub: Mapped[str | None] = mapped_column(String(255), nullable=True)


class SecurityAuditEvent(Base):
    __tablename__ = "security_audit_events"

    event_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    actor_sub: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_id: Mapped[UUID] = mapped_column(Uuid, nullable=False, index=True)
    outcome: Mapped[str] = mapped_column(String(30), nullable=False)
    details: Mapped[dict[str, str | None]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class ProjectCourseAssociation(Base):
    __tablename__ = "project_course_associations"

    project_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    course_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, index=True)


class ProjectLabAssociation(Base):
    __tablename__ = "project_lab_associations"

    project_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    lab_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, index=True)
