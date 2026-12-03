---
name: csrf
description: Test cross-site request forgery on state-changing endpoints without causing damage.
roles: [web, analyst]
---

# Cross-site request forgery

## Preconditions

- A state-changing action that relies on ambient credentials (cookies).
- The action is in scope and `confirm_methods` approval is available.

## Checks

1. Capture a legitimate state-changing request from your own session.
2. Remove the CSRF token, keep the cookie: is the action accepted?
3. Change the token to a random value: is it accepted?
4. Send the request with `Content-Type: text/plain` or a form encoding the server may
   still parse. Note which variants the server accepts.
5. Check `SameSite` on the session cookie. `Lax`/`Strict` reduce exploitability; a
   missing attribute does not by itself prove CSRF.

## Impact

State the action performed, the victim role needed, and whether the attacker can deliver
the request cross-site. Use the smallest reversible action for proof; never delete data
or change real user settings.

## Evidence

Legitimate request, modified request, response for accepted and rejected variants, cookie
attributes. If tokens are enforced, call `remember_lesson` with the endpoint and the
enforcement detail.
