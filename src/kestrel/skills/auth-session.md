---
name: auth-session
description: Test login, session handling, fixation, logout and cookie lifecycle safely.
roles: [web]
---

# Authentication and session testing

## Setup

1. Confirm the login endpoint and required fields from a normal page load or spec.
2. Send the login with `session_request` so Set-Cookie values are stored and reused.
   Use only credentials the engagement provides; never guess or spray passwords.
3. Keep two identities if the engagement allows it: anonymous and one low-privilege
   user. Compare their views of the same resource.

## Checks

- Cookie flags on the session cookie: `Secure`, `HttpOnly`, `SameSite`, scope.
- Session fixation: does a pre-login session ID become authenticated without rotation?
- Logout: is the old cookie still accepted after logout? Test once.
- Response differences: status, body markers, redirect target, `Set-Cookie` on success
  vs failure. Avoid username-enumeration conclusions from timing alone.
- Authorization after login: fetch objects owned by the other identity and compare.
- Password reset and MFA flows: only if in scope and methods are allowed; never send
  messages to real users.

## Evidence

For each check: request (redacted), response status and marker, expected secure
behavior, impact. A cookie-flag gap is low or informational unless chained with another
issue. Call `remember_lesson` when a flow is blocked or requires a prerequisite.
