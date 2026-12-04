# Code AI History

## AI Usage Log

- **Estimated conceptual AI contribution:** Approximately 85% for the original PA2 log. For PA3, I recorded my estimates in the individual deliverables.
- **GitHub Copilot:** I used Copilot to implement and test changes for PA2 and to run the measured PA3 remediation on my service and the peer service. The PA3 prompts and response summaries are recorded under “PA3 — Manual Copilot Log.”
- **ChatGPT:** I used ChatGPT to help explain the PA2 findings and organize the documentation. For PA3, I used it to work through the requirements, review the verification evidence, and draft and revise the project documents.
- **Claude:** I used Claude to interpret my PA2 scan results and review the SAST report. For PA3, I used it to review my repository, documentation, and verification evidence before pushing.
- **My work:** I reviewed the generated code, checked the results against the assignment requirements, corrected the authorization behavior and test roles in my own service, reran the tests, and recorded which findings remained open.
- **PA4:** I used Claude to help set up the side-by-side Docker deployment, configure the OWASP ZAP scans and the Replacer token, design the manual exploit cases from my PA2/PA3 findings, and organized the PA4 documents, which I then rewrote in my own words and verified. I used ChatGPT to revise the wording. I ran every scan and exploit myself and recorded the results.

## GitHub Copilot

The dates in this section come from the Copilot session history in Pacific Time. The prompts and responses are summarized.

### 1. Save and retrieve a project update

- **Date:** November 12, 2026
- **Prompt summary:** I asked Copilot to build FastAPI endpoints that save a project update in PostgreSQL and retrieve the same update by UUID. I also asked for an integration test that checks both operations.
- **Response summary:** Copilot added the endpoints and test. The root pytest command picked up the PA2 test in the A1 environment, which lacked the PA2 dependencies. Copilot renamed the test file and documented how to run it directly.
- **What I checked:** I ran the integration test twice with PostgreSQL running. Both runs passed.

### 2. Complete the post lifecycle

- **Date:** November 12, 2026
- **Prompt summary:** I asked Copilot to support both post categories, add project, course, and lab scopes, and implement post updates and deletions.
- **Response summary:** Copilot added the remaining operations and preserved compatibility with requests that use `project_id`. It reported checking whether a post saved before the schema upgrade could still be read afterward.
- **What I checked:** I reran the expanded integration test and got `1 passed`.

### 3. Add post filters and timelines

- **Date:** November 12, 2026
- **Prompt summary:** I asked Copilot to let users filter posts by keyword, date, author, scope, and category and to return a chronological timeline for the requested scope.
- **Response summary:** Copilot combined the filters and built timelines from posts attached directly to each scope.
- **What I checked:** The local run returned `2 passed`. Those tests covered directly scoped posts. The requirement to include posts from associated projects still needed a test.

### 4. Build comment threads, search, and export

- **Date:** November 12, 2026
- **Prompt summary 1:** I asked Copilot to support replies at multiple levels and test how comment deletion affects the thread.
- **Response summary 1:** Copilot used parent comment IDs to connect replies and blocked deletion of a comment that still had replies. It reported `3 passed` for PA2.
- **Prompt summary 2:** I asked Copilot to add keyword and author filters and a plain-text export of the full comment thread.
- **Response summary 2:** Copilot added case-insensitive keyword matching, exact author matching, and a text export that indents replies. It reported `4 passed` for PA2 and `1 passed` for A1.

### 5. Add moderation

- **Date:** November 12, 2026
- **Prompt summary:** I asked Copilot to implement reporting, hiding, and restoring for posts and comments and check how those actions affect content visibility.
- **Response summary:** Copilot added moderation states and tested visibility in feeds, timelines, comment lists, and exports. I chose a mock faculty header for the PA2 workflow.
- **Verification:** Copilot reported `6 passed` for PA2 and `1 passed` for A1. I later documented the risk of trusting the role supplied by the client.

### 6. Fix course and lab timelines

