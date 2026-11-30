# Secure Research Blog & Project Discussion Board

## AI Usage and Review

- **AI tools:** I used GitHub Copilot to help implement the PA3 security changes and update the integration tests. I used ChatGPT to review the evidence and organize the documentation.
- **Estimated AI contribution:** Approximately 90% of the implementation and tests.
- **Human review:** I reviewed the authorization checks, corrected the Domain 4 test role to `student`, and verified that faculty can moderate a course post without a membership mapping while access to its moderation note remains scoped. I reran the integration suite and all 12 tests passed.
- **AI activity and commit records:** The PA3 prompt and review history is in `.ai_logs/code_AI_history.md`. Section 5 of `prompt-architecture.md` records the post-measured changes and their commit hashes. Both files are relative to the repository root.

## Overview

This is the secured PA2 FastAPI/PostgreSQL discussion board. Existing post categories, project/course/lab scopes, searching, timelines, nested comments, reporting, moderation, and text downloads remain available. All API routes require a bearer JWT issued by the course mock issuer.

## Local configuration

The application has no fallback database credentials. Start from the placeholder file and supply local-only settings:

```bash
cp .env.example .env
```

Set `POSTGRES_PASSWORD`, update the password in `DATABASE_URL`, and replace `MODERATION_ENCRYPTION_KEY` with the output of:

```bash
openssl rand -base64 32
```

Keep `.env` out of Git. `.env.example` contains placeholders only. `MODERATION_ENCRYPTION_KEY` must decode from base64 to exactly 32 bytes. Compose passes it to the application as an environment variable. Losing or rotating the key without decrypting/re-encrypting existing notes makes those notes unreadable.

## Course mock issuer

