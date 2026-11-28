# Secure Research Blog & Project Discussion Board

## AI Usage and Review

- **AI tool:** GitHub Copilot.
- **Estimated AI contribution:** 90% of the implementation and tests.
- **Human review:** Review the security behavior, configuration, migration, and test evidence before submission or deployment.
- **Source headers:** Updated and new source files identify AI contribution and review status.
- **Commit labels:** No commit was created in this session.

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
- Only `faculty_instructor` or `admin` may create Academic Announcements or moderate. Role failures return `403`; faculty moderation of course/lab-scoped records additionally checks the local membership JSON settings below. Client-supplied role headers are ignored.
- Only the hidden record's author, faculty instructors, and admins can see `hidden_by_moderator` content. Other callers receive `404` for direct reads and do not receive hidden rows in lists, searches, timelines, or comment downloads.
- Only admins and faculty instructors assigned to the record's course/lab receive decrypted moderation notes. Project-scoped notes are available to faculty instructors. Authors may see their hidden record, but its moderation note remains redacted.
- `MOCK_COURSE_MEMBERSHIPS_JSON` and `MOCK_LAB_MEMBERSHIPS_JSON` are local mock mappings from JWT `sub` values to arrays of assigned UUID strings, for example `{"faculty-alice":["00000000-0000-0000-0000-000000000001"]}`. The default empty mappings deny non-admin faculty moderation of course/lab-scoped records. They do not restrict active-content reads.

## Resource and audit controls

- JSON post/comment lists are paginated (default 50, maximum 100 rows per request).
- Text comment downloads are limited to 500 comments and 256 KiB. Nesting is capped at 50 levels; requests exceeding the export limits return `413`.
- Post/comment text, titles, tags, and author handles remain searchable. Moderation notes are encrypted separately with AES-256-GCM using a fresh 96-bit nonce for each saved value.
- Successful edits, deletions, reports, and moderation changes create `security_audit_events` rows with the verified actor, action, target, timestamp, outcome, and status changes when applicable.
- Existing PA2 rows are backfilled with `author_sub = 'legacy:unknown'`; map legacy ownership before relying on author-only hidden-content access or edits for those rows.

## Security implementation locations

- JWT JWKS lookup, RS256/ES256 allowlist, required `exp`/`iss`/`aud`/`sub`/`roles` claims, and claim validation: `app/security.py` lines **25–134**.
- Record ownership and hidden-record visibility helpers: `app/main.py` lines **121–215**.
- Post update/delete row-level checks: `app/main.py` lines **392–431**.
- Comment update/delete row-level checks: `app/main.py` lines **606–647**.
- List/search/export hidden-content filtering: `app/main.py` lines **290–387** and **475–582**. Timeline filtering: `app/main.py` lines **780–833**.
- Moderation authorization: `app/main.py` lines **232–243** for scope checks, **653–703** for the post and comment report handlers, and **710–774** for the dedicated moderation handlers.
- AES-256-GCM note encryption/decryption and moderator access checks: `app/security.py` lines **137–162**, **199–201**; response filtering: `app/main.py` lines **93–119**.
- Comment export row/byte/depth caps: `app/main.py` lines **53–55**, **151–194**, and **475–582**.
- Database configuration, migration, and audit model: `app/database.py`, `app/models.py`.

## Verification record

- Post-measured integration test run (`python -m pytest -q tests/discussion_posts_integration.py`): **12 passed, 1 warning in 3.15 seconds**. The warning came from Starlette's test client using a deprecated AnyIO alias. The suite verifies that a `student_peer` receives `403` and leaves both report statuses unchanged, and that a faculty instructor can still report a post and a comment.
- `docker compose -f secure-codebase/docker-compose.yml config --quiet`: passed.
- `docker compose -f secure-codebase/docker-compose.yml build`: passed; `secure-codebase-app` built successfully.
- `python3 -m compileall -q secure-codebase/app secure-codebase/tests` and `git diff --check -- secure-codebase`: passed.
- Earlier integration attempts failed while updating expectations for hidden-thread reply blocking and while fixing a test's missing `project_id`; a later attempt found a search assertion using a non-unique keyword against persistent test data. The behavior/test setup was corrected and the final full run passed.
- Starting the new Compose database failed because port `127.0.0.1:55432` was already held by the existing healthy `functional-codebase-db-1` container. Integration tests ran against that existing PostgreSQL instance; the secured service image itself built successfully.

## Remaining work

- Replace the course mock issuer with the institution's real identity provider before deployment; the mock issuer and test keys are local-test-only.
- Configure and manage production database credentials and the moderation encryption key outside source control, with a documented key-rotation/re-encryption procedure.
- Reconcile existing rows marked `legacy:unknown` with verified owners before relying on author-only hidden access or edits for those rows.
- The Compose database port is currently the PA2 port `55432`; stop the existing container or choose a free host port before starting both Compose projects together.
