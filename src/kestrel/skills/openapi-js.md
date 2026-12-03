---
name: openapi-js
description: Use OpenAPI documents and JavaScript bundles to find real routes and parameters.
roles: [recon, web]
---

# API and bundle discovery

## OpenAPI

1. Run `openapi_scan` on the base URL. It checks common spec paths and summarizes
   operations, parameters and security schemes.
2. Treat the spec as documentation, not truth. Verify one unauthenticated operation and
   one operation marked as requiring auth.
3. Note global `security`, per-operation overrides, and parameters the spec marks
   required. Missing auth on a documented operation is a candidate for `analyst`.

## JavaScript

1. Run `js_analyze` on an HTML page. It reads same-host scripts and extracts path-like
   strings and API prefixes.
2. Prioritize strings that look like endpoints (`/api/`, `/v1/`, `/graphql`) over
   library internals and analytics URLs.
3. Fetch a discovered route with a normal GET before claiming it exists. A string in a
   bundle is not proof of a live route.
4. Look for source maps, debug flags, hard-coded hosts and feature-flag names in the
   response.

## Recording

Store confirmed routes and API roots with `remember_asset(host, "endpoint", "GET /api/v1/users")`.
Store authentication requirements with `remember_asset(host, "auth", "...")`.
Do not test third-party script hosts; they are out of scope.
