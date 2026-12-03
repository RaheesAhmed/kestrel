---
name: sqli
description: Test SQL injection with error, boolean and bounded time probes; no data extraction.
roles: [web, analyst]
---

# SQL injection

## Procedure

1. Pick one parameter with a clear baseline response. Record status, length and body
   hash or marker.
2. Error probe: send a single quote and a balanced pair. A database error string or a
   consistent 500 is a candidate, not a finding.
3. Boolean probe: compare a true condition and a false condition with the same syntax.
   Look for a stable difference in body or length across two repetitions.
4. Time probe only if boolean signals are ambiguous and the engagement allows it. Use a
   short delay (1-2 seconds) once per condition; do not stack delays.
5. Stop at proof of injection. Do not enumerate tables, extract data, or write files.

## Evidence

The exact parameter, baseline vs probe request, the response signal, the DBMS inferred
from the error (if any), and the impact. For blind injection, show both conditions and
their repeated results.

## Safety

- GET or the allowed method only. Never `DROP`, `UPDATE`, `INSERT` or stacked queries.
- One probe per hypothesis; no fuzzing wordlists.
- A WAF block page, generic 500 or reflected quote without behavioral change is not
  injection.

## Handoff

Save confirmed issues with `save_finding` after reproduction, severity from data exposure
and authentication required. Call `remember_lesson` for parameters that filter correctly.
