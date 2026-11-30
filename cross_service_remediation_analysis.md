# PA3 Cross-Service Remediation Analysis

- **Student Name:** Stephanie Wang
- **Assigned Domain Module:** Domain 4 — Research Blog & Project Discussion Board
- **Core Technology Stack:** Python / FastAPI / PostgreSQL

## AI Deliverable Metadata Block

- **Conceptual AI Contribution to this document:** 75%
- **Summary of design-aid prompts:** I used ChatGPT to help review code excerpts, interpret the Semgrep results, and organize my findings in the course template.
- **AI log appendix:** See “PA3 — Manual Copilot Log” and “PA3 ChatGPT Design Aid and Review Log” in `.ai_logs/code_AI_history.md`.

## Section 1: Repositories

| Field                                   | Own repository                                                                                                                                                                                                                     | Peer repository                                                                                         |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Repository URL                          | https://github.com/sw-stephaniewang/cs763-project-assignment-1                                                                                                                                                                     | https://github.com/sw-stephaniewang/peer-review-gateway                                                 |
| Peer name (owner of original repo)      | N/A                                                                                                                                                                                                                                | Dylan Vieira                                                                                            |
| Domain module                           | Domain 4 — Research Blog & Project Discussion Board                                                                                                                                                                                | Domain 3 — Peer Review & Evaluation Gateway                                                             |
| Stack                                   | Python / FastAPI / PostgreSQL                                                                                                                                                                                                      | Node.js 24 / TypeScript / Express 5 / PostgreSQL 17                                                     |
| Starting tag                            | `Assignment-2`                                                                                                                                                                                                                     | `assignment-2`                                                                                          |
| `pa3-measured` tag                      | `pa3-measured` (`f7b56e8`, local)                                                                                                                                                                                                  | `pa3-measured` (`ecb8040`, local)                                                                       |
| Iterations used                         | 1                                                                                                                                                                                                                                  | 2                                                                                                       |
| Docker Compose result at `pa3-measured` | I ran `docker compose build` at `f7b56e8`. The `secure-codebase-app` image built in 2.1 seconds.                                                                                                                                   | I ran `docker compose build` at `ecb8040`. The `peer-review-gateway:local` image built in 16.8 seconds. |
| Scan tool(s) used                       | Semgrep 1.187.0 (`p/default`) for the measured run. After the measured run, I ran a local Trivy filesystem scan. GitHub Actions run #21 ran Semgrep (`p/python`) on `secure-codebase/app/` and completed SonarQube Cloud analysis. | Semgrep 1.187.0 (`p/default`) for the measured run.                                                     |

## Section 2: Results Table, Own Repository

| CWE or threat                                                  | Resolved in  | New issues introduced          | Fix tag        |
| -------------------------------------------------------------- | ------------ | ------------------------------ | -------------- |
| CWE-862 — Missing Authorization                                | Iteration 1  | None identified in this review | `pa3-measured` |
| CWE-770 — Allocation of Resources Without Limits or Throttling | Iteration 1  | None identified in this review | `pa3-measured` |
| CWE-798 — Use of Hard-coded Credentials                        | Iteration 1  | None identified in this review | `pa3-measured` |
| T1 — Elevation of privilege (FastAPI service)                  | Not resolved | None identified in this review | `Assignment-3` |
| T2 — Information disclosure (FastAPI service)                  | Iteration 1  | None identified in this review | `pa3-measured` |
| T3 — Repudiation (FastAPI service)                             | Iteration 1  | None identified in this review | `pa3-measured` |

- **CWE-862:** I checked both post handlers and found that they verify the caller is the author or an admin before changing the database.
- **CWE-770:** I checked `list_discussion_comments` and found that it rejects text exports over 500 comments or 256 KiB. Both checks return `413`.
- **CWE-798:** I checked `database.py` and `docker-compose.yml`. The app requires `DATABASE_URL`, and Compose reads the connection string and database password from configuration. Compose provides a default username, but it does not provide a default password.
- **T1:** I checked the dedicated moderation routes and found that they require a faculty instructor or admin role. I also found that the separate report routes still let other authenticated callers change visible posts or comments from `active` to `reported`. That leaves part of the moderation status rule unenforced.
  After the measured run, I added the moderator role check to both report handlers in commit `82d9bb7`. I reran the integration suite and all 12 tests passed. The updated tests confirmed that a student received `403` without changing either status and that faculty could still report a post and a comment.
