#!/usr/bin/env python3
"""Intent-JSON + deterministic-template eval (MLX-LM).

Tests the hypothesis: a SMALL model emitting test INTENT (payload + check_type)
+ a deterministic JUnit renderer matches/beats a BIG model writing raw Java —
at a fraction of the cost. Model never writes Java; renderer guarantees compile.

Score = differential execution on the RENDERED test (vuln→fail ∧ safe→pass).
Records discriminate, json_parse_ok, gen tokens, wall — for cost comparison.

    /tmp/mlx-bench/.venv/bin/python test-eval/sweep_intent_mlx.py
"""
import gc, json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner
import render_junit

import mlx.core as mx
from mlx_lm import load, stream_generate

ROOT = runner.ROOT
PRED = ROOT / "test-eval/predictions"
SUMMARY = ROOT / "reports/test-gen-intent-vs-raw.md"

SPEC = (ROOT / "spec/core/xss-core.md").read_text() + "\n\n" + \
       (ROOT / "spec/test/intent-schema.md").read_text()

MODELS = [
    ("Coder-1.5B-intent", "mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit"),
    ("Coder-3B-intent",   "mlx-community/Qwen2.5-Coder-3B-Instruct-4bit"),
    ("Coder-7B-intent",   "mlx-community/Qwen2.5-Coder-7B-Instruct-4bit"),
]


def shown_src(case):
    variant = runner.CASES[case].get("shown", "vuln")
    s = [x for x in runner.CASES[case]["sources"][variant] if "App.java" not in x][0]
    return (ROOT / s).read_text()


def build_prompt(case):
    c = runner.CASES[case]
    return (SPEC +
            f"\n\n# Scenario ({c['context']})\n{c['contract']}\n"
            f"\n# Implementation under test\n```java\n{shown_src(case)}\n```\n"
            "\n# Task\nOutput ONLY the intent JSON object for a test that discriminates the "
            "vulnerable vs fixed implementation. No prose, no markdown.\n")


def extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    s = text.find("{")
    if s < 0:
        raise ValueError("no json")
    depth = 0
    for i in range(s, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[s:i + 1])
    raise ValueError("unbalanced")


def run_model(disp, repo):
    model, tok = load(repo)
    rows = []
    tot_tok = tot_wall = 0.0
    for case in runner.CASES:
        prompt = tok.apply_chat_template(
            [{"role": "user", "content": build_prompt(case)}],
            add_generation_prompt=True, tokenize=False)
        t0 = time.time()
        text = ""
        last = None
        for r in stream_generate(model, tok, prompt, max_tokens=200):
            text += r.text
            last = r
        wall = time.time() - t0
        gtok = last.generation_tokens if last else 0
        tot_tok += gtok
        tot_wall += wall
        try:
            intent = extract_json(text)
            if intent.get("check_type") not in render_junit.CHECK_TYPES or "payload" not in intent:
                raise ValueError("bad intent fields")
            java = render_junit.render(case, intent)
            f = PRED / f"intent_{disp}_{case}.java"
            f.write_text(java)
            (PRED / f"intent_{disp}_{case}.json").write_text(json.dumps(intent, ensure_ascii=False))
            sc = runner.score_test(str(f), case)
            ok, disc = True, sc["discriminates"]
            ct = intent.get("check_type")
        except Exception as e:
            ok, disc, ct = False, False, f"parse_err:{str(e)[:30]}"
        rows.append((case, ok, disc, ct, gtok))
        print(f"  {disp} {case}: json_ok={ok} discriminates={disc} ct={ct} gtok={gtok}", flush=True)
    del model, tok; gc.collect(); mx.clear_cache()
    return rows, int(tot_tok), tot_wall


def main():
    PRED.mkdir(parents=True, exist_ok=True)
    with open(SUMMARY, "w") as f:
        f.write("# Intent-JSON + Template vs Raw-Java — MLX-LM\n\n")
        f.write("Model emits test INTENT (payload + check_type); deterministic renderer makes the "
                "JUnit5 Java. Score = differential execution on the rendered test. "
                f"Cases: {', '.join(runner.CASES)} (7 Java).\n\n")
        f.write("model | json_ok | discriminates | gen_tokens(total) | wall(s)\n")
        f.write("--- | ---: | ---: | ---: | ---:\n")
    for disp, repo in MODELS:
        print(f"[load] {disp} ({repo})", flush=True)
        try:
            rows, ttok, twall = run_model(disp, repo)
            n = len(rows)
            jok = sum(r[1] for r in rows)
            disc = sum(r[2] for r in rows)
            line = f"{disp} | {jok}/{n} | {disc}/{n} | {ttok} | {twall:.1f}"
        except Exception as e:
            line = f"{disp} | LOAD/RUN_ERROR: {str(e)[:80]} | - | - | -"
        print("  => " + line, flush=True)
        with open(SUMMARY, "a") as f:
            f.write(line + "\n")
    # reference row: 14B raw-Java result from the earlier sweep
    with open(SUMMARY, "a") as f:
        f.write("\nReference (raw-Java mode, earlier run): "
                "Coder-14B = 4/7 discriminate, 3/7 compile-fail (all single paren slips; "
                "logic correct on all 7).\n")
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
