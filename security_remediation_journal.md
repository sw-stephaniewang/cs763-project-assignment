# PA3 AI Journal

- **Student Name:** Stephanie Wang
- **Track A (Own Service):** Domain 4 — Research Blog & Project Discussion Board | Python / FastAPI / PostgreSQL
- **Track B (Swapped Service):** Domain 3 — Peer Review & Evaluation Gateway | TypeScript / Express / PostgreSQL
- **AI Tools / Models Used:** I used GitHub Copilot Fusion with Standard effort for the PA3 runs. I could not confirm the underlying model. I used ChatGPT to compare the new journal template with my project evidence and draft this journal.
- **Conceptual AI Contribution to This Journal:** Approximately 80%. I provided the code review notes, test results, and scanner output. I used ChatGPT to organize that evidence and draft the journal.
- **Summary of Design-Aid Prompts:** I asked ChatGPT to help explain the security changes and organize the results from source review, integration tests, and scanner runs into the updated PA3 template.
- **Copilot telemetry (Tracks A and B):** See “PA3 — Manual Copilot Log” in `.ai_logs/code_AI_history.md`.
- **ChatGPT design-aid record:** See “PA3 ChatGPT Design Aid and Review Log” in `.ai_logs/code_AI_history.md`.

## 1. Defensive Architecture & Crypto Verification (How the Fixes Work)

**Track A — Research Blog & Project Discussion Board**

Copilot added JWT verification using public keys from the course mock issuer’s JWKS. I checked that the verification code allows RS256 and ES256 and validates the required claims before the app uses the caller’s identity and roles. For post and comment updates and deletes, the app compares the verified caller with the stored owner and allows an admin to perform those actions as well.

I checked how the application gets its database credentials and moderation encryption key. The app requires `DATABASE_URL`, and the encryption key is passed through `MODERATION_ENCRYPTION_KEY`. The app encrypts moderation notes with AES-256-GCM. I also reviewed the comment export controls and confirmed that the app caps the comment count, response size, and nesting depth.

After the measured run, I added the faculty/admin role check to the post and comment report handlers. I also removed the course or lab membership requirement for performing moderation actions. The membership check still controls which course- or lab-scoped moderation notes faculty can read.

**Track B — Peer Review & Evaluation Gateway**

I reviewed the generated review update and delete handlers. They compare the caller’s verified `sub` with the stored reviewer ID. The handlers still let admins update or delete reviews they do not own, so I marked the review-ownership item as unresolved. I also checked the rubric write handlers and confirmed that they require a faculty instructor or admin role.

Semgrep flagged the GCM authentication tag length in the generated decryption code. I checked the source and confirmed that the expected tag length was not explicitly enforced. The finding remained after both measured iterations. I did not verify its runtime impact.

## 2. Manual Security Verification & Negative Testing Log

For Track A, I reviewed the authorization code and reran the integration suite after the post-measured changes. I found that the generated tests used `student_peer`, which is a Domain 3 role. I changed the Domain 4 test fixtures to `student` and reran the suite. The final local run had **12 passing tests and one Starlette/AnyIO deprecation warning**.

| Date       | Target Endpoint / CWE                               | Negative Test / Re-Scan Method                                                                                                               | Verified Outcome                                                                                                                                                                            |
| ---------- | --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-27 | Track A — post and comment report handlers          | Reran the integration tests with a Domain 4 `student` caller and a faculty instructor.                                                       | The student received `403` for both report actions, and the moderation statuses stayed unchanged. The faculty instructor could report both a post and a comment.                            |
| 2026-11-27 | Track A — course-post moderation and note access    | Reran the test with an empty course membership mapping, then checked note visibility for assigned faculty, unassigned faculty, and an admin. | Faculty could moderate the course post with no membership mapping. Assigned faculty and the admin could read the note. The note was redacted for unassigned faculty.                        |
| 2026-11-27 | Track A — Semgrep                                   | Ran Semgrep with `p/default` at baseline and after measured iteration 1.                                                                     | Both scans reported zero findings. I reviewed the owner/admin checks, comment export limits, and database configuration in the source. I recorded the integration test outcomes separately. |
| 2026-11-27 | Track B — Semgrep and GCM authentication tag length | Ran a baseline scan and rescanned after each measured iteration. Checked the flagged decryption code by hand.                                | The baseline scan reported zero findings across 27 files. Each follow-up scan covered 34 files and reported the same GCM tag-length finding.                                                |
| 2026-11-28 | Track A — Python dependencies                       | Ran a post-measured Trivy filesystem scan of `secure-codebase/`.                                                                             | Trivy reported zero findings in `requirements.txt`. The raw report is saved at `evidence/pa3-secure-trivy.json`.                                                                            |
