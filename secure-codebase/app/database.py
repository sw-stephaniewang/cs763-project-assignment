# Stack: Python, SQLAlchemy, psycopg, PostgreSQL
# Tool: GitHub Copilot Agent mode
# Prompt summary: Configure PostgreSQL explicitly and initialize the schema.
# Estimated AI contribution: 90%
# Human verification: I reviewed the required DATABASE_URL configuration and ran the integration suite against PostgreSQL. All 12 tests passed.

import os
from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL must be set explicitly")


class Base(DeclarativeBase):
    pass


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE discussion_posts "
                "ALTER COLUMN project_id DROP NOT NULL, "
                "ADD COLUMN IF NOT EXISTS category VARCHAR(50) NOT NULL "
                "DEFAULT 'Project Update Blogs', "
                "ADD COLUMN IF NOT EXISTS scope_type VARCHAR(20) NOT NULL "
                "DEFAULT 'project', "
                "ADD COLUMN IF NOT EXISTS scope_id UUID, "
                "ADD COLUMN IF NOT EXISTS author_handle VARCHAR(100), "
                "ADD COLUMN IF NOT EXISTS moderation_state VARCHAR(30) "
                "NOT NULL DEFAULT 'active', "
                "ADD COLUMN IF NOT EXISTS author_sub VARCHAR(255) "
                "NOT NULL DEFAULT 'legacy:unknown', "
                "ADD COLUMN IF NOT EXISTS moderation_note_ciphertext TEXT, "
                "ADD COLUMN IF NOT EXISTS moderation_actor_sub VARCHAR(255)"
            )
        )
        connection.execute(
            text(
                "UPDATE discussion_posts SET scope_id = project_id "
                "WHERE scope_id IS NULL"
            )
        )
        connection.execute(
            text("ALTER TABLE discussion_posts ALTER COLUMN scope_id SET NOT NULL")
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_discussion_posts_scope_id "
                "ON discussion_posts (scope_id)"
            )
        )
        connection.execute(
            text(
                "ALTER TABLE discussion_comments "
                "ADD COLUMN IF NOT EXISTS moderation_state VARCHAR(30) "
                "NOT NULL DEFAULT 'active', "
                "ADD COLUMN IF NOT EXISTS author_sub VARCHAR(255) "
                "NOT NULL DEFAULT 'legacy:unknown', "
                "ADD COLUMN IF NOT EXISTS moderation_note_ciphertext TEXT, "
                "ADD COLUMN IF NOT EXISTS moderation_actor_sub VARCHAR(255)"
            )
        )


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
