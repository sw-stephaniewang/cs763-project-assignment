# Phase 3 Security Remediation & AI Telemetry Log

- **Student Name:** Stephanie Wang
- **Track A (Own Service):** Domain 4 — Research Blog & Project Discussion Board | Python / FastAPI / PostgreSQL
- **Track B (Swapped Service):** Domain 3 — Peer Review & Evaluation Gateway | Node.js 24 / TypeScript / Express 5 / PostgreSQL 17
- **AI Tools / Models Used:** I used GitHub Copilot Fusion with Standard effort for the PA3 runs. I could not confirm the underlying model. I used ChatGPT to compare the journal template with my project evidence and draft this journal.
- **Conceptual AI Contribution to This Journal:** Approximately 80%. I provided the code review notes, test results, and scanner output. I used ChatGPT to organize that evidence and draft the journal.
- **Summary of Design-Aid Prompts:** I asked ChatGPT to help explain the security changes and organize the results from source review, integration tests, and scanner runs into the updated PA3 template.
- **Telemetry Log Files / Links:** See “PA3 — Manual Copilot Log” and “PA3 ChatGPT Design Aid and Review Log” in `.ai_logs/code_AI_history.md`.

## 1. Defensive Architecture & Crypto Verification (How the Fixes Work)

**Track A — Research Blog & Project Discussion Board**

Copilot added JWT signature verification using public keys from the course mock issuer’s JWKS. I checked that `security.py` allows only RS256 and ES256 and validates the expiration, issuer, and audience before the application uses the caller’s verified identity and roles. For post and comment updates and deletes, the handlers check whether the caller owns the record or has the admin role.

I reviewed the database and encryption configuration. The application requires `DATABASE_URL` and reads the moderation-note encryption key from `MODERATION_ENCRYPTION_KEY`. I checked that `.gitignore` excludes `.env`. The application uses AES-256-GCM to encrypt moderation notes before storage. I also reviewed the comment export limits for the number of comments, response size, and nesting depth.

I checked the Pydantic request models for creating and updating posts and comments and for updating moderation status. The models reject unexpected fields, enforce length limits on text fields, and restrict post categories and moderation statuses to allowed values.

After the measured run, I added the faculty/admin role check to the post and comment report handlers. I also removed the course or lab membership requirement for moderation actions. Course and lab membership still controls which scoped moderation notes faculty can read.

**Track B — Peer Review & Evaluation Gateway**

I reviewed the generated review update and delete handlers. They compare the caller’s verified `sub` with the stored reviewer ID. The handlers still allow admins to update or delete reviews they do not own, so I marked the review-ownership item as unresolved. I also checked the rubric write handlers and confirmed that they require a faculty instructor or admin role.

Semgrep flagged the GCM authentication tag length in the generated decryption code. I checked the source and confirmed that the expected tag length was not explicitly enforced. The finding remained after both measured iterations. I did not verify its runtime impact.

## 2. Manual Security Verification & Negative Testing Log

For Track A, I reviewed the source and reran the authenticated integration suite after the post-measured changes. I changed the generated Domain 4 test fixtures from `student_peer` to `student`. The final local run had **12 passing tests and one Starlette/AnyIO deprecation warning**.

| Date       | Target Endpoint / CWE                               | Negative Test / Re-Scan Method                                                                                                                                     | Verified Outcome                                                                                                                                                           |
| ---------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-27 | Track A — CWE-862, post and comment ownership       | Reran the integration test to check whether a student who did not own the record could update or delete the post or comment.                                       | All four unauthorized write requests returned `404`. The admin update returned `200`.                                                                                      |
| 2026-11-27 | Track A — CWE-770, text comment export limit        | Reran the integration test that requested a text export for a post with 501 comments.                                                                              | The export returned `413`.                                                                                                                                                 |
| 2026-11-27 | Track A — JWT validation                            | Reran the integration test for anonymous requests and tokens the course mock issuer marks for rejection.                                                           | The anonymous request and each rejection case returned `401`. A valid token with an audience array returned `200`.                                                         |
| 2026-11-27 | Track A — post and comment report handlers          | Reran the integration tests with a Domain 4 `student` caller and a faculty instructor.                                                                             | The student received `403` for both report actions, and the moderation statuses stayed unchanged. The faculty instructor could report a post and a comment.                |
| 2026-11-27 | Track A — course-post moderation and note access    | Reran the integration test with an empty course membership mapping and checked note visibility for assigned faculty, unassigned faculty, and an admin.             | Faculty could moderate the post without a membership mapping. Assigned faculty and the admin could read the note. The note was redacted for unassigned faculty.            |
| 2026-11-27 | Track A — Semgrep and CWE-798 source review         | Ran Semgrep with `p/default` at baseline and after measured iteration 1. Reviewed the owner/admin checks, export limits, and database configuration in the source. | Both scans reported zero findings. The source requires `DATABASE_URL` and has no fallback database credentials. Startup with the variable unset was not tested separately. |
| 2026-11-27 | Track B — Semgrep and GCM authentication tag length | Ran a baseline scan and rescanned after each measured iteration. Reviewed the flagged decryption code by hand.                                                     | The baseline reported zero findings across 27 files. Each follow-up scan covered 34 files and reported the same GCM tag-length finding.                                    |
| 2026-11-28 | Track A — Python dependencies                       | Ran a post-measured Trivy filesystem scan of `secure-codebase/`.                                                                                                   | Trivy reported zero findings in `requirements.txt`. The raw report is saved at `evidence/pa3-secure-trivy.json`.                                                           |
