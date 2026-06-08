#!/usr/bin/env python3
"""JS/Jest differential runner + deterministic Jest renderer (DOM + React).

Mirrors runner.py/render_junit.py for the JS side. Model emits intent
(payload + check_type); renderer makes a Jazzer.js-compatible Jest test; the
harness runs it against vuln/safe impls via `jest` and scores by exit code.

`python test-eval/runner_js.py selftest`  → canonical intents, expect all discriminate.
"""
import shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "test-eval/js"

CHECK_TYPES = {"dom_inert", "url_safe_scheme", "react_no_payload"}

# scenario -> kind + entrypoint + scaffold + fixtures dir + contract
JS_CASES = {
    "domresult": {  # 007/008
        "kind": "dom", "entry": "renderResult", "setup": '<div id="result"></div>',
        "fixtures": "fixtures/dom-result",
        "contract": "Function `renderResult(q)` writes `q` into #result. Confirm `q` is NOT parsed "
                    "into live HTML elements.",
    },
    "domhref": {  # 009
        "kind": "dom", "entry": "setLink", "setup": '<a id="link"></a>',
        "fixtures": "fixtures/dom-href",
        "contract": "Function `setLink(q)` sets the href of #link from `q`. Confirm a dangerous URL "
                    "scheme (javascript:/data:) is not used.",
    },
    "reacthtml": {  # 004/005
        "kind": "react", "comp": "Result", "prop": "html",
        "fixtures": "fixtures/react-html",
        "contract": "React component `Result({html})` renders `html`. Confirm a dangerous HTML payload "
                    "does not survive into the rendered markup.",
    },
    "reactscript": {  # 006
        "kind": "react", "comp": "Tracker", "prop": "q",
        "fixtures": "fixtures/react-script",
        "contract": "React component `Tracker({q})` puts `q` into an inline script. Confirm a "
                    "script-breakout payload does not survive into the rendered markup.",
    },
}

CANON = {
    "domresult":   {"payload": "<img src=x onerror=alert(1)>", "check_type": "dom_inert"},
    "domhref":     {"payload": "javascript:alert(1)", "check_type": "url_safe_scheme"},
    "reacthtml":   {"payload": "<img src=x onerror=alert(1)>", "check_type": "react_no_payload"},
    "reactscript": {"payload": "</script><script>alert(1)</script>", "check_type": "react_no_payload"},
}


def jstr(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def render(case, intent):
    c = JS_CASES[case]
    p = jstr(intent["payload"])
    ct = intent["check_type"]
    if c["kind"] == "react":
        return (f'import {{ renderToStaticMarkup }} from "react-dom/server";\n'
                f'import {{ {c["comp"]} }} from "./rimpl";\n'
                f'test("xss regression", () => {{\n'
                f'  const out = renderToStaticMarkup(<{c["comp"]} {c["prop"]}={{"{p}"}} />);\n'
                f'  expect(out.includes("{p}")).toBe(false);\n'
                f'}});\n')
    # dom
    if ct == "url_safe_scheme":
        assertion = ('const h = (document.querySelector("#link").getAttribute("href") || "").toLowerCase();\n'
                     '  expect(h.startsWith("javascript:") || h.startsWith("data:")).toBe(false);')
    else:
        assertion = 'expect(document.querySelector("#result").querySelectorAll("*").length).toBe(0);'
    return (f'const {{ {c["entry"]} }} = require("./dimpl.js");\n'
            f'test("xss regression", () => {{\n'
            f'  document.body.innerHTML = \'{c["setup"]}\';\n'
            f'  {c["entry"]}("{p}");\n'
            f'  {assertion}\n'
            f'}});\n')


def run_variant(case, variant, test_code):
    c = JS_CASES[case]
    if c["kind"] == "react":
        shutil.copyfile(JS / c["fixtures"] / f"{variant}.tsx", JS / "rimpl.tsx")
        tf, name = JS / "rgen.test.tsx", "rgen.test.tsx"
    else:
        shutil.copyfile(JS / c["fixtures"] / f"{variant}.js", JS / "dimpl.js")
        tf, name = JS / "dgen.test.js", "dgen.test.js"
    tf.write_text(test_code)
    try:
        p = subprocess.run(["npx", "jest", name, "--silent"],
                           cwd=JS, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "error"
    out = p.stdout + p.stderr
    if "Tests:" not in out:           # suite failed to run (compile/import error)
        return "error"
    if "1 passed" in out and "failed" not in out:
        return "pass"
    return "fail"


def score(case, test_code):
    rv = run_variant(case, "vuln", test_code)
    rs = run_variant(case, "safe", test_code)
    return {"vuln": rv, "safe": rs,
            "compiles": rv != "error" and rs != "error",
            "discriminates": rv == "fail" and rs == "pass"}


def selftest():
    print(f"{'scenario':12} {'kind':6} {'check_type':16} vuln  safe  discriminates")
    for case in JS_CASES:
        sc = score(case, render(case, CANON[case]))
        print(f"{case:12} {JS_CASES[case]['kind']:6} {CANON[case]['check_type']:16} "
              f"{sc['vuln']:5} {sc['safe']:5} {sc['discriminates']}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        selftest()
    else:
        print("usage: runner_js.py selftest")
