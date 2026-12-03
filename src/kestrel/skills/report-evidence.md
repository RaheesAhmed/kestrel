---
name: report-evidence
description: Write a report from ledger findings with reproducible evidence and honest coverage.
roles: [reporter]
---

# Report and evidence

## Structure

1. Scope and method: engagement, hosts, window, in/out of scope.
2. Executive summary: headline risk in three sentences, no jargon.
3. Findings by severity: title, severity, asset, evidence, impact, remediation.
4. Coverage and limitations: what was tested, what was not, why.
5. Prioritized remediation: fix-first order with effort rationale.

## Evidence blocks

For each finding, include a fenced block with the request and the response signal:

```http
GET /api/orders/1002 HTTP/1.1
Host: app.example.test
Cookie: [redacted]
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"order_id": 1002, "owner": "other-user"}
```

Show only the lines that prove the claim. Redact cookies, tokens and personal data, and
keep enough detail for an internal engineer to reproduce.

## Rules

- Use only ledger findings; never add, merge or embellish.
- Do not imply coverage you did not have.
- Name the control and the acceptance test, not a slogan.
- Call `recall_memory` for prior context on hosts before writing limitations.
- Write with `write_report`, then return the path and a five-line summary.
