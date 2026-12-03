---
name: false-positive-triage
description: Kill false positives with artifact checks, baselines and intended-behavior review.
roles: [analyst, web]
---

# False-positive triage

## Restate the claim

One sentence: actor, action, asset, outcome. If you cannot state all four, the claim is
not testable yet.

## Reproduce

1. Rebuild the exact request from the candidate evidence. If it is missing, request it.
2. Send it twice. Confirm the signal is stable, not a cache miss or load balancer
   difference.
3. Compare against a baseline with the condition removed. Change one variable only.

## Artifact checks

- WAF or CDN block page, challenge, or rate-limit page dressed as application output.
- Generic 500 with a framework debug page that never reaches the vulnerable code path.
- Reflected input that is encoded or never reaches an executing sink.
- Tool-rendered markup mistaken for server output.
- Default or sample content from a different host or path.

## Intended behavior

Check documentation, a public spec, or a second endpoint. Admin-only access, public
objects, and expected redirects are not vulnerabilities.

## Verdict

State confirmed, likely, or informational, and name the criterion. If rejected, call
`remember_lesson` with category `false_positive` and one line describing why, so the
claim is not retested next session.
