---
name: graphql
description: Map GraphQL schemas, test field authorization and avoid query abuse.
roles: [recon, web]
---

# GraphQL

## Discovery

1. Try a benign introspection query at `/graphql` and common API prefixes documented by
   `openapi_scan` or `js_analyze`. If introspection is disabled, note it and move on.
2. Record the endpoint, whether introspection is open, and the root types with
   `remember_asset`.

## Authorization

1. Pick one query and one mutation that return per-user data.
2. Execute as anonymous, then as a low-privilege identity. Compare errors and data.
3. Test node/object lookups by ID as a different identity. Treat consistent access to
   another user's object as a candidate for `analyst`.
4. Do not run expensive nested queries, aliases or batch abuse; one query per check.

## Evidence

Query text, variables, identity used, response data or error, and the impact. Redact
tokens. A schema leak alone is informational; field-level auth bypass is the finding.
