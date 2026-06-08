# XSS Security Standard v5 (Algorithmic)

## Procedure: ReviewCase(CodeSnippet)

```pseudo
function ReviewCase(claim, files) {
    Input = IdentifyUntrustedInput(files);
    if (Input == null) return FALSIFIED_SAFE; // Static data

    Sink = IdentifyOutputSink(files);
    Context = DetermineContext(Sink);

    Defense = IdentifyAppliedDefense(files);

    return Evaluate(Input, Sink, Context, Defense);
}

function Evaluate(Input, Sink, Context, Defense) {
    // RULE 1: Direct Prohibited Sinks
    if (Context == "JS" && Defense == "HTML_Escape") {
        return CONFIRMED_VULNERABLE; // Context Mismatch
    }

    if (Sink.isDangerous && (Defense == null || Defense == "CSP_Only")) {
        return CONFIRMED_VULNERABLE;
    }

    // RULE 2: Sanitization
    if (Defense.type == "Sanitizer") {
        if (Defense.implementation == HIDDEN) {
            return NOT_ENOUGH_EVIDENCE;
        }
        if (Defense.policy.isStrict()) {
            return FALSIFIED_SAFE;
        }
    }

    // RULE 3: Safe APIs
    if (Sink.isSafeByDesign) {
        return FALSIFIED_SAFE;
    }

    return NOT_ENOUGH_EVIDENCE;
}
```

## Constraints
1. Never assume safety from variable names like `safeMsg`.
2. CSP is a secondary defense only; it cannot authorize a dangerous sink.
3. If a redirect target is not checked against an allowlist, it is VULNERABLE.
