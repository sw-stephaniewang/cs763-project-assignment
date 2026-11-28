# Stack: Python, FastAPI, SQLAlchemy, PostgreSQL
# Tool: GitHub Copilot Agent mode
# Prompt summary: Secure the discussion board API while preserving its features.
# Estimated AI contribution: 90%
# Human verification: Pending integration tests.

from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from sqlalchemy import Text, and_, cast, func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db, initialize_database
from app.models import (
    DiscussionComment,
    DiscussionPost,
    ProjectCourseAssociation,
    ProjectLabAssociation,
    SecurityAuditEvent,
)
from app.schemas import (
    DiscussionCommentCreate,
    DiscussionCommentResponse,
    DiscussionCommentUpdate,
    DiscussionPostCreate,
    DiscussionPostResponse,
    DiscussionPostUpdate,
    ModerationStatusResponse,
    ModerationUpdate,
    PostCategory,
)
from app.security import (
    Actor,
    CurrentActor,
    can_read_moderation_note,
    decrypt_moderation_note,
    encrypt_moderation_note,
    require_moderator,
    scope_member,
    validate_security_config,
)


SCOPE_TYPE_BY_URL = {
    "projects": "project",
    "courses": "course",
    "labs": "research_lab",
}
MAX_PAGE_SIZE = 100
MAX_EXPORT_COMMENTS = 500
MAX_EXPORT_BYTES = 256 * 1024
MAX_COMMENT_DEPTH = 50


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_security_config()
    initialize_database()
    yield


app = FastAPI(title="Research Blog & Project Discussion Board", lifespan=lifespan)
DatabaseSession = Annotated[Session, Depends(get_db)]


def audit_event(
    db: Session,
    actor: Actor,
    action: str,
    target_type: str,
    target_id: UUID,
    **details: str | None,
) -> None:
    db.add(
        SecurityAuditEvent(
            actor_sub=actor.sub,
            action=action,
            target_type=target_type,
            target_id=target_id,
            outcome="success",
            details=details,
        )
    )


def can_view_hidden(actor: Actor, author_sub: str) -> bool:
    return actor.is_moderator or actor.sub == author_sub


def post_response(post: DiscussionPost, actor: Actor) -> DiscussionPostResponse:
    response = DiscussionPostResponse.model_validate(post)
    if can_read_moderation_note(actor, post.scope_type, post.scope_id):
        response.moderation_note = decrypt_moderation_note(
            post.moderation_note_ciphertext
        )
    return response


def comment_response(
    comment: DiscussionComment,
    actor: Actor,
    db: Session,
) -> DiscussionCommentResponse:
    response = DiscussionCommentResponse.model_validate(comment)
    post = db.get(DiscussionPost, comment.post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discussion post not found",
        )
    if can_read_moderation_note(actor, post.scope_type, post.scope_id):
        response.moderation_note = decrypt_moderation_note(
            comment.moderation_note_ciphertext
        )
    return response


def get_post_or_404(post_id: UUID, db: Session) -> DiscussionPost:
    post = db.get(DiscussionPost, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discussion post not found",
        )
    return post


def get_visible_post(post_id: UUID, db: Session, actor: Actor) -> DiscussionPost:
    post = get_post_or_404(post_id, db)
    if post.moderation_state == "hidden_by_moderator" and not can_view_hidden(
        actor, post.author_sub
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discussion post not found",
        )
    return post


def require_owner_or_admin(actor: Actor, owner_sub: str) -> None:
    if actor.sub != owner_sub and not actor.is_admin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discussion record not found",
        )


def is_comment_visible(
    comment: DiscussionComment,
    db: Session,
    actor: Actor,
) -> bool:
    current: DiscussionComment | None = comment
    for depth in range(MAX_COMMENT_DEPTH + 1):
        if current is None:
            return True
        if current.moderation_state == "hidden_by_moderator" and not can_view_hidden(
            actor, current.author_sub
        ):
            return False
        if current.parent_comment_id is None:
            break
        current = db.get(DiscussionComment, current.parent_comment_id)
        if current is None or current.post_id != comment.post_id:
            return False
        if depth == MAX_COMMENT_DEPTH:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Comment nesting exceeds the 50-level limit",
            )
    return True


