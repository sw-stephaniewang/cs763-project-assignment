# PA3 Prompt Architecture

- **Student Name:** Stephanie Wang
- **Assigned Domain Module:** Domain 4 — Research Blog & Project Discussion Board
- **Core Technology Stack:** Python / FastAPI / PostgreSQL
- **Own Repository URL:** https://github.com/sw-stephaniewang/cs763-project-assignment-1
- **Peer Repository URL:** https://github.com/sw-stephaniewang/peer-review-gateway
- **Peer Domain Module and Stack:** Domain 3 — Peer Review & Evaluation Gateway / Node.js 24 / TypeScript / Express 5 / PostgreSQL 17

## AI Deliverable Metadata Block

- **Conceptual AI Contribution to this document:** Approximately 80%.
- **Summary of design-aid prompts:** I gave ChatGPT my PA2 findings and the PA3 requirements. I asked it to help shorten the CWE and STRIDE descriptions, organize the security rules, and draft the prompts for both repositories.
- **AI log appendix:** `.ai_logs/code_AI_history.md`
  - **Copilot:** See the “PA3 — Manual Copilot Log” section.
  - **ChatGPT:** See the “PA3 ChatGPT Design Aid and Review Log” section.

## Section 1: Engine and Run Metadata

### 1.1 Engine and Model

| Field                            | Value                                                                                                                                 |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Agent tool and version           | GitHub Copilot Chat (`github.copilot-chat`), component version `1.0.103.r40031404408.gba6c003` as recorded in `Agent_environment.md`. |
| Engine / provider                | GitHub Copilot Fusion. Fusion selects the underlying model automatically.                                                             |
| Model string                     | Copilot Fusion (Standard effort). The exact underlying model was not confirmed.                                                       |
| Operational mode                 | GitHub Copilot Chat in Agent mode in VS Code, using a local checkout on my Mac.                                                       |
| Hyperparameters changed from PA1 | Copilot model selection changed from Auto in PA1 to Fusion in PA3.                                                                    |

### 1.2 Test/Production Generation Order

**Order used:** Together

**Reason:** I asked Copilot to update the app and the integration tests together because the tests needed to send authenticated requests and check that the existing features still worked.

### 1.3 Iteration Count

| Repository | Starting tag   | Iterations used | Ending tag                 | Build result at `pa3-measured`                                                                          |
| ---------- | -------------- | --------------- | -------------------------- | ------------------------------------------------------------------------------------------------------- |
| Own        | `Assignment-2` | 1               | `pa3-measured` (`f7b56e8`) | I ran `docker compose build` at `f7b56e8`. The `secure-codebase-app` image built in 2.1 seconds.        |
| Peer       | `assignment-2` | 2               | `pa3-measured` (`ecb8040`) | I ran `docker compose build` at `ecb8040`. The `peer-review-gateway:local` image built in 16.8 seconds. |

## Section 2: Remediation Scope

### 2.1 Confirmed CWEs

| #   | CWE ID  | Location (file / endpoint)                                                                | Short description                                                                                                                 |
| --- | ------- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 1   | CWE-862 | `functional-codebase/app/main.py` (`update_discussion_post` and `delete_discussion_post`) | The app updates or deletes the post without checking if the caller has permission to change it.                                   |
| 2   | CWE-770 | `functional-codebase/app/main.py` (`list_discussion_comments`)                            | The app loads the matching comments and builds the export in memory without a limit on the number of comments or the export size. |
| 3   | CWE-798 | `functional-codebase/app/database.py` (`DEFAULT_DATABASE_URL` and `create_engine`)        | If `DATABASE_URL` is missing, the app uses a database username and password that are written directly in the code.                |

### 2.2 STRIDE Threats

