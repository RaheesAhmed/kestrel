---
name: xss
description: Confirm reflected, stored and DOM cross-site scripting with minimal payloads.
roles: [web, analyst]
---

# Cross-site scripting

## Procedure

1. Find a reflection: send a unique marker, not a payload. Note where it lands: HTML
   body, attribute, script block, URL, JSON, or header.
2. Choose the smallest payload that proves execution in that context. Prefer a harmless
   `alert(1)` or equivalent; never target real users or steal data.
3. Confirm the reflection is not encoded or filtered. Change exactly one character
   class at a time to map the filter.
4. For stored XSS, confirm persistence with a fresh GET, then remove or report the test
   artifact if the application allows it.
5. For DOM XSS, identify the source (URL, storage) and sink (`innerHTML`, `eval`,
   `document.write`) in the bundle before claiming exploitability.

## Contexts

- HTML body: `<` and `>` execution.
- Attribute: escape the quote, then use an event handler.
- Script block: string break-out or JSON injection.
- URL/href: `javascript:` scheme where the browser allows it.
- JSON in HTML: `</script>` break-out.

## Impact and evidence

State the executing context, the payload, the response marker, and who can trigger it
(anonymous, self, stored for other users). CSP may block execution; report the missing
CSP separately instead of inflating the XSS finding.

## False positives

- Encoded output that renders literally is not XSS.
- A reflection on a non-executing endpoint (image, JSON consumed as data) needs a sink.
- Do not claim stored XSS without a second request showing persistence.