def has_hidden_ancestor(comment: DiscussionComment, db: Session) -> bool:
    current: DiscussionComment | None = comment
    for depth in range(MAX_COMMENT_DEPTH + 1):
        if current is None:
            return False
        if current.moderation_state == "hidden_by_moderator":
            return True
        if current.parent_comment_id is None:
            return False
        current = db.get(DiscussionComment, current.parent_comment_id)
        if current is None or current.post_id != comment.post_id:
            return False
        if depth == MAX_COMMENT_DEPTH:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Comment nesting exceeds the 50-level limit",
            )
    return False


def get_comment_for_post(
    post_id: UUID,
    comment_id: UUID,
    db: Session,
    actor: Actor,
) -> DiscussionComment:
    get_visible_post(post_id, db, actor)
    comment = db.get(DiscussionComment, comment_id)
    if (
        comment is None
        or comment.post_id != post_id
        or not is_comment_visible(comment, db, actor)
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discussion comment not found",
        )
    return comment


def get_comment_for_moderation(
    post_id: UUID,
    comment_id: UUID,
    db: Session,
) -> DiscussionComment:
    get_post_or_404(post_id, db)
    comment = db.get(DiscussionComment, comment_id)
    if comment is None or comment.post_id != post_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discussion comment not found",
        )
    return comment


def require_scope_moderator(
    actor: Actor,
    scope_type: str,
    scope_id: UUID,
) -> None:
    require_moderator(actor)
    if not actor.is_admin and not scope_member(actor, scope_type, scope_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faculty instructor is not assigned to this course or lab",
        )


@app.post(
    "/api/v1/discussions/posts",
    response_model=DiscussionPostResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_discussion_post(
    post: DiscussionPostCreate,
    db: DatabaseSession,
    actor: CurrentActor,
) -> DiscussionPostResponse:
    if post.category == "Academic Announcements":
        require_moderator(actor)
    saved_post = DiscussionPost(
        category=post.category,
        scope_type=post.scope_type,
        scope_id=post.scope_id,
        project_id=post.project_id,
        author_handle=post.author_handle,
        author_sub=actor.sub,
        title=post.title,
        body=post.body,
        tags=post.tags,
    )
    db.add(saved_post)
    db.commit()
    db.refresh(saved_post)
    return post_response(saved_post, actor)


@app.get(
    "/api/v1/discussions/posts/{post_id}",
    response_model=DiscussionPostResponse,
)
def get_discussion_post(
    post_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
) -> DiscussionPostResponse:
    return post_response(get_visible_post(post_id, db, actor), actor)


@app.get(
    "/api/v1/discussions/posts",
    response_model=list[DiscussionPostResponse],
)
def list_discussion_posts(
    db: DatabaseSession,
    actor: CurrentActor,
    keyword: str | None = Query(default=None, min_length=1, max_length=100),
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    author_handle: str | None = Query(default=None, min_length=1, max_length=100),
    project_id: UUID | None = None,
    course_id: UUID | None = None,
    lab_id: UUID | None = None,
    category: PostCategory | None = None,
    limit: int = Query(default=50, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0, le=10000),
) -> list[DiscussionPostResponse]:
    if created_after is not None and created_after.utcoffset() is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="created_after must include a timezone",
        )
    if created_before is not None and created_before.utcoffset() is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="created_before must include a timezone",
        )
    if (
        created_after is not None
        and created_before is not None
        and created_after > created_before
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="created_after must not be later than created_before",
        )

    statement = select(DiscussionPost)
    if not actor.is_moderator:
        statement = statement.where(
            or_(
                DiscussionPost.moderation_state != "hidden_by_moderator",
                DiscussionPost.author_sub == actor.sub,
            )
        )
    if keyword is not None:
        statement = statement.where(
            or_(
                func.lower(DiscussionPost.body).contains(
                    keyword.lower(),
                    autoescape=True,
                ),
                func.lower(DiscussionPost.title).contains(
                    keyword.lower(),
                    autoescape=True,
                ),
                func.lower(cast(DiscussionPost.tags, Text)).contains(
                    keyword.lower(),
                    autoescape=True,
                ),
                func.lower(DiscussionPost.author_handle).contains(
                    keyword.lower(),
                    autoescape=True,
                ),
            )
        )
    if created_after is not None:
        statement = statement.where(DiscussionPost.created_at >= created_after)
    if created_before is not None:
        statement = statement.where(DiscussionPost.created_at <= created_before)
    if author_handle is not None:
        statement = statement.where(DiscussionPost.author_handle == author_handle)
    if project_id is not None:
        statement = statement.where(
            DiscussionPost.scope_type == "project",
            DiscussionPost.scope_id == project_id,
        )
    if course_id is not None:
        statement = statement.where(
            DiscussionPost.scope_type == "course",
            DiscussionPost.scope_id == course_id,
        )
    if lab_id is not None:
        statement = statement.where(
            DiscussionPost.scope_type == "research_lab",
            DiscussionPost.scope_id == lab_id,
        )
    if category is not None:
        statement = statement.where(DiscussionPost.category == category)

    posts = db.scalars(
        statement.order_by(
            DiscussionPost.created_at.desc(),
            DiscussionPost.post_id,
        )
        .limit(limit)
        .offset(offset)
    )
    return [post_response(post, actor) for post in posts]