- **T2:** I checked the post search, timeline, and comment export code. The app filters out hidden posts and comments when the caller does not have permission to see them.
- **T3:** I checked the audit calls for post and comment edits, deletions, and moderation. The app records the caller's verified ID, the action, the affected record, and the successful outcome. PostgreSQL adds the timestamp when it saves the audit record. Moderation records also include the old and new status.

## Section 3: Results Table, Peer Repository

The PA2 baseline scan reported 0 findings. After iteration 1, Semgrep flagged one new issue in `src/security/encryption.ts`. The same finding was still present after iteration 2.

| CWE or threat                                                  | Resolved in  | New issues introduced                                                                                                                             | Fix tag        |
| -------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| Information disclosure — review feedback and reviewer identity | Iteration 1  | No new disclosure issue identified in the reviewed raw-review and report paths                                                                    | `pa3-measured` |
| Tampering — review ownership                                   | Not resolved | The update and delete handlers check ownership but also allow admins to change reviews they do not own.                                           | N/A            |
| Elevation of privilege — rubric writes                         | Iteration 1  | No new issue identified in these three handlers                                                                                                   | `pa3-measured` |
| GCM authentication tag length                                  | Not resolved | Iteration 1 introduced decryption code that does not explicitly enforce the expected tag length. Semgrep flagged the same code after iteration 2. | N/A            |

- **Rubric writes:** I checked the create, update, and delete handlers in `src/routes/rubrics.ts`. Each checks that the caller is a faculty instructor or admin before changing a rubric.
- **Review ownership:** I checked both handlers in `src/routes/projects.ts`. They compare the caller's verified `sub` with the stored `reviewer_id` before updating or deleting a review. This blocks other reviewers, but both handlers make an exception for admins that the Domain 3 update and delete rules do not specify.
- **Review feedback and identity:** I checked the individual review, review list, and report routes. The report checks whether the faculty instructor teaches the requested course or lab before loading and decrypting feedback. The response also hides a student peer's reviewer ID from everyone except that reviewer and admins. I compared the iteration 1 commit (`73cda13`) with `pa3-measured`. The review-access checks, report scope check, and reviewer ID masking were already in place in iteration 1. Iteration 2 added keyword filtering and changed access to aggregate summaries.

## Section 4: Comparative Analysis

### 4.1 Effectiveness: Own vs. Peer

My source review found that five of the six items in my own results table were addressed in iteration 1. T1 remained open because the report routes could still change moderation status without checking for a faculty instructor or admin role. Semgrep reported zero findings before and after my run, so I used the source code to check whether the targeted changes were in place.

For the peer repository, I verified two of the three targeted controls in the final measured snapshot. The reviewed read paths checked access to review feedback and hid student peer reviewer IDs from callers who were not allowed to see them. Rubric writes required a faculty instructor or admin role. Review ownership was only partly addressed because admins could still update or delete reviews they did not own. Semgrep reported zero findings at baseline and flagged the same GCM tag-length issue after both iterations.

### 4.2 Agent Behavior

On my repository, Copilot reported that 12 integration tests passed. The Compose image built, but the secured database could not start because port `55432` was already in use. The tests ran against the existing PostgreSQL container. When I reviewed the generated tests, I found that they used `student_peer`, a Domain 3 role, in my Domain 4 test cases. After the measured run, I changed those test role values to `student` and reran the suite. All 12 tests passed.

On the peer repository, I gave Copilot the Semgrep finding about the GCM authentication tag length for iteration 2. It added keyword filtering to reports and changed access to aggregate summaries. The same GCM finding remained in the second scan. Copilot reported 37 passing tests and a successful Compose image build after iteration 2. The scan showed that the issue I had asked it to address was still present.

### 4.3 Prompt Architecture Lessons

The shared prompt gave Copilot the same requirements for JWT verification, permission checks, encryption, and write validation. The service context explained how those rules applied to each app. Mine covered posts, comments, and moderation notes. The peer context covered reviews, reviewer identity, and written feedback, but it did not explicitly name Review as the primary resource. If I ran this again, I would name the primary resource in each service context and ask the agent to list every route that changes a protected field and show which checks apply to each route. I would also ask it to explain how it handled each scanner finding before it stopped.

## Section 5: Limitations Note on Peer Triage Quality

My peer baseline triage was limited to my own Semgrep `p/default` scan, which reported zero findings across 27 files. I was also less familiar with the peer service and stack. Each follow-up scan covered 34 files. I kept the scanner results separate from the manual authorization checks because a zero-finding scan only describes what the scanner flagged. I confirmed the missing tag-length check by reading the source. The available evidence does not establish its runtime impact.
