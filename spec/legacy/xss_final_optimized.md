# XSS Security Standard v6 (Final Optimized)

## [SECTION 1] Data Matrix: Context & Sinks
| Context | Dangerous Sinks (PROHIBITED) | Safe APIs (ALLOWED) | Required Defense |
| :--- | :--- | :--- | :--- |
| **HTML_BODY** | `th:utext`, `innerHTML`, `document.write` | `th:text`, `textContent`, `[[...]]` | HTML Entity Encoding |
| **HTML_ATTR** | `on*` (events), `src`, `href`, `style` | `setAttribute(safe_attr, ...)` | Attr Encoding + Quotes |
| **JS_SCRIPT** | `<script>`, `eval`, `setTimeout(string)` | `data-*` attributes + `JSON.parse` | JS String Escape (Avoid) |
| **URL_LINK** | `window.location`, `router.push`, `href` | Validated relative paths | Scheme/Host Allowlist |
| **FRAGMENT** | Raw HTML injection strings | `DOMPurify.sanitize()`, `jsoup.clean()`| Verified Sanitizer Policy |

## [SECTION 2] Execution Logic: Verdict Algorithm
```pseudo
function Judge(Case) {
    if (Case.Source != UNTRUSTED) return FALSIFIED_SAFE;
    
    // 1. Sink Check
    if (Case.Sink NOT IN DangerousSinks && Case.Sink IN SafeAPIs) return FALSIFIED_SAFE;

    // 2. Defense Mismatch Check
    if (Case.Context == "JS" && Case.Defense == "HTML_Escape") return CONFIRMED_VULNERABLE;
    
    // 3. Primary vs Secondary Defense
    if (Case.Defense == "CSP_Only" || Case.Defense == "WAF_Only") {
        if (Case.Sink IN DangerousSinks) return CONFIRMED_VULNERABLE;
    }

    // 4. Sanitization Verification
    if (Case.Defense.type == "Sanitizer") {
        if (Case.Defense.implementation == HIDDEN) return NOT_ENOUGH_EVIDENCE;
        if (Case.Defense.policy.isStrict()) return FALSIFIED_SAFE;
    }

    // Default for missing proof
    return NOT_ENOUGH_EVIDENCE;
}
```

## [SECTION 3] Mandatory Constraints
1. **Name Neutrality:** Names like `safeHtml` or `sanitizedQuery` provide ZERO proof.
2. **Hidden Policy:** If a sanitizer's allowlist/policy is not visible, verdict MUST be `NOT_ENOUGH_EVIDENCE`.
3. **Strictness:** When in doubt between SAFE and EVIDENCE_NEEDED, choose EVIDENCE_NEEDED.