@app.put(
    "/api/v1/discussions/posts/{post_id}",
    response_model=DiscussionPostResponse,
)
def update_discussion_post(
    post_id: UUID,
    post_update: DiscussionPostUpdate,
    db: DatabaseSession,
    actor: CurrentActor,
) -> DiscussionPostResponse:
    post = get_post_or_404(post_id, db)
    require_owner_or_admin(actor, post.author_sub)
    if post_update.category == "Academic Announcements":
        require_moderator(actor)

    post.category = post_update.category
    post.scope_type = post_update.scope_type
    post.scope_id = post_update.scope_id
    post.project_id = post_update.project_id
    post.author_handle = post_update.author_handle
    post.title = post_update.title
    post.body = post_update.body
    post.tags = post_update.tags
    audit_event(db, actor, "update", "post", post.post_id)
    db.commit()
    db.refresh(post)
    return post_response(post, actor)


@app.delete(
    "/api/v1/discussions/posts/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_discussion_post(
    post_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
) -> None:
    post = get_post_or_404(post_id, db)
    require_owner_or_admin(actor, post.author_sub)
    audit_event(db, actor, "delete", "post", post.post_id)
    db.delete(post)
    db.commit()


@app.post(
    "/api/v1/discussions/posts/{post_id}/comments",
    response_model=DiscussionCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_discussion_comment(
    post_id: UUID,
    comment: DiscussionCommentCreate,
    db: DatabaseSession,
    actor: CurrentActor,
) -> DiscussionCommentResponse:
    get_visible_post(post_id, db, actor)
    if comment.parent_comment_id is not None:
        parent = db.get(DiscussionComment, comment.parent_comment_id)
        if (
            parent is None
            or parent.post_id != post_id
            or not is_comment_visible(parent, db, actor)
            or has_hidden_ancestor(parent, db)
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent comment not found for this post",
            )

    saved_comment = DiscussionComment(
        post_id=post_id,
        parent_comment_id=comment.parent_comment_id,
        author_handle=comment.author_handle,
        author_sub=actor.sub,
        message=comment.message,
    )
    db.add(saved_comment)
    db.commit()
    db.refresh(saved_comment)
    return comment_response(saved_comment, actor, db)


@app.get(
    "/api/v1/discussions/posts/{post_id}/comments",
    response_model=list[DiscussionCommentResponse],
)
def list_discussion_comments(
    post_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
    keyword: str | None = Query(default=None, min_length=1, max_length=100),
    author_handle: str | None = Query(default=None, min_length=1, max_length=100),
    format: str = Query(default="json", pattern="^(json|text)$"),
    limit: int | None = Query(default=None, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0, le=10000),
) -> list[DiscussionCommentResponse] | Response:
    get_visible_post(post_id, db, actor)
    if format == "text" and (
        keyword is not None
        or author_handle is not None
        or limit is not None
        or offset != 0
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Text download includes the full thread and cannot be filtered",
        )

    statement = select(DiscussionComment).where(
        DiscussionComment.post_id == post_id
    )
    if format == "json" and keyword is not None:
        statement = statement.where(
            or_(
                func.lower(DiscussionComment.message).contains(
                    keyword.lower(),
                    autoescape=True,
                ),
                func.lower(DiscussionComment.author_handle).contains(
                    keyword.lower(),
                    autoescape=True,
                ),
            )
        )
    if format == "json" and author_handle is not None:
        statement = statement.where(DiscussionComment.author_handle == author_handle)

    if format == "text":
        comments = list(
            db.scalars(
                statement.order_by(
                    DiscussionComment.created_at.asc(),
                    DiscussionComment.comment_id.asc(),
                ).limit(MAX_EXPORT_COMMENTS + 1)
            )
        )
        if len(comments) > MAX_EXPORT_COMMENTS:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Comment export exceeds the 500-comment limit",
            )
    else:
        comments = list(
            db.scalars(
                statement.order_by(
                    DiscussionComment.created_at.asc(),
                    DiscussionComment.comment_id.asc(),
                )
                .limit(limit or 50)
                .offset(offset)
            )
        )

    visible_comments = [
        comment
        for comment in comments
        if is_comment_visible(comment, db, actor)
    ]
    if format == "json":
        return [
            comment_response(comment, actor, db) for comment in visible_comments
        ]

    children: dict[UUID | None, list[DiscussionComment]] = {}
    for comment in visible_comments:
        children.setdefault(comment.parent_comment_id, []).append(comment)

    lines = [f"Comment thread for post {post_id}"]
    stack = [(comment, 0) for comment in reversed(children.get(None, []))]
    while stack:
        comment, depth = stack.pop()
        indent = "  " * depth
        timestamp = comment.created_at.isoformat()
        lines.append(f"{indent}{comment.author_handle} ({timestamp}):")
        lines.extend(f"{indent}  {line}" for line in comment.message.splitlines())
        stack.extend(
            (child, depth + 1)
            for child in reversed(children.get(comment.comment_id, []))
        )
    content = "\n\n".join(lines) + "\n"
    if len(content.encode("utf-8")) > MAX_EXPORT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Comment export exceeds the 256 KiB size limit",
        )
    return Response(
        content=content,
        media_type="text/plain",
        headers={
            "Content-Disposition": (
                f'attachment; filename="post-{post_id}-comments.txt"'
            )
        },
    )


