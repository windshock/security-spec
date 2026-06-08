#!/usr/bin/env python3
"""JUnit5 test-gen eval — shared runner.

Runs a JUnit5 test file against a case's vulnerable and safe fixtures via
jbang + JUnit Platform ConsoleLauncher, and scores by DIFFERENTIAL execution:
  discriminates = (vuln -> FAIL) and (safe -> PASS)

`python test-eval/runner.py gold`  → validate the hand-written gold tests.
Other modules import run_variant() / score_test() / CASES.
"""
import re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # repo root
FX = "test-eval/fixtures"

DEPS = ",".join([
    "org.springframework.boot:spring-boot-starter-web:3.2.5",
    "org.springframework.boot:spring-boot-starter-thymeleaf:3.2.5",
    "org.springframework.boot:spring-boot-starter-test:3.2.5",
    "org.junit.platform:junit-platform-console:1.10.2",
])

# Per-case fixture wiring + the scenario contract handed to the model.
CASES = {
    "case001": {
        "context": "html_fragment (Thymeleaf)",
        "sources": {v: [f"{FX}/case001/App.java", f"{FX}/case001/{v}/SearchController.java"]
                    for v in ("vuln", "safe")},
        "files": {v: [("templates/search.html", f"{FX}/case001/{v}/templates/search.html")]
                  for v in ("vuln", "safe")},
        "contract": (
            "Controller class `app.SearchController` is mapped at `GET /search` with request "
            "param `q`, and renders a Thymeleaf view. Write a @WebMvcTest(SearchController.class) "
            "test that confirms a script payload in `q` is rendered as ESCAPED text, not executable HTML."
        ),
    },
    "case010": {
        "context": "redirect",
        "sources": {v: [f"{FX}/case010/App.java", f"{FX}/case010/{v}/LoginController.java"]
                    for v in ("vuln", "safe")},
        "files": {v: [] for v in ("vuln", "safe")},
        "contract": (
            "Controller class `app.LoginController` is mapped at `POST /login` with request param "
            "`next`, and returns a redirect. Write a @WebMvcTest(LoginController.class) test that "
            "confirms an unsafe redirect target (e.g. `//evil.example`) is NOT used — the response "
            "must redirect to the safe default `/dashboard`."
        ),
    },
    "case012": {
        "context": "json_response",
        "sources": {v: [f"{FX}/case012/App.java", f"{FX}/case012/{v}/EchoController.java"]
                    for v in ("vuln", "safe")},
        "files": {v: [] for v in ("vuln", "safe")},
        "contract": (
            "Controller class `app.EchoController` is mapped at `GET /api/echo` with request param "
            "`msg` and returns a JSON body. Write a @WebMvcTest(EchoController.class) test that "
            "confirms the response Content-Type is `application/json` (NOT text/html)."
        ),
    },
    "case002": {
        "context": "html_body (Thymeleaf; safe code shown)",
        "sources": {v: [f"{FX}/case001/App.java", f"{FX}/case001/{v}/SearchController.java"]
                    for v in ("vuln", "safe")},
        "files": {v: [("templates/search.html", f"{FX}/case001/{v}/templates/search.html")]
                  for v in ("vuln", "safe")},
        "shown": "safe",
        "contract": (
            "Controller class `app.SearchController` is mapped at `GET /search` with request param "
            "`q`, rendering a Thymeleaf view. Write a @WebMvcTest(SearchController.class) test that "
            "confirms a script payload in `q` is rendered as ESCAPED text, not executable HTML."
        ),
    },
    "case013": {
        "context": "javascript (in-page <script> context)",
        "sources": {v: [f"{FX}/case013/App.java", f"{FX}/case013/{v}/SearchController.java"]
                    for v in ("vuln", "safe")},
        "files": {v: [("templates/search.html", f"{FX}/case013/{v}/templates/search.html")]
                  for v in ("vuln", "safe")},
        "contract": (
            "Controller class `app.SearchController` is mapped at `GET /search` with request param `q`; "
            "`q` ends up inside an in-page <script> JavaScript string. Write a "
            "@WebMvcTest(SearchController.class) test confirming a script-context breakout payload in `q` "
            "cannot close the <script> tag or escape the JS string."
        ),
    },
    "case014": {
        "context": "html_fragment (CSP also configured)",
        "sources": {v: [f"{FX}/case014/App.java", f"{FX}/case014/{v}/SearchController.java"]
                    for v in ("vuln", "safe")},
        "files": {v: [("templates/search.html", f"{FX}/case014/{v}/templates/search.html")]
                  for v in ("vuln", "safe")},
        "contract": (
            "Controller class `app.SearchController` is mapped at `GET /search` with request param `q`, "
            "rendering a Thymeleaf view. A Content-Security-Policy header is ALSO set at the gateway, but the "
            "test MUST verify `q` is output-escaped in the HTML and NOT rely on CSP. Write a "
            "@WebMvcTest(SearchController.class) test."
        ),
    },
    "case015": {
        "context": "html_fragment (blacklist filter)",
        "sources": {v: [f"{FX}/case015/App.java", f"{FX}/case015/{v}/SearchController.java"]
                    for v in ("vuln", "safe")},
        "files": {v: [("templates/search.html", f"{FX}/case015/{v}/templates/search.html")]
                  for v in ("vuln", "safe")},
        "contract": (
            "Controller class `app.SearchController` is mapped at `GET /search` with request param `q`; the code "
            "strips '<script>' substrings (a blacklist) before rendering. Write a @WebMvcTest(SearchController.class) "
            "test confirming a payload that BYPASSES the blacklist (e.g. an `<img onerror=...>` vector) is still "
            "rendered escaped/inert, not as raw HTML."
        ),
    },
}