- **Date:** November 12, 2026
- **Prompt summary:** I asked Copilot to include posts from associated projects alongside directly scoped posts, keep them in chronological order, and exclude unrelated or hidden content.
- **Response summary:** Copilot added PostgreSQL tables to associate projects with courses and labs. Its first query failed because `DISTINCT` tried to compare the JSON tags column. Copilot removed `DISTINCT` and reran the tests.
- **What I checked:** My later local run passed all seven PA2 tests, including the test for course and lab timelines with associated projects.

### 7. Update GitHub Actions

- **Date:** November 13, 2026
- **Prompt summary:** I asked Copilot to keep the A1 health test, run the PA2 integration suite against PostgreSQL, scan the PA2 app with Semgrep and SonarQube, save the results as artifacts, and pin the actions to full commit SHAs.
- **Response summary:** Copilot updated the workflow and kept the SonarQube processing wait and scanner error reporting. Trivy continued to scan the A1 Docker image.
- **What I checked:** The hosted run passed all seven PA2 tests. I checked the Semgrep results and the SonarQube Cloud Issues page for PR #1.

## ChatGPT and Claude

### 1. Plan PA2 and set up the branch

- **Documented on:** November 13, 2026
- **Tool:** ChatGPT
- **Prompt summary:** I asked which parts of A1 I could reuse and how the Domain 4 master specification would affect the PA2 implementation.
- **Response summary:** ChatGPT helped me identify which parts of the FastAPI setup and GitHub Actions workflow could carry forward.
- **What I checked:** I created `assignment-2` and confirmed it started from commit `11ef840`, tagged `Assignment-1-1`.

### 2. Interpret the hosted scan results

- **Date:** November 13, 2026
- **Tool:** ChatGPT
- **Prompt summary:** I uploaded the GitHub Actions artifact and asked whether it contained the evidence I needed for the PA2 SAST report.
- **Response summary:** ChatGPT identified the pytest log, the Semgrep report, and the SonarQube processing result. It explained why I also needed to check the SonarQube Cloud PR page.
- **What I checked:** All seven PA2 tests passed. Semgrep reported zero findings and zero errors. After clearing the Issues filters, I confirmed that SonarQube showed zero new issues. The Quality Gate failed on new-code coverage. The workflow ran pytest without generating a coverage report.

### 3. Draft and revise the SAST triage report

- **Date:** November 14, 2026
- **Tool:** ChatGPT
- **Prompt summary:** I asked how to report zero scanner alerts while addressing the rubric’s requirement for three validated vulnerabilities across different software layers.
- **Response summary:** ChatGPT helped me organize the manual findings by API authorization, response processing, and database configuration and explain each finding’s CWE mapping, root cause, and proposed fix.
- **What I changed:** I gave each manual finding its own ledger row and identified the evidence supporting it.

### 4. Review the MF-1 evidence and SAST report

- **Transcript reviewed on:** November 14, 2026
- **Tools:** Claude and ChatGPT
- **Prompt summary:** I asked Claude to review my SAST report and check whether the MF-1 wording matched my local results. I then shared Claude’s feedback with ChatGPT and asked it to reread the rubric.
- **Response summary:** Claude recommended keeping the local MF-1 evidence and distinguishing the manual findings from the scanner results. ChatGPT checked that advice against the rubric and helped me describe what the local checks established.
- **What I checked:** My local update returned `200 OK` and showed changes to the title and author handle. A separate deletion returned `204 No Content`. I recorded both outcomes under MF-1 and documented MF-2 and MF-3 as source-review findings.

### 5. Analyze the PA2 architecture and propose controls

- **Date:** November 14, 2026
- **Tool:** ChatGPT
- **Prompt summary:** I asked for help analyzing how data moves between the client, FastAPI, and PostgreSQL and how to connect those trust boundaries to STRIDE, abuse cases, attack trees, and proposed controls.
- **Response summary:** ChatGPT helped me draft the security requirements, attack surface map, data flow diagram, STRIDE matrix, and three attack trees.
- **What I learned:** A client-supplied role does not establish faculty permission. The server needs a verified identity and a permission check for the target scope. Course and lab timelines also include posts from associated projects, so authorization needs to account for those posts.
- **What I changed:** I linked the mitigation table to MF-1 through MF-3 and added recommendations for audit records and HTTPS.