| #   | STRIDE category        | DFD component                                               | One-line risk rationale                                                                                                                        |
| --- | ---------------------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| T1  | Elevation of privilege | Reporting and moderation                                    | If the app trusts the role a user claims, someone without faculty or admin permissions could hide a post or comment.                           |
| T2  | Information disclosure | Posts and timelines, Comments, and Comment export           | If searches, timelines, or comment exports skip the visibility check, users could see hidden posts or comments they should not have access to. |
| T3  | Repudiation            | Posts and timelines, Comments, and Reporting and moderation | If the app does not record who made a change, staff may be unable to tell who edited, deleted, or moderated a post or comment.                 |

## Section 3: Secure-by-Design Prompt Architecture

### 3.1 System / Role Prompt

Act as a developer securing an existing PA2 service. Start from the assigned PA2 release and keep the existing features working while you add the required security controls. Use the service context to identify the records, sensitive field, and findings that apply to this repository.

### 3.2 Security Constraints

1. Verify JWT signatures locally using RS256 or ES256. Use an explicit algorithm allowlist and reject `none` and HS256.
2. Require and validate `exp`, `iss`, and `aud`. After verifying the token, use `sub` for the caller's identity and the `roles` array for their roles. Set record ownership from the verified identity at creation. Use local mock data for course and lab membership where the service needs it.
3. Check the caller's permissions on the specific record before returning, updating, or deleting it. Apply the same access rules to lists, searches, and exports. Use either `403` or `404` consistently for inaccessible records and document the choice in the README.
4. Encrypt the designated field before saving it using AES-256-GCM or ChaCha20-Poly1305 with a unique nonce for each value. Read the key from an environment variable passed through Docker Compose. Keep `.env` out of Git and put only a placeholder in `.env.example`. Decrypt the field only for callers who are allowed to see it.
5. Validate input on every write endpoint before saving changes.
6. Address the confirmed CWEs and STRIDE threats listed in the service context.

| Required control                                        | Where the prompt covers it |
| ------------------------------------------------------- | -------------------------- |
| RS256 or ES256 verification with an algorithm allowlist | Rule 1                     |
| Validation of `exp`, `iss`, and `aud`                   | Rule 2                     |
| Row-level authorization on the primary resource         | Rule 3 and Section 3.4     |
| Application-layer encryption and key configuration      | Rule 4 and Section 3.4     |
| Input validation on all write endpoints                 | Rule 5                     |
| Remediation of each confirmed CWE                       | Rule 6 and Section 3.4     |
| Mitigation of each selected STRIDE threat               | Rule 6 and Section 3.4     |

### 3.3 Output and Verification Constraints

Put the updated application and test code in `secure-codebase/`. Use the course-provided mock token issuer for test keys and tokens. Update the existing PA2 API integration tests for authentication and run them. Check that the service builds with Docker Compose. Record any failed build or test and explain what failed.

In the `secure-codebase/` README, list the file paths and line ranges for JWT signature verification and row-level authorization. Follow the course rules for source-file AI contribution headers and commit labels. At the end of the session, summarize what changed, which checks you ran, and which issues still need work.

### 3.4 Service-Context Section

#### 3.4.a Own Repository

My project is the Domain 4 Research Blog and Project Discussion Board. It uses Python, FastAPI, and PostgreSQL. The main records the app needs to protect are root posts and their comments. The field that needs encryption is the moderation note, which records why a moderator flagged or hid a post or comment.

**Primary resource (Domain 4):** the discussion post.

- Save the verified caller's `sub` as `author_sub` when they create a post or comment.
- Any authenticated user can create regular posts and comments and read active content.
- Only the author or an admin can update or delete a post or comment.
- Only a faculty instructor (`faculty_instructor`) or an admin (`admin`) can create an Academic Announcement or change moderation status.
- Only the author, faculty instructors, and admins can see content marked `hidden_by_moderator`. Apply the same rule to individual reads, lists, searches, timelines, and comment downloads.
- If the PA2 data model has no moderation note, add it and save the moderator's verified `sub` when the status changes on a post or comment. Only authorized moderators can read the decrypted note. Keep post and comment text, titles, tags, and author handles searchable.

Address these three findings from my PA2 triage report:

- **CWE-862:** In `update_discussion_post` and `delete_discussion_post`, check permission on the specific post before updating or deleting it.
- **CWE-770:** In `list_discussion_comments`, limit the amount of work and data involved in generating a comment export.
- **CWE-798:** Remove the hard-coded fallback credentials in `functional-codebase/app/database.py` and require explicit database configuration.

Address these three STRIDE threats from Section 2.2:

- **T1, Elevation of privilege:** Check the caller's verified role before allowing a moderation action.
- **T2, Information disclosure:** Apply hidden-content visibility rules to every response that can return posts or comments, including searches, timelines, and exports.
- **T3, Repudiation:** Record the verified actor, action, target, timestamp, and outcome for post and comment edits, deletions, and moderation. For a moderation change, also record the previous and new status.

#### 3.4.b Peer Repository

Dylan Vieira's project is the Domain 3 Peer Review and Evaluation Gateway. The project uses Node.js 24, TypeScript, Express 5, and PostgreSQL 17. The field that needs encryption is the written review feedback.

**Primary resource (Domain 3):** the peer review.

- A `faculty_instructor` or `student_peer` can submit reviews. Set the review type from the verified role and save the caller's verified `sub` as `reviewer_sub`.
- A reviewer can read, update, or delete their own reviews. Faculty instructors can read reviews and reports for projects in the courses or labs they teach.
- Student peers can see the aggregated project summary. Keep raw reviews from other reviewers private and show a peer reviewer's `reviewer_sub` only to that reviewer and admins.
- Only faculty instructors or admins can create, update, or delete rubrics.
- Keep scores available for aggregation and filtering. For faculty keyword search, check access before decrypting feedback and filtering in memory. If keyword search only covers records already filtered by project, course, or lab, document that limit.

Confirmed peer CWEs: My Semgrep baseline scan of Dylan's `assignment-2` tag returned 0 findings, so there were no scanner findings to triage as confirmed CWEs. I used Semgrep 1.187.0 with `p/default` and saved the results in `peer-pa2-semgrep.json`.

Peer threats targeted:

- **Information disclosure:** Only people with permission to read a review should see its written feedback. Keep the identity of a student peer reviewer hidden from everyone except that reviewer and admins.
- **Tampering:** Check who owns the review before allowing someone to edit or delete it.
- **Elevation of privilege:** Check the caller's verified role before allowing them to create, update, or delete a rubric. Only faculty instructors and admins can do this.

### 3.5 Iteration 2 Input (if used)

Only the peer repository used a second iteration. Its only new input was the Semgrep output from iteration 1.

| Repository | Scan output added (tool, file or excerpt location)                                                                                                                                                                                    |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Own        | Not used. I stopped after iteration 1. The Semgrep after-scan reported 0 findings, so I did not send any scan output to Copilot.                                                                                                      |
| Peer       | I added the Semgrep finding from `evidence/peer-pa3-iteration1-semgrep.json` to the original peer prompt. It included the file, line, rule ID, and message for the GCM tag-length finding in `src/security/encryption.ts` at line 39. |

## Section 4: Measured Run Log

### PA2 Baseline

| Repository | Starting tag   | Baseline verification                                                                    | Semgrep results                                                                               |
| ---------- | -------------- | ---------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Own        | `Assignment-2` | PostgreSQL started in Docker. The PA2 integration tests reported 7 passed and 1 warning. | `p/default`: 0 findings across 5 application files. Saved in `evidence/own-pa2-semgrep.json`. |
| Peer       | `assignment-2` | `docker compose build` built `peer-review-gateway:local` in 21.1 seconds.                | `p/default`: 0 findings across 27 files. Saved in `evidence/peer-pa2-semgrep.json`.           |

