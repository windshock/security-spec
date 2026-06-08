# XSS Security Standard v2 (Structured)

## 1. Core Principles
- **Trust Boundary:** ALL external inputs (Query, Body, Header, DB, API) are UNTRUSTED.
- **Context First:** Identify output context (HTML, Attribute, URL, JS, CSS) before deciding defense.
- **Defense-in-Depth:** CSP is a secondary defense only; safe rendering/sanitization is primary.

## 2. Decision Matrix
| Output Context | Primary Defense | Safe Sink / API | Prohibited Sink |
| :--- | :--- | :--- | :--- |
| **HTML Body** | Text Interpolation | `th:text`, `{{...}}`, `textContent` | `th:utext`, `innerHTML` |
| **HTML Fragment**| Validated Sanitizer | `DOMPurify.sanitize()`, `jsoup.clean()` | Raw assignment |
| **Attribute** | Attr Encoding | `setAttribute(attr, val)` | Inline event handlers |
| **URL/Redirect** | Allowlist Validation| Scheme/Host allowlist check | Direct string concat |
| **JS String** | JS String Encoding | Data attributes (Recommended) | String interpolation |

## 3. Mandatory Verdict Rules
- **CONFIRMED_VULNERABLE:** Prohibited sink used + Untrusted input + No valid defense.
- **FALSIFIED_SAFE:** Verified safe sink used OR Verified sanitizer/validator applied.
- **NOT_ENOUGH_EVIDENCE:** Missing implementation of sanitizer/validator/config.
  - *Note:* Do NOT assume safety based on function/variable names (e.g., `safeHtml`).

## 4. Reference Examples (The Anchors)
### [BAD]
`return "redirect:" + request.getParameter("next");` 
-> **CONFIRMED_VULNERABLE** (Open Redirect/XSS)

### [GOOD]
`if (ALLOW_LIST.contains(path)) return "redirect:" + path;`
-> **FALSIFIED_SAFE** (Validated)

### [EVIDENCE NEEDED]
`String safe = customSanitizer.clean(input); return safe;`
-> **NOT_ENOUGH_EVIDENCE** (Implementation of `customSanitizer` is hidden)
