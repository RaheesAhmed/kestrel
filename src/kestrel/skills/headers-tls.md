---
name: headers-tls
description: Read HTTP response headers, cookies, caching and security policy gaps accurately.
roles: [recon]
---

# HTTP headers and transport posture

## Procedure

1. `check_scope` the host. Send `HEAD` first; fall back to `GET` if the server rejects
   HEAD or returns an empty header set.
2. Capture the status line, `server`, `x-powered-by`, `via`, `alt-svc`, and any CDN
   markers. Distinguish origin behavior from edge behavior.
3. Record only headers that are actually present. Absence of a header is a finding only
   when the response type makes it relevant.

## Security header checks

- `strict-transport-security`: present on HTTPS, `max-age` meaningfully long, includes
  subdomains only if every subdomain is HTTPS.
- `content-security-policy`: present on HTML; note `unsafe-inline`, `unsafe-eval`, `*`,
  and missing `object-src`/`base-uri`. Do not call a weak policy a vulnerability by
  itself.
- `x-content-type-options: nosniff`, `x-frame-options` or CSP `frame-ancestors`,
  `referrer-policy`, `permissions-policy`.
- Cookie attributes: `Secure`, `HttpOnly`, `SameSite`, `Domain`, `Path`, lifetime.
  A session cookie without `Secure` or `HttpOnly` is a real observation.

## Evidence

Report as a table of header -> value -> assessment. Quote the exact value. State whether
the header comes from the origin or a proxy. Store confirmed stack facts with
`remember_asset(host, "tech", "...")`.

## Pitfalls

- A missing header on a JSON API may be irrelevant; check an HTML response.
- A 403 or WAF challenge page is not the application's normal header set. Say so.
- Do not infer TLS version or cipher from an `alt-svc` header; it advertises HTTP/3.