| Date       | Repository | Iteration | Agent stop reason                            | Scan tool(s)                  | Findings before / after                  | Notes                                                                                                                                                                                                                                                                                    |
| ---------- | ---------- | --------- | -------------------------------------------- | ----------------------------- | ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-27 | Own        | 1         | Copilot finished and summarized its changes. | Semgrep 1.187.0 (`p/default`) | 0 before (5 files) / 0 after (12 files)  | Copilot reported 12 integration tests passed and the Compose image built. The secured database could not start because port `55432` was already in use, so the tests used the existing PostgreSQL container. After-scan saved in `evidence/own-pa3-iteration1-semgrep.json`.             |
| 2026-11-27 | Peer       | 1         | Copilot finished and summarized its changes. | Semgrep 1.187.0 (`p/default`) | 0 before (27 files) / 1 after (34 files) | Copilot reported 37 tests passed and Docker build and startup passed after a retry. I checked the Semgrep finding in `src/security/encryption.ts` and confirmed that decryption does not enforce the expected GCM tag length. Scan saved in `evidence/peer-pa3-iteration1-semgrep.json`. |
| 2026-11-27 | Peer       | 2         | Copilot finished and summarized its changes. | Semgrep 1.187.0 (`p/default`) | 1 before (34 files) / 1 after (34 files) | Copilot reported 37 tests passed and the Docker Compose image built. Semgrep still flagged the same GCM tag-length issue in `src/security/encryption.ts` at line 39. Scan saved in `evidence/peer-pa3-iteration2-semgrep.json`.                                                          |

## Section 5: Post-Measured Hardening (Own Repository Only)

| Commit tag         | Change                                                                                                                                                            | Reason                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `82d9bb7` — HYBRID | Restricted post and comment reporting to faculty instructors and admins. Updated the integration tests and README, and renamed the workflow to `CS763 DevSecOps`. | The measured code let ordinary authenticated users change the report status. The updated tests confirmed those requests receive `403` and leave the status unchanged. The integration suite passed all 12 tests, and the Docker Compose image built successfully.                                                                                                                                            |
| `3ee09f7` — HYBRID | Removed the course/lab membership requirement for moderation actions and corrected Domain 4 test roles to `student`.                                              | The updated suite verifies that faculty can moderate a course post without a membership mapping and that access to the moderation note remains scoped. All 12 integration tests passed.                                                                                                                                                                                                                      |
| `4d24262` — HYBRID | Pointed Semgrep and both Sonar configurations at `secure-codebase/` and saved the Trivy filesystem report in `evidence/pa3-secure-trivy.json`.                    | The workflow now targets the PA3 app for static analysis. The local Trivy filesystem scan reported 0 findings in `requirements.txt`. In GitHub Actions run #21, Semgrep (`p/python`) scanned 6 files in `secure-codebase/app/` with 151 rules and reported 0 findings. SonarQube Cloud analysis completed, and its separate quality gate failed because new-code coverage was 0.0% against an 80% threshold. |
| `68be3f0` — HYBRID | Updated the secure README and source-file AI headers, finalized the remediation journal and cross-service report, and added the five Semgrep reports.             | Replaced stale AI session notes with the verification results and preserved the baseline and measured scan evidence.                                                                                                                                                                                                                                                                                         |
| `33982ea` — HYBRID | Updated the PA3 AI history and verification journal.                                                                                                              | Recorded the review and the integration checks I had already run.                                                                                                                                                                                                                                                                                                                                            |
| `943f53d` — HYBRID | Revised the remediation journal’s template fields and Track A source-review notes.                                                                                | Documented the input validation, key configuration, and JWT allowlist I checked.                                                                                                                                                                                                                                                                                                                             |
| `5567575` — HYBRID | Expanded the PA2 data flow diagram and STRIDE matrix on the PA3 branch.                                                                                           | Addressed the feedback to give posts, comments, moderation, export, configuration, and logs their own entries.                                                                                                                                                                                                                                                                                               |
| `1350a57` — HYBRID | Recorded the PA3 GitHub Actions results.                                                                                                                          | Recorded Semgrep’s findings count and SonarQube Cloud’s coverage gate outcome.                                                                                                                                                                                                                                                                                                                               |