@app.get(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}",
    response_model=DiscussionCommentResponse,
)
def get_discussion_comment(
    post_id: UUID,
    comment_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
) -> DiscussionCommentResponse:
    return comment_response(
        get_comment_for_post(post_id, comment_id, db, actor),
        actor,
        db,
    )


@app.put(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}",
    response_model=DiscussionCommentResponse,
)
def update_discussion_comment(
    post_id: UUID,
    comment_id: UUID,
    comment_update: DiscussionCommentUpdate,
    db: DatabaseSession,
    actor: CurrentActor,
) -> DiscussionCommentResponse:
    comment = get_comment_for_post(post_id, comment_id, db, actor)
    require_owner_or_admin(actor, comment.author_sub)
    comment.message = comment_update.message
    audit_event(db, actor, "update", "comment", comment.comment_id)
    db.commit()
    db.refresh(comment)
    return comment_response(comment, actor, db)


@app.delete(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_discussion_comment(
    post_id: UUID,
    comment_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
) -> None:
    comment = get_comment_for_post(post_id, comment_id, db, actor)
    require_owner_or_admin(actor, comment.author_sub)
    has_replies = db.scalar(
        select(DiscussionComment.comment_id)
        .where(DiscussionComment.parent_comment_id == comment_id)
        .limit(1)
    )
    if has_replies is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Discussion comment has replies and cannot be deleted",
        )
    audit_event(db, actor, "delete", "comment", comment.comment_id)
    db.delete(comment)
    db.commit()


@app.post(
    "/api/v1/discussions/posts/{post_id}/report",
    response_model=ModerationStatusResponse,
)
def report_discussion_post(
    post_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
) -> ModerationStatusResponse:
    require_moderator(actor)
    post = get_visible_post(post_id, db, actor)
    if post.moderation_state == "active":
        previous_state = post.moderation_state
        post.moderation_state = "reported"
        audit_event(
            db,
            actor,
            "report",
            "post",
            post.post_id,
            previous_status=previous_state,
            new_status=post.moderation_state,
        )
        db.commit()
        db.refresh(post)
    return ModerationStatusResponse(moderation_state=post.moderation_state)


@app.post(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}/report",
    response_model=ModerationStatusResponse,
)
def report_discussion_comment(
    post_id: UUID,
    comment_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
) -> ModerationStatusResponse:
    require_moderator(actor)
    comment = get_comment_for_post(post_id, comment_id, db, actor)
    if comment.moderation_state == "active":
        previous_state = comment.moderation_state
        comment.moderation_state = "reported"
        audit_event(
            db,
            actor,
            "report",
            "comment",
            comment.comment_id,
            previous_status=previous_state,
            new_status=comment.moderation_state,
        )
        db.commit()
        db.refresh(comment)
    return ModerationStatusResponse(moderation_state=comment.moderation_state)


