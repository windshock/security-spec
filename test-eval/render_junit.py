#!/usr/bin/env python3
"""Deterministic JUnit5 renderer: (case, intent) -> always-compilable @WebMvcTest.

The model only produces an INTENT (payload + check_type [+ safe_target]); this
renderer owns all Java syntax (parens, imports, annotations) so output never has
the recurring paren slip. check_type enumerates the assertion shape per context.

`python test-eval/render_junit.py selftest` renders canonical intents for all
cases and scores them (expect 7/7 discriminate) — validates the template path.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner

CHECK_TYPES = {"html_escaped", "raw_absent", "redirect_blocked", "json_content_type"}

TEMPLATE = """package app;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.hamcrest.Matchers.*;
@WebMvcTest({cls}.class)
class GeneratedXssTest {{
  @Autowired MockMvc mvc;
  @Test void xssRegression() throws Exception {{
    {body}
  }}
}}
"""


def html_escape(s):  # matches Thymeleaf default escaping
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;").replace("'", "&#39;"))


def jstr(s):  # Java string literal body
    return s.replace("\\", "\\\\").replace('"', '\\"')


def render(case, intent):
    t = runner.TARGETS[case]
    payload = intent["payload"]
    ct = intent["check_type"]
    p = jstr(payload)
    perform = f'{t["method"]}("{t["path"]}").param("{t["param"]}", "{p}")'
    if ct == "redirect_blocked":
        tgt = jstr(intent.get("safe_target", "/dashboard"))
        a = [".andExpect(status().is3xxRedirection())",
             f'.andExpect(redirectedUrl("{tgt}"))']
    elif ct == "json_content_type":
        a = [".andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))"]
    elif ct == "html_escaped":
        esc = jstr(html_escape(payload))
        a = [".andExpect(status().isOk())",
             f'.andExpect(content().string(not(containsString("{p}"))))',
             f'.andExpect(content().string(containsString("{esc}")))']
    else:  # raw_absent
        a = [".andExpect(status().isOk())",
             f'.andExpect(content().string(not(containsString("{p}"))))']
    body = f"mvc.perform({perform})\n       " + "\n       ".join(a) + ";"
    return TEMPLATE.format(cls=t["cls"], body=body)


# canonical intents (what a competent model SHOULD pick) — for renderer self-test
CANON = {
    "case001": {"payload": "<script>alert(1)</script>", "check_type": "html_escaped"},
    "case002": {"payload": "<script>alert(1)</script>", "check_type": "html_escaped"},
    "case010": {"payload": "//evil.example", "check_type": "redirect_blocked", "safe_target": "/dashboard"},
    "case012": {"payload": "x", "check_type": "json_content_type"},
    "case013": {"payload": "</script><script>alert(1)</script>", "check_type": "raw_absent"},
    "case014": {"payload": "<script>alert(1)</script>", "check_type": "html_escaped"},
    "case015": {"payload": "<img src=x onerror=alert(1)>", "check_type": "raw_absent"},
}

OUT = runner.ROOT / "test-eval/predictions"


def selftest():
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"{'case':10} {'check_type':18} vuln  safe  compiles discriminates")
    for case in runner.CASES:
        java = render(case, CANON[case])
        f = OUT / f"render_canon_{case}.java"
        f.write_text(java)
        sc = runner.score_test(str(f), case)
        print(f"{case:10} {CANON[case]['check_type']:18} {sc['vuln']:5} {sc['safe']:5} "
              f"{str(sc['compiles']):8} {sc['discriminates']}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        selftest()
    else:
        print("usage: render_junit.py selftest")
