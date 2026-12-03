---
name: access-control
description: Test IDOR, BOLA and function-level authorization with two identities.
roles: [web, analyst]
---

# Access control

## Preconditions

- Two identities of different privilege, or one identity plus anonymous access.
- Object identifiers obtained legitimately from your own account, not brute-forced.
- The target object type is known: user, order, invoice, file, message.

## Tests

1. Horizontal: request your own object, then the other identity's object with the same
   method. Compare status, body and size. A 200 with different content is the signal.
2. Vertical: request an admin-only function with the low-privilege session. A redirect
   to login is normal; a 200 with admin data is not.
3. Method and path variants: trailing slash, case, version prefix, `X-HTTP-Method-Override`
   only where allowed. Do not enumerate IDs.
4. Unauthenticated replay: remove the cookie and repeat. Distinguish a public object from
   a missing auth check.

## Evidence

For each test: the request as each identity, both responses, the object owner, and the
concrete impact (whose data, what action). State whether the ID is guessable and how it
was obtained.

## Judgment

- A 403/404 difference alone is not a finding; consistent access to another user's data is.
- Public objects are not IDOR.
- Do not modify or delete another user's data. Read-only proof is enough.