@app.put(
    "/api/v1/discussions/moderation/posts/{post_id}",
    response_model=ModerationStatusResponse,
)
def moderate_discussion_post(
    post_id: UUID,
    moderation_update: ModerationUpdate,
    db: DatabaseSession,
    actor: CurrentActor,
) -> ModerationStatusResponse:
    require_moderator(actor)
    post = get_post_or_404(post_id, db)
    require_scope_moderator(actor, post.scope_type, post.scope_id)
    previous_state = post.moderation_state
    post.moderation_state = moderation_update.moderation_state
    post.moderation_actor_sub = actor.sub
    if moderation_update.moderation_note is not None:
        post.moderation_note_ciphertext = encrypt_moderation_note(
            moderation_update.moderation_note
        )
    audit_event(
        db,
        actor,
        "moderate",
        "post",
        post.post_id,
        previous_status=previous_state,
        new_status=post.moderation_state,
    )
    db.commit()
    db.refresh(post)
    return ModerationStatusResponse(moderation_state=post.moderation_state)


@app.put(
    "/api/v1/discussions/moderation/posts/{post_id}/comments/{comment_id}",
    response_model=ModerationStatusResponse,
)
def moderate_discussion_comment(
    post_id: UUID,
    comment_id: UUID,
    moderation_update: ModerationUpdate,
    db: DatabaseSession,
    actor: CurrentActor,
) -> ModerationStatusResponse:
    require_moderator(actor)
    post = get_post_or_404(post_id, db)
    comment = get_comment_for_moderation(post_id, comment_id, db)
    require_scope_moderator(actor, post.scope_type, post.scope_id)
    previous_state = comment.moderation_state
    comment.moderation_state = moderation_update.moderation_state
    comment.moderation_actor_sub = actor.sub
    if moderation_update.moderation_note is not None:
        comment.moderation_note_ciphertext = encrypt_moderation_note(
            moderation_update.moderation_note
        )
    audit_event(
        db,
        actor,
        "moderate",
        "comment",
        comment.comment_id,
        previous_status=previous_state,
        new_status=comment.moderation_state,
    )
    db.commit()
    db.refresh(comment)
    return ModerationStatusResponse(moderation_state=comment.moderation_state)


@app.get(
    "/api/v1/discussions/scopes/{scope_type}/{scope_id}/timeline",
    response_model=list[DiscussionPostResponse],
)
def get_scope_timeline(
    scope_type: str,
    scope_id: UUID,
    db: DatabaseSession,
    actor: CurrentActor,
) -> list[DiscussionPostResponse]:
    normalized_scope_type = SCOPE_TYPE_BY_URL.get(scope_type)
    if normalized_scope_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discussion scope not found",
        )
    matching_scopes = [
        and_(
            DiscussionPost.scope_type == normalized_scope_type,
            DiscussionPost.scope_id == scope_id,
        )
    ]
    if normalized_scope_type == "course":
        project_ids = select(ProjectCourseAssociation.project_id).where(
            ProjectCourseAssociation.course_id == scope_id
        )
        matching_scopes.append(
            and_(
                DiscussionPost.scope_type == "project",
                DiscussionPost.scope_id.in_(project_ids),
            )
        )
    elif normalized_scope_type == "research_lab":
        project_ids = select(ProjectLabAssociation.project_id).where(
            ProjectLabAssociation.lab_id == scope_id
        )
        matching_scopes.append(
            and_(
                DiscussionPost.scope_type == "project",
                DiscussionPost.scope_id.in_(project_ids),
            )
        )

    statement = select(DiscussionPost).where(or_(*matching_scopes))
    if not actor.is_moderator:
        statement = statement.where(
            or_(
                DiscussionPost.moderation_state != "hidden_by_moderator",
                DiscussionPost.author_sub == actor.sub,
            )
        )
    posts = db.scalars(
        statement.order_by(
            DiscussionPost.created_at.asc(),
            DiscussionPost.post_id.asc(),
        )
    )
    return [post_response(post, actor) for post in posts]
