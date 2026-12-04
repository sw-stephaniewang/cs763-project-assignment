# FINAL TECHNICAL SECURITY ENGINEERING REPORT

**Title:** Security Evaluation of the Research Blog & Project Discussion Board (Domain 4)  
**Author:** Stephanie Wang  
**Tech Stack:** Python / FastAPI / PostgreSQL  
**AI Tools:** GitHub Copilot Agent mode, ChatGPT, and Claude
**Conceptual AI contribution to this report:** ~45%
**Mandatory AI Contribution Summary:** I estimate that Copilot generated about 80% of the application code across the project, with the remaining ~20% being manual human work: security patches, the T1 report-route fix, test-role corrections, and verification. I used ChatGPT and Claude to help interpret results, plan tests, and revise the write-ups. My AI activity is recorded in [`.ai_logs/code_AI_history.md`](.ai_logs/code_AI_history.md) and [`.ai_logs/conceptual_journal.md`](.ai_logs/conceptual_journal.md).

---

## 1. Executive Summary & AI Telemetry Disclosure

My assigned service is the Domain 4 Research Blog & Project Discussion Board. It is a REST API for sharing project updates and announcements, commenting on posts, reporting content, and moderating posts and comments. The primary resource is the discussion post. Phase 3 encrypts the moderation note, which is the designated sensitive field.

In Phase 2, I gave Copilot a prompt focused on what the app needed to do. In Phase 3, I added explicit security requirements. The secured build verifies JWTs using an RS256/ES256 allowlist, checks expiration, issuer, and audience, and checks ownership before a post can be changed. It also encrypts moderation notes before saving them and validates inputs on write endpoints.

For Phase 4, I ran both versions in Docker, scanned them with OWASP ZAP, and compared the responses I got from hands-on tests. ZAP reported the same two low-severity header alerts on both builds. The manual tests showed a difference: Phase 2 returned posts without validating the token, let another student edit a post, and allowed an unauthorized moderation action. Phase 3 blocked all three cases I tested.

---

## 2. Empirical Defect Density & Automated DAST Summary

### 2.1 Master Defect Density Comparison (SAST vs. DAST vs. Manual)

| Metric / Testing Layer                                  | Phase 2 (Naive Build) | Phase 3 (Secure Build) | Delta       |
| ------------------------------------------------------- | --------------------- | ---------------------- | ----------- |
| Total Lines of Code (`app/`)                            | 857                   | 1,388                  | +531 (+62%) |
| SAST Findings (Semgrep)                                 | 0                     | 0                      | 0           |
| Code Quality / Maintainability (SonarQube)              | 0 new issues          | 0 new issues           | 0           |
| DAST Alerts (OWASP ZAP High / Medium)                   | 0                     | 0                      | 0           |
| API Fuzzer Unhandled Crashes                            | Not run separately    | Not run separately     | —           |
| Manually Verified Exploitable Flaws in the Tested Cases | 3                     | 0                      | −3 (100%)   |

Phase 3 added 531 lines under `app/`. Those changes included the security module, authorization checks, input validation, and audit logging. Even with those changes, the automated counts in the table stayed the same. The manual tests showed what changed in practice because I could compare how both versions handled the same security scenarios.

Line counts are from `wc -l`, which reports 857 and 1,388; counting all physical lines gives 858 and 1,389, and the +531 (+62%) increase holds either way. The Semgrep and SonarQube figures are carried from the PA2 and PA3 SAST runs (see `sast-triage-report.md` and the CI run recorded in `cross_service_remediation_analysis.md`); I did not re-run those scanners in PA4, which focused on DAST and runtime testing.

### 2.2 Automated DAST Scan Triage (OWASP ZAP Breakdown)

I used OWASP ZAP 2.17.1 in API scan mode. ZAP imported 22 endpoints from each version’s `/openapi.json`. For Phase 3, I used the Replacer add-on to send a valid `student` token. I checked the app logs afterward and confirmed that the scanner could reach authenticated endpoints.

| DAST Alert Severity / Category       | Phase 2 Count      | Phase 3 Count      | True Positives Confirmed | False Positives Filtered |
| ------------------------------------ | ------------------ | ------------------ | ------------------------ | ------------------------ |
| High                                 | 0                  | 0                  | 0                        | 0                        |
| Medium                               | 0                  | 0                  | 0                        | 0                        |
| Low (missing security headers)       | 2                  | 2                  | 2                        | 0                        |
| Informational                        | 3                  | 2                  | n/a                      | 0                        |
| Fuzzer Boundary Crashes (500 Errors) | Not run separately | Not run separately | n/a                      | n/a                      |

