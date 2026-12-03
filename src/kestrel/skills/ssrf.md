---
name: ssrf
description: Test server-side request forgery within scope without touching internal services.
roles: [web, analyst]
---

# Server-side request forgery

## Candidates

Parameters that take a URL or host: `url`, `uri`, `next`, `redirect`, `image`, `webhook`,
`feed`, `proxy`, `callback`, plus import-by-URL and PDF/screenshot features.

## Procedure

1. Use a URL on an in-scope host you control or a benign external echo service permitted
   by the engagement. Prove the server made the request (callback hit, response body).
2. Test scheme and parser handling with the same host: uppercase, userinfo (`@`), trailing
   dot, decimal IP, IPv6 forms. Stop when the parser accepts or rejects consistently.
3. Do not request cloud metadata addresses, internal admin panels, or other tenants.
   Loopback and private ranges are blocked unless the scope explicitly allows them.
4. For redirect-based SSRF, show the server follows a redirect to the second host.

## Evidence

The parameter, the exact value, the observable server-side effect (callback, timing,
body), and the network position of the server. A reflected URL that the client fetches is
not SSRF.

## Pitfalls

- DNS rebinding claims need a controlled resolver and repeated proof; do not speculate.
- A generic error from a URL fetcher is not proof of a request.
- Report blind SSRF as likely unless a callback confirms it.