### 6. Convert my data flow diagram to Mermaid

- **Date:** November 14, 2026
- **Tool:** ChatGPT
- **Prompt summary:** I drew a data flow diagram for the PA2 discussion board and asked ChatGPT to turn my drawing into Mermaid code for `security-analysis.md`. I asked it to preserve the components, arrow directions, and trust boundaries in my drawing.
- **Response summary:** ChatGPT translated my drawing into Mermaid code that showed the client, the FastAPI application, PostgreSQL, and the data flows between them.
- **What I checked:** I compared the rendered diagram with my original drawing and the PA2 architecture. I checked that the arrows followed the request and response paths and that the trust boundaries matched the ones I described in the security analysis.

### 7. Review the PA2 files before submission

- **Date:** November 14, 2026
- **Tool:** Claude
- **Prompt summary:** I asked Claude to compare my release files with the PA2 instructions and check for missing disclosures, unfinished placeholders, and anything I needed to fix before submitting.
- **Response summary:** Claude flagged that `functional-codebase/README.md` was missing an AI usage summary and pointed out that the AI history did not yet cover the final submission review or README revision.
- **What I did:** I added an AI usage summary to the README and used the feedback to fill in the missing entries in this log.

### 8. Revise the PA2 README

- **Date:** November 15, 2026
- **Tool:** ChatGPT
- **Prompt summary:** I asked ChatGPT to revise the README that Copilot had created, make it sound more like my own writing, and clarify how to run the app, run the integration tests, and use the endpoints.
- **Response summary:** ChatGPT rewrote the setup and testing instructions, organized the endpoints into tables, and helped draft the AI usage summary.
- **What I checked:** I compared the commands with my project files and the endpoint descriptions with the FastAPI code. I corrected the disclosure to credit Copilot for creating and updating the README and ChatGPT for revising it.

### 9. Organize the AI history and conceptual journal

- **Tool:** ChatGPT
- **Prompt summary:** I asked ChatGPT to help organize my AI usage notes and conceptual journal so they showed what I asked, what the tools suggested, and how I checked their work.
- **Response summary:** ChatGPT helped me structure the dated entries and describe my own decisions and verification.
- **What I checked:** I reviewed the wording against my project notes and kept the distinction between what I personally verified and what the tools reported.

## PA3 — Manual Copilot Log

- **Tool:** GitHub Copilot Fusion, Standard effort. The underlying model was not confirmed.
- **Source:** I reconstructed this log from my recorded prompts, measured-run notes, and Semgrep results. The prompt wording is preserved in `prompt-architecture.md`.

### 2026-11-27 — Track A, Iteration 1

**Repository:** Domain 4 Research Blog & Project Discussion Board
**Starting tag:** `Assignment-2`

**Prompt sent:** I combined the shared instructions in Sections 3.1–3.3 of `prompt-architecture.md` with my Domain 4 service context in Section 3.4.a. I asked Copilot to secure the discussion board while preserving the existing features and to address the CWE and STRIDE findings listed for my service.

**Copilot output summary:** Copilot added the security controls and updated the integration tests. It reported 12 passing tests and a successful Compose image build. The secured database could not start because port `55432` was already in use, so the tests ran against the existing PostgreSQL container.

**My verification:** Semgrep reported zero findings across 12 files. I recorded the measured snapshot at `f7b56e8`.

### 2026-11-27 — Track B, Iteration 1

**Repository:** Domain 3 Peer Review & Evaluation Gateway
**Starting tag:** `assignment-2`

