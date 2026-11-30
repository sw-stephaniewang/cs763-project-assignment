# Stack: Python, FastAPI, Pydantic
# Tool: GitHub Copilot Agent mode
# Prompt summary: Update the request and response schemas for secured posts,
# comments, and moderation while preserving the existing API behavior.
# Estimated AI contribution: 80%
# Human verification: I ran the integration suite covering post and comment
# requests, visibility, and moderation responses. All 12 tests passed.


from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


PostCategory = Literal["Academic Announcements", "Project Update Blogs"]
ScopeType = Literal["project", "course", "research_lab"]
ModerationState = Literal["active", "reported", "hidden_by_moderator"]
FacultyModerationState = Literal["active", "hidden_by_moderator"]


class DiscussionPostInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: PostCategory = "Project Update Blogs"
    scope_type: ScopeType = "project"
    scope_id: UUID | None = None
    project_id: UUID | None = None
    author_handle: str | None = Field(default=None, min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1, max_length=50000)
    tags: list[str] = Field(min_length=1, max_length=20)

    @field_validator("author_handle")
    @classmethod
    def reject_blank_handle(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("author_handle must not be blank")
        return value.strip() if value is not None else None

    @field_validator("title", "body")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank")
        return value

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, values: list[str]) -> list[str]:
        if any(not tag.strip() or len(tag) > 50 for tag in values):
            raise ValueError("tags must contain 1-50 non-blank characters")
        return [tag.strip() for tag in values]

    @model_validator(mode="after")
    def validate_scope(self) -> "DiscussionPostInput":
        if self.scope_type == "project":
            if self.scope_id is None:
                self.scope_id = self.project_id
            if self.scope_id is None:
                raise ValueError("scope_id is required for project-scoped posts")
            if self.project_id is None:
                self.project_id = self.scope_id
            elif self.project_id != self.scope_id:
                raise ValueError("project_id must match scope_id for project posts")
        else:
            if self.scope_id is None:
                raise ValueError("scope_id is required")
            if self.project_id is not None:
                raise ValueError("project_id is only valid for project-scoped posts")
        return self


class DiscussionPostCreate(DiscussionPostInput):
    pass


class DiscussionPostUpdate(DiscussionPostInput):
    pass


class DiscussionPostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    post_id: UUID
    category: PostCategory
    scope_type: ScopeType
    scope_id: UUID
    project_id: UUID | None
    author_handle: str | None
    moderation_note: str | None = None
    moderation_state: ModerationState
    title: str
    body: str
    tags: list[str]
    created_at: datetime


class DiscussionCommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)
    author_handle: str = Field(min_length=1, max_length=100)
    parent_comment_id: UUID | None = None

    @model_validator(mode="after")
    def normalize_text(self) -> "DiscussionCommentCreate":
        self.message = self.message.strip()
        self.author_handle = self.author_handle.strip()
        if not self.message:
            raise ValueError("message must not be blank")
        if not self.author_handle:
            raise ValueError("author_handle must not be blank")
        return self


class DiscussionCommentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def normalize_message(self) -> "DiscussionCommentUpdate":
        self.message = self.message.strip()
        if not self.message:
            raise ValueError("message must not be blank")
        return self


class DiscussionCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    comment_id: UUID
    post_id: UUID
    parent_comment_id: UUID | None
    author_handle: str
    moderation_note: str | None = None
    message: str
    moderation_state: ModerationState
    created_at: datetime
    updated_at: datetime


class ModerationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    moderation_state: FacultyModerationState
    moderation_note: str | None = Field(default=None, max_length=2000)

    @field_validator("moderation_note")
    @classmethod
    def validate_moderation_note(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("moderation_note must not be blank")
        return value.strip() if value is not None else None


class ModerationStatusResponse(BaseModel):
    moderation_state: ModerationState
