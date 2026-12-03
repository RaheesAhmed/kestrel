---
name: recon-surface
description: Map hosts, routes, technologies and auth entry points without guessing.
roles: [recon]
---

# Surface mapping

## Procedure

1. Confirm scope. Resolve A, AAAA, CNAME, MX, TXT and NS with `dns_lookup`. Note CDNs and
   third parties; their hosts are out of scope.
2. Fetch `/` and follow the redirect chain manually with `http_request`. Record each
   status, location and final host.
3. Fetch only referenced discovery files: `/robots.txt`, `/sitemap.xml`,
   `/.well-known/security.txt`. Do not brute-force paths.
4. Run `openapi_scan` when the stack suggests an API. Run `js_analyze` on HTML that
   references bundles.
5. Fingerprint from headers, cookies, asset paths, meta tags and error shapes. State a
   version only when the server discloses it.

## What matters

- Authentication entry points: login, register, password reset, API keys, OAuth.
- API roots and versions: `/api`, `/v1`, `/graphql`, `/rest`.
- Upload and import surfaces, admin-looking routes that are actually linked.
- Trust boundaries: which host sets cookies, which host serves the API.

## Output

A compact map: hosts, addresses, stack, notable headers/cookies, routes with status,
and the three most promising areas for `web` with a reason each.

Persist durable facts with `remember_asset` (`tech`, `endpoint`, `auth`, `note`).
A 404 on a guessed path is noise; never report it as an asset.