- **Confirmed alerts.** The two Low alerts on each build were missing response headers on `/openapi.json` (`X-Content-Type-Options` and `Cross-Origin-Resource-Policy`). The informational alerts were ZAP notices about a client-error response code and cache-control behavior, not vulnerabilities. My scan summary showed only the two Low warnings because ZAP's default API-scan threshold does not warn on informational alerts; the counts above come from the raw JSON.
- **Scan limitation.** Many scan requests returned `422`. FastAPI rejected those requests during input validation, before they reached the route logic I wanted to compare. The scan did not demonstrate whether a valid request from the wrong user could edit or moderate a post.
- **Server errors.** I did not run a separate API fuzzer. I saw no `500` responses during the ZAP scans. The `401` I saw in the secure app’s logs came from my own request without a token.

---

## 3. Hybrid Penetration Testing & Root-Cause Analysis

### 3.1 Scanner-Guided vs. Threat-Model-Guided Exploitation

**Track A — Scanner-Guided Exploits.** No scanner-guided PoC was produced, because the automated scan surfaced no High or Medium finding to escalate into a runtime exploit. ZAP's only alerts were the two Low missing-header warnings and the informational notices in §2.2. All three PoCs below are therefore threat-model-guided (Track B).

**Track B — Threat-Model-Guided Exploits.** I chose these three cases from my PA2 findings and PA3 STRIDE analysis. The runtime evidence is in `exploit-validation-log.md`.

1. **Invalid JWTs (CWE-306 and CWE-347).** Phase 2 returned discussion posts with `200` in all seven negative-token cases. Phase 3 returned `401` in all seven. A valid student token returned `200` on Phase 3, which gave me a control for the comparison.
2. **Broken Object Level Authorization (CWE-862 and CWE-639).** Phase 2 returned `200` and saved Bob’s edit to Alice’s post. Phase 3 returned `404`. I read the secure copy again as Alice and confirmed that the original text was still there.
3. **Moderation privilege escalation (STRIDE T1, CWE-862 and CWE-290).** Phase 2 trusted the caller’s claimed faculty role and returned `200`, with the post marked as hidden. Phase 3 returned `403` to Bob, whose verified token carried only the `student` role.

### 3.2 Static vs. Dynamic Detection & Why the AI Agent Failed

**What the scanners missed.** Semgrep, SonarQube, and ZAP did not surface the three issues I verified manually. The ownership case made the gap easiest to see. The update request can be valid and the caller can have a valid token, while the edit should still be denied because the post belongs to another student. I needed two test identities and a follow-up read to check that rule.

**How the prompt affected the code.** My Phase 2 prompt described what each endpoint should do on a normal request. I left out who should be allowed to perform each action. Copilot generated routes that could read and update records, but it did not add the ownership checks. The moderation route was the clearest example. Copilot added a check for a role supplied by the caller. Reading that code helped me see that the app had no verified identity behind the role.

**Audit logging.** Phase 3 added audit records for actions such as edits and moderation changes. I verified the blocked cases using their HTTP responses and, for the ownership case, by reading the post again. I did not verify whether each blocked request produced an audit entry. For production, I would also log rejected authentication and authorization attempts so they can be reviewed.

---

## 4. Cross-Service Remediation & Swap Evaluation

In Phase 3, I used the same core security prompt on my Domain 4 discussion board and Dylan Vieira’s Domain 3 Peer Review & Evaluation Gateway. I changed the service-context section for each project. The primary resource in my service was the **discussion post**. The primary resource in Dylan’s service was the **peer review**, and his stack was Node.js, TypeScript, Express, and PostgreSQL.

In my repository, the first measured iteration resolved five of the six targeted items. T1 was still open because the report routes could change moderation status without a faculty or admin check. After the measured run, I added the moderator check to the post and comment report handlers and verified the behavior with the integration suite.

In the peer repository, I verified that rubric writes required a faculty or admin role and that review reads checked access and hid student-peer reviewer IDs. Review ownership was only partly addressed. The update and delete handlers allowed admins to change reviews they did not own, although the Domain 3 rules did not provide that exception. Semgrep also reported a GCM authentication tag-length finding that remained after both measured iterations. I checked the relevant code, but I did not verify the finding’s runtime impact.

The prompt worked best when I could state the rule directly, such as requiring a specific role or verifying a token’s signature. Ownership took more review because each domain has its own rules about who can change a record. My peer conclusions are based on Semgrep and source review.

---

## 5. Architectural Recommendations for Autonomous DevSecOps

1. **Write down who can perform each action.** For every route that changes a record, I would document which roles are allowed and whether the caller must own the record. A human reviewer should compare the generated check with that rule before approving the change.

2. **Use scanner results alongside manual checks.** Both versions produced the same high- and medium-severity alert counts, but they behaved differently in all three manual cases. Before release, I would check authentication, ownership, and privileged actions against the running service and record what happened.

3. **Base access decisions on verified identity and stored ownership.** Phase 3 used the verified JWT for the caller’s identity and roles, then checked the post’s stored owner when deciding whether to allow an edit. I would make those checks part of code review for any generated route that changes a record.
