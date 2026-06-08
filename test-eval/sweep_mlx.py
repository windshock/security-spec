#!/usr/bin/env python3
"""JUnit5 test-gen model sweep (MLX-LM).

For each model × case: generate a JUnit5 test from (core spec + junit5 overlay +
scenario contract + vulnerable code), then score by differential execution
(runner.score_test). Records compiles / discriminates per model.

Run inside the mlx-lm venv:
    /tmp/mlx-bench/.venv/bin/python test-eval/sweep_mlx.py
"""
import gc, os, re, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner  # CASES, score_test

import mlx.core as mx
from mlx_lm import load, stream_generate

ROOT = runner.ROOT
HUB = Path.home() / ".cache/huggingface/hub"
PRED = ROOT / "test-eval/predictions"
SUMMARY = ROOT / "reports/test-gen-sweep-mlx.md"

SPEC = (ROOT / "spec/core/xss-core.md").read_text() + "\n\n" + \
       (ROOT / "spec/test/junit5-xss.md").read_text()

MODELS = [
    ("Qwen2.5-Coder-3B",  "mlx-community/Qwen2.5-Coder-3B-Instruct-4bit"),   # baseline
    ("Qwen2.5-Coder-7B",  "mlx-community/Qwen2.5-Coder-7B-Instruct-4bit"),
    ("Qwen2.5-Coder-14B", "mlx-community/Qwen2.5-Coder-14B-Instruct-4bit"),  # ~8GB, tight on 16GB
]
# Keep these resident locally (disk has room) so re-runs are download-free.
# For large one-off sweeps, models NOT listed here are removed after use.
KEEP_MODELS = {repo for _, repo in MODELS}


def shown_src(case):
    variant = runner.CASES[case].get("shown", "vuln")
    src = [s for s in runner.CASES[case]["sources"][variant] if "App.java" not in s][0]
    return (ROOT / src).read_text()


def build_prompt(case):
    c = runner.CASES[case]
    return (SPEC +
        f"\n\n# Scenario ({c['context']})\n{c['contract']}\n"
        f"\n# Implementation under test\n```java\n{shown_src(case)}\n```\n"
        "\n# Task\nWrite exactly ONE JUnit5 test class. Requirements:\n"
        "- package `app`; class name `GeneratedXssTest`.\n"
        "- Use `@WebMvcTest(<TheController>.class)` and an autowired `MockMvc`.\n"
        "- The test MUST fail on the vulnerable implementation and pass on a fixed one"
        " (assert behavior, not source text).\n"
        "- Output ONLY the .java source. No markdown, no prose.\n")


def extract_java(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    fence = re.search(r"```(?:java)?\s*(.*?)```", text, flags=re.S)
    if fence:
        text = fence.group(1)
    i = text.find("package ")
    if i == -1:
        i = text.find("import ")
    if i == -1:
        i = text.find("@WebMvcTest")
    if i > 0:
        text = text[i:]
    j = text.rfind("}")
    return text[: j + 1] if j != -1 else text


def cache_dir(repo):
    return HUB / ("models--" + repo.replace("/", "--"))


def generate(model, tok, is_qwen3, content):
    kw = {"add_generation_prompt": True, "tokenize": False}
    if is_qwen3:
        kw["enable_thinking"] = False
    prompt = tok.apply_chat_template([{"role": "user", "content": content}], **kw)
    text = ""
    for r in stream_generate(model, tok, prompt, max_tokens=1100):
        text += r.text
    return extract_java(text)


def run_model(disp, repo):
    is_qwen3 = "qwen3" in repo.lower()
    model, tok = load(repo)
    rows = []
    for case in runner.CASES:
        base = build_prompt(case)
        java = generate(model, tok, is_qwen3, base)
        (PRED / f"test_{disp}_{case}.java").write_text(java)
        sc1 = runner.score_test(str(PRED / f"test_{disp}_{case}.java"), case)
        scf = sc1
        repaired = False
        if not (sc1["compiles"] and sc1["discriminates"]):
            # 1-shot compile/behavior repair: feed the diagnostic back once
            repair = (base + f"\n\n# Your previous attempt\n```java\n{java}\n```\n"
                      f"# It failed\n{sc1['diag']}\n\n# Fix\nReturn the corrected single Java "
                      "test class. Output ONLY the .java source, no markdown.")
            java2 = generate(model, tok, is_qwen3, repair)
            (PRED / f"test_{disp}_{case}_r1.java").write_text(java2)
            scf = runner.score_test(str(PRED / f"test_{disp}_{case}_r1.java"), case)
            repaired = True
        rows.append((case, sc1, scf, repaired))
        print(f"  {disp} {case}: 1st(C={sc1['compiles']},D={sc1['discriminates']}) "
              f"-> final(C={scf['compiles']},D={scf['discriminates']}){' [repaired]' if repaired else ''}",
              flush=True)
    del model, tok; gc.collect(); mx.clear_cache()
    return rows


def main():
    PRED.mkdir(parents=True, exist_ok=True)
    # env overrides: SWEEP_ONLY=<display substring>, SWEEP_OUT=<report path>
    only = os.environ.get("SWEEP_ONLY")
    models = [(d, r) for d, r in MODELS if not only or only in d]
    summary = Path(os.environ.get("SWEEP_OUT", str(SUMMARY)))

    def tag(s):
        return "D" if s["discriminates"] else ("C" if s["compiles"] else "x")

    with open(summary, "w") as f:
        f.write("# JUnit5 Test-Gen Model Sweep — MLX-LM (with 1-shot repair)\n\n")
        f.write(f"Cases: {', '.join(runner.CASES)} (representative subset). "
                "Score = differential execution (vuln→fail ∧ safe→pass). "
                "On 1st-pass failure, the diagnostic (compiler error or 'does not discriminate') "
                "is fed back once for a single repair attempt.\n\n")
        f.write("legend: D=discriminates, C=compiles only, x=fails to compile. "
                "per-case shows `1st→final`.\n\n")
        f.write("model | disc 1st | disc final | compiles final | per-case (1st→final)\n")
        f.write("--- | ---: | ---: | ---: | ---\n")
    for disp, repo in models:
        existed = cache_dir(repo).exists()
        print(f"[load] {disp} ({repo})", flush=True)
        try:
            rows = run_model(disp, repo)
            n = len(rows)
            d1 = sum(s1["discriminates"] for _, s1, _, _ in rows)
            df = sum(sf["discriminates"] for _, _, sf, _ in rows)
            cf = sum(sf["compiles"] for _, _, sf, _ in rows)
            detail = " ".join(f"{c}:{tag(s1)}→{tag(sf)}" for c, s1, sf, _ in rows)
            line = f"{disp} | {d1}/{n} | {df}/{n} | {cf}/{n} | {detail}"
        except Exception as e:
            line = f"{disp} | LOAD/RUN_ERROR: {str(e)[:80]} | - | - | -"
        print("  => " + line, flush=True)
        with open(summary, "a") as f:
            f.write(line + "\n")
        if not existed and repo not in KEEP_MODELS:
            shutil.rmtree(cache_dir(repo), ignore_errors=True)
            print(f"  [rm cache] {repo}", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