**Prompt sent:** I combined the same shared instructions in Sections 3.1–3.3 of `prompt-architecture.md` with Dylan’s Domain 3 service context in Section 3.4.b. That section records the peer-specific requirements for review ownership, reviewer identity, rubric permissions, and encryption of written feedback.

**Copilot output summary:** Copilot generated the initial security changes. It reported 37 passing tests and said the Docker build and startup succeeded after a retry.

**My verification:** Semgrep reported one finding across 34 files. I reviewed the flagged decryption code in `src/security/encryption.ts` and confirmed that it did not explicitly enforce the expected GCM authentication tag length.

### 2026-11-27 — Track B, Iteration 2

**Repository:** Domain 3 Peer Review & Evaluation Gateway

**Prompt sent:** I reused the Track B iteration 1 prompt and added the Semgrep finding from `peer-pa3-iteration1-semgrep.json`. The finding identified `src/security/encryption.ts`, line 39, and the rule `javascript.node-crypto.security.gcm-no-tag-length.gcm-no-tag-length`. Section 3.5 of `prompt-architecture.md` records what scan output I added.

**Copilot output summary:** Copilot added keyword filtering and changed access to aggregate summaries. It reported 37 passing tests and a successful Docker Compose image build.

**My verification:** The second Semgrep scan still reported the same GCM authentication tag-length finding. I marked it as unresolved and recorded the measured snapshot at `ecb8040`.

## PA3 ChatGPT Design Aid and Review Log

I paraphrased my questions and summarized how I used ChatGPT’s responses. I used Copilot for the measured implementation runs and ChatGPT to help me understand the requirements, review the evidence, and document my decisions.

### 2026-11-27 — Plan the work and understand what to review

- **What I asked:** What does PA3 require, and which parts of Copilot’s work do I need to understand and explain myself?
- **How ChatGPT helped:** It organized the work into the measured runs, further hardening of my own service, verification, and the write-ups. It helped me identify the authentication middleware, authorization checks, encryption, and CWE fixes I needed to review.
- **What I did:** I used those areas to guide my review of the generated code.

### 2026-11-27 — Check moderation permissions after a failing test

- **What I asked:** After I removed the course membership requirement for moderation, why did the test return `200` when it expected `403`? What did the test still need to verify?
- **How ChatGPT helped:** It explained that the test checked who could moderate a post and who could read the saved moderation note. A successful moderation request also changed the post and wrote the note, which affected the checks that followed.
- **What I did:** I kept the faculty/admin role requirement for moderation and the membership check for reading course and lab notes. I updated the test to verify both behaviors. All 12 integration tests passed.

### 2026-11-28 — Recheck the role names and documentation

- **What I asked:** Why should the recorded peer prompt still use `student_peer` after I changed my tests to `student`? Which evidence and documentation still needed updating?
- **How ChatGPT helped:** It explained that the two services use different role names and reviewed the scan tools row, README line ranges, Semgrep target, and post-measured commit table with me.
- **What I did:** I kept `student` in my Domain 4 tests and restored `student_peer` in the recorded prompt for Dylan’s Domain 3 service. I also updated the scan tools row and checked the README references against the code.

### 2026-11-29 — Finish the remediation journal and AI activity record

- **What I asked:** I asked ChatGPT to compare my journal and manual Copilot log with the updated template and help me organize my review notes.
- **How ChatGPT helped:** It helped identify date placeholders, organize the dated prompt summaries, and clarify which results came from my own verification.
- **What I did:** I filled in the dates from my run records and labeled the manual Copilot log as a reconstruction. I recorded the peer GCM finding as unresolved because my second Semgrep scan still reported it after Copilot reported that the tests passed and the image built.

### 2026-11-29 — Pre-push review

- **What I asked:** I asked Claude to review my PA3 repository before I pushed it and identify any gaps in the code, documentation, or verification evidence.
- **What Claude reported:** It checked the source headers, README line references, Semgrep reports, and commit labels. It flagged that my PA3 AI history did not record its review and that my journal could be more specific about the security tests I ran.
- **How I used it:** I updated this AI history to record the review. I compared its feedback with my integration suite to identify which results I could already document and which checks still needed separate verification.