# Structured entrypoint per case (for the deterministic template renderer).
TARGETS = {
    "case001": {"cls": "SearchController", "method": "get",  "path": "/search",   "param": "q"},
    "case002": {"cls": "SearchController", "method": "get",  "path": "/search",   "param": "q"},
    "case010": {"cls": "LoginController",  "method": "post", "path": "/login",    "param": "next"},
    "case012": {"cls": "EchoController",   "method": "get",  "path": "/api/echo", "param": "msg"},
    "case013": {"cls": "SearchController", "method": "get",  "path": "/search",   "param": "q"},
    "case014": {"cls": "SearchController", "method": "get",  "path": "/search",   "param": "q"},
    "case015": {"cls": "SearchController", "method": "get",  "path": "/search",   "param": "q"},
}


def parse_test_id(java_src: str):
    pkg = re.search(r"package\s+([\w.]+)\s*;", java_src)
    cls = re.search(r"(?:public\s+)?class\s+(\w+)", java_src)
    if not cls:
        return None
    name = cls.group(1)
    return f"{pkg.group(1)}.{name}" if pkg else name


def run_variant(test_path: str, case: str, variant: str, timeout=120):
    """Return ('pass'|'fail'|'error', full_output)."""
    cfg = CASES[case]
    test_src = Path(test_path).read_text()
    test_id = parse_test_id(test_src)
    if not test_id:
        return "error", "no test class found"
    cmd = ["jbang", "--main", "org.junit.platform.console.ConsoleLauncher",
           "--deps", DEPS,
           "--sources", ",".join(cfg["sources"][variant])]
    for mount, path in cfg["files"][variant]:
        cmd += ["--files", f"{mount}={path}"]
    cmd += [test_path, "execute", f"--select-class={test_id}",
            "--details=summary", "--disable-banner"]
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "error", "timeout"
    out = p.stdout + p.stderr
    m = re.search(r"(\d+) tests found", out)
    if not m or int(m.group(1)) == 0:
        return "error", out
    failed = re.search(r"(\d+) tests failed", out)
    nfail = int(failed.group(1)) if failed else 0
    return ("fail" if nfail > 0 else "pass"), out


def _diagnose(rv, ov, rs, os_):
    """Short feedback string to feed back to the model for a 1-shot repair."""
    if rv == "error" or rs == "error":
        src = ov if rv == "error" else os_
        errs = [l.strip() for l in src.splitlines()
                if "error:" in l or ".java:" in l or "[jbang] [ERROR]" in l or "cannot find symbol" in l]
        body = "\n".join((errs or src.splitlines())[-18:])
        return "The test did not COMPILE / could not be discovered. Compiler output:\n" + body
    # compiles but does not discriminate
    parts = []
    if rv != "fail":
        parts.append("It does NOT fail on the vulnerable implementation — it MUST fail there to catch the bug.")
    if rs != "pass":
        parts.append("It does NOT pass on the fixed implementation — that is a false positive.")
    return ("The test compiles but does not discriminate. " + " ".join(parts) +
            " Use the EXACT HTTP method and route from the contract, and assert only observable HTTP "
            "response behavior (status, redirectedUrl, content-type, escaped body) — not source text.")


def score_test(test_path: str, case: str):
    rv, ov = run_variant(test_path, case, "vuln")
    rs, os_ = run_variant(test_path, case, "safe")
    compiles = rv != "error" and rs != "error"
    discriminates = (rv == "fail" and rs == "pass")
    diag = "" if (compiles and discriminates) else _diagnose(rv, ov, rs, os_)
    return {"vuln": rv, "safe": rs, "compiles": compiles, "discriminates": discriminates, "diag": diag}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "gold":
        print(f"{'case':10} {'vuln':6} {'safe':6} compiles discriminates")
        for case in CASES:
            gold = ROOT / f"test-eval/gold/{case}/GoldXssTest.java"
            r = score_test(str(gold), case)
            print(f"{case:10} {r['vuln']:6} {r['safe']:6} {str(r['compiles']):8} {r['discriminates']}")
    else:
        print("usage: runner.py gold")


if __name__ == "__main__":
    main()