Use the course-provided [CS763 mock token issuer](https://github.com/schin8/cs763-mock-token-issuer) for local tests only. From a separate directory:

```bash
git clone https://github.com/schin8/cs763-mock-token-issuer.git
cd cs763-mock-token-issuer
python3 mock_issuer.py keygen
python3 mock_issuer.py serve
```

The default test configuration is:

- Issuer: `http://localhost:9000`
- Audience: `cs763-api`
- JWKS: `http://127.0.0.1:9000/.well-known/jwks.json` for host-run tests
- Token endpoint: `POST http://127.0.0.1:9000/token`

Tokens are obtained from the issuer's `/token` endpoint; the tests do not create or sign JWTs themselves. The Compose app uses `host.docker.internal` to reach the issuer on the host. Configure `JWT_ISSUER`, `JWT_AUDIENCE`, and `JWT_JWK_SET_URI` together if using non-default issuer settings. The issuer keys and private key are test-only and must not be committed or deployed.

## Run with Docker Compose

With the issuer running and `.env` filled in:

```bash
docker compose build
docker compose up -d --wait
```

The API is available at `http://127.0.0.1:8000`; PostgreSQL is bound to `127.0.0.1:55432`. Stop the services with:

```bash
docker compose down
```

## Run the integration tests

Start the database and issuer, then load the local settings and use a host-reachable database URL:

```bash
docker compose up -d --wait db
set -a
. ./.env
set +a
export JWT_JWK_SET_URI=http://127.0.0.1:9000/.well-known/jwks.json
export DATABASE_URL="postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:55432/discussion_board"
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q tests/discussion_posts_integration.py
```

The integration suite obtains signed access and negative-test tokens from the course issuer. It covers anonymous/invalid-token rejection, ownership checks, role enforcement, active and hidden visibility across individual reads/searches/timelines/downloads, encrypted moderation notes, audit events, comment export limits, and the existing PA2 API behaviors.

## Authorization and visibility

- Any authenticated user can create regular posts/comments and read active or reported content.
- Post/comment owners and admins can update or delete their records. Denied row-level operations return `404` to avoid confirming a record exists.
- Only `faculty_instructor` or `admin` may create Academic Announcements or moderate posts and comments. Role failures return `403`. Client-supplied role headers are ignored.
- Only the hidden record's author, faculty instructors, and admins can see `hidden_by_moderator` content. Other callers receive `404` for direct reads and do not receive hidden rows in lists, searches, timelines, or comment downloads.
- Only admins and faculty instructors assigned to the record's course/lab receive decrypted moderation notes. Project-scoped notes are available to faculty instructors. Authors may see their hidden record, but its moderation note remains redacted.
- `MOCK_COURSE_MEMBERSHIPS_JSON` and `MOCK_LAB_MEMBERSHIPS_JSON` map JWT `sub` values to arrays of assigned UUID strings. These mappings determine which course- and lab-scoped moderation notes faculty instructors can read.

## Resource and audit controls

- JSON post/comment lists are paginated (default 50, maximum 100 rows per request).
- Text comment downloads are limited to 500 comments and 256 KiB. Nesting is capped at 50 levels; requests exceeding the export limits return `413`.
- Post/comment text, titles, tags, and author handles remain searchable. Moderation notes are encrypted separately with AES-256-GCM using a fresh 96-bit nonce for each saved value.
- Successful edits, deletions, reports, and moderation changes create `security_audit_events` rows with the verified actor, action, target, timestamp, outcome, and status changes when applicable.
- Existing PA2 rows are backfilled with `author_sub = 'legacy:unknown'`; map legacy ownership before relying on author-only hidden-content access or edits for those rows.

## Security implementation locations

- JWT signature verification, the RS256/ES256 allowlist, and claim validation are in `app/security.py` lines **30–139**.
- Record ownership and hidden-record visibility helpers are in `app/main.py` lines **120–213**. The `can_view_hidden` helper is at lines **88–89**.
- Post update/delete row-level checks are in `app/main.py` lines **378–416**.
- Comment update/delete row-level checks are in `app/main.py` lines **592–632**.
- List/search and export filtering are in `app/main.py` lines **276–371** and **461–568**. Timeline filtering is in lines **764–817**.
- Moderation-note key loading, encryption, and decryption are in `app/security.py` lines **142–167**. The note-read permission check is in lines **204–207**, and response filtering is in `app/main.py` lines **92–118**.
- Moderation role checks in `app/main.py` are in `report_discussion_post`, `report_discussion_comment`, `moderate_discussion_post`, and `moderate_discussion_comment`.
- Comment export row, byte, and depth caps are in `app/main.py` lines **52–54**, **150–193**, and **461–568**.
- Database configuration, migration, and the audit model are in `app/database.py` and `app/models.py`.

## Verification record

- Post-measured integration test run (`python -m pytest -q tests/discussion_posts_integration.py`) finished with **12 passed, 1 warning in 2.69 seconds**. The warning came from Starlette's test client using a deprecated AnyIO alias. The suite verifies that a `student` receives `403` on report actions, that faculty can report posts and comments, and that faculty can moderate a course post without a membership mapping while access to the moderation note remains scoped.
- `docker compose -f secure-codebase/docker-compose.yml config --quiet`: passed.
- `docker compose -f secure-codebase/docker-compose.yml build`: passed; `secure-codebase-app` built successfully.
- `python3 -m compileall -q secure-codebase/app secure-codebase/tests` and `git diff --check -- secure-codebase`: passed.
- Earlier integration attempts failed while updating expectations for hidden-thread reply blocking and while fixing a test's missing `project_id`; a later attempt found a search assertion using a non-unique keyword against persistent test data. The behavior/test setup was corrected and the final full run passed.
- Starting the new Compose database failed because port `127.0.0.1:55432` was already held by the existing healthy `functional-codebase-db-1` container. Integration tests ran against that existing PostgreSQL instance; the secured service image itself built successfully.
- The post-measured Trivy filesystem scan of `secure-codebase/` reported 0 findings in `requirements.txt`. The raw report is in `evidence/pa3-secure-trivy.json` at the repository root.
- Release verification: Docker Compose built the secured app image in 2.8 seconds. The authenticated integration suite finished with **12 passed, 1 warning in 3.01 seconds**.

## Deployment notes

- Use the course mock issuer and test keys for local testing only. Configure the institution's identity provider before deployment.
- Store production database credentials and the moderation encryption key outside source control. Document how to rotate the key and re-encrypt existing moderation notes.