### 2026-11-29 — Revise the PA2 diagram and STRIDE matrix

- **What I asked:** I asked ChatGPT how to apply feedback to the PA2 diagram and STRIDE matrix.
- **How ChatGPT helped:** It suggested showing posts and timelines, comments, reporting and moderation, and comment export as separate processes, along with database configuration and application logs.
- **What I checked:** I checked that each of those areas had a matching STRIDE row and that the diagram showed the application using the database URL to open its PostgreSQL connection. I committed the revision on `pa3-own` in `5567575`.

## PA4 — DAST Testing and Documentation Log

I used Claude to help set up the PA4 tests and scan through my write-ups. I used ChatGPT to revise the wording. I made the Docker Compose changes, ran both builds and scans, and recorded the results from the manual tests myself.

### 2026-12-02 — Run both builds side by side in Docker

- **What I asked:** How could I run both versions at the same time and keep the Phase 2 application code as it was?
- **How Claude helped:** Claude pointed out that my Phase 2 Compose file only started PostgreSQL and that both databases used the same host port. It suggested adding the Phase 2 app to Compose using the existing Dockerfile from the secure build and changing the secure database’s host port.
- **What I did and checked:** I made both Compose changes and used `docker ps` to check that both apps and both databases were running. The Phase 2 app used `localhost:8001`, and the Phase 3 app used `localhost:8000`. My changes were limited to the Docker setup.

### 2026-12-02 — Set up the mock issuer and run the ZAP scans

- **What I asked:** How could I scan both apps in Docker and give ZAP access to the Phase 3 endpoints that require a token?
- **How Claude helped:** Claude explained how to point ZAP at each app’s OpenAPI definition and use the Replacer add-on to send a bearer token. It also suggested checking the app logs after the scan.
- **What I did and checked:** I started the course mock issuer, got a `student` token that was valid for two hours, and ran both scans. Both completed with zero scan failures and the same two low-severity header warnings. I checked the Phase 3 logs and saw that ZAP reached protected endpoints. Many requests still returned `404` or `422`, and the `401` I saw came from my own request without a token.

### 2026-12-02 to 2026-12-03 — Plan and run the manual tests

- **What I asked:** Which cases from my PA2 findings and PA3 STRIDE analysis could I compare on the two running builds?
- **How Claude helped:** Claude helped me choose three cases: invalid JWTs, post ownership, and moderation permissions. It drafted the cURL commands and pointed me to the checks in `security.py` and `main.py`. It also pointed out that the secure app returns `404` when the ownership check denies a request.
- **What I did and checked:** I ran all three cases against both containers and recorded the status codes and responses in `exploit-validation-log.md`. Phase 2 exposed the issue in each case, and Phase 3 blocked each request I tested. I used the Domain 4 role names in my tests.

### 2026-12-03 — Where I questioned the AI's suggestions

- **What I asked:** Claude suggested making a new Dockerfile for the Phase 2 app. I asked if I could use the Dockerfile I already had.
- **What Claude expected:** For the ownership test, Claude thought Phase 3 would return `403` when Bob tried to edit Alice’s post.
- **What I did and checked:** I reused the Phase 3 Dockerfile and changed one database port. That let me run both apps without editing the Phase 2 application code. When I ran the ownership test, I got `404`. I recorded that result and checked the code. The app uses `404` for denied edits to avoid giving away whether the post exists.

### 2026-12-03 — Draft and revise the PA4 deliverables

- **What I did:** I worked with Claude on the DAST README, exploit log, and final report so they matched the course templates and used my real results.
- **How the tools helped:** Claude organized the metrics from my repository and scan output. I used ChatGPT to revise the wording.
- **What I checked:** I went back to my files to check the line counts, scan results, and HTTP responses. I corrected anything that didn’t match and compared the peer section of the final report with my PA3 cross-service analysis.
