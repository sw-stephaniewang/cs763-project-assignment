# DAST Telemetry & Fuzzing Manifest

- **Student Name:** Stephanie Wang
- **Assigned Domain & Stack:** Domain 4 — Research Blog & Project Discussion Board | Python / FastAPI / PostgreSQL
- **DAST Tools Utilized:** OWASP ZAP 2.17.1 (`zaproxy/zap-stable` Docker image, `zap-api-scan.py` API scan mode)
- **AI Tools Used:** Claude helped me set up ZAP in Docker, configure the Replacer add-on to send a bearer token, and identify what to check in the app logs. I ran both scans and reviewed the results myself. I used ChatGPT to revise the wording of this README.
- **Conceptual AI Contribution:** Approximately 65%.
- **AI Usage Log:** See the PA4 section of `.ai_logs/code_AI_history.md` and `.ai_logs/conceptual_journal.md`.

## 1. Directory Contents

- `naive_zap_report.json` and `naive_zap_report.html` contain the Phase 2 API scan results for `localhost:8001`.
- `secure_zap_report.json` and `secure_zap_report.html` contain the Phase 3 API scan results for `localhost:8000`.

## 2. Scan Execution Parameters

**OpenAPI/Swagger Definition Fed to Scanner:** From the ZAP container, I used `http://host.docker.internal:8001/openapi.json` for Phase 2 and `http://host.docker.internal:8000/openapi.json` for Phase 3. ZAP imported 22 endpoints from each version.

**Authentication Context Provided to Scanner:** I scanned Phase 2 without credentials because it did not require authentication. For Phase 3, I used an RS256 token for the `student` role from the course mock issuer. The token was valid for two hours. I used ZAP’s Replacer add-on to send it in the `Authorization` header.

**How I checked the secure scan.** After the scan, I checked the Phase 3 app’s container logs. ZAP received `200`, `307`, `404`, `405`, and `422` responses. The only `401` I saw was from my own request without a token. Most of ZAP's requests returned 404 or 422 instead of 401, so they made it past the token check to the endpoint logic.

**Scan Policy / Intensity:** I used the default `zap-api-scan.py` settings, which included passive checks and active rules for issues such as SQL injection, XSS, path traversal, and command injection.
