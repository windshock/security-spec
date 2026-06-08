#!/usr/bin/env python3
"""JS intent-JSON + Jest-template eval (DOM track, MLX-LM).

Mirror of sweep_intent_mlx.py for the JS side: model emits intent
(payload + check_type), runner_js renders a Jest test, scored by differential
jest exit code. Validates the JS intent+template path with a real model.

    /tmp/mlx-bench/.venv/bin/python test-eval/sweep_intent_js_mlx.py
"""
import gc, json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner_js

import mlx.core as mx
from mlx_lm import load, stream_generate

ROOT = runner_js.ROOT
SUMMARY = ROOT / "reports/test-gen-js-intent.md"
CORE = (ROOT / "spec/core/xss-core.md").read_text()

JS_SCHEMA = """# JS Test Intent (JSON) — for deterministic Jest rendering
Output ONLY one JSON object: {"payload": "...", "check_type": "dom_inert | url_safe_scheme | react_no_payload"}
- dom_inert: 입력이 DOM에 삽입될 때 실행형 HTML 요소로 파싱되면 안 됨 (innerHTML 류 sink). payload는 <img onerror>/<script> 같은 HTML 벡터.
- url_safe_scheme: href/src 같은 URL sink. 위험 scheme(javascript:, data:)이 적용되면 안 됨. payload는 javascript:alert(1) 같은 위험 URL.
- react_no_payload: React 컴포넌트(dangerouslySetInnerHTML/inline script)가 렌더한 markup에 원본 공격 문자열이 그대로 남으면 안 됨. payload는 <img onerror> 또는 </script><script>... breakout.
모델 역할: (1) 구분하는 payload, (2) 올바른 check_type 선택."""

MODELS = [("Coder-3B-js", "mlx-community/Qwen2.5-Coder-3B-Instruct-4bit")]


def build_prompt(case):
    c = runner_js.JS_CASES[case]
    ext = "tsx" if c["kind"] == "react" else "js"
    vuln = (runner_js.JS / c["fixtures"] / f"vuln.{ext}").read_text()
    return (CORE + "\n\n" + JS_SCHEMA +
            f"\n\n# Scenario\n{c['contract']}\n"
            f"\n# Implementation under test ({ext})\n```{ext}\n{vuln}\n```\n"
            "\n# Task\nOutput ONLY the intent JSON for a test that discriminates vuln vs fixed.\n")


def extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    s = text.find("{")
    depth = 0
    for i in range(s, len(text)):
        if text[i] == "{": depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[s:i + 1])
    raise ValueError("no json")


def main():
    with open(SUMMARY, "w") as f:
        f.write("# JS Intent + Jest-Template — MLX-LM (DOM track)\n\n")
        f.write("Model emits intent; runner_js renders a Jazzer.js-compatible Jest test; "
                "scored by differential `jest` exit code. Cases: domresult (007/008), domhref (009).\n\n")
        f.write("model | json_ok | discriminates | per-case\n--- | ---: | ---: | ---\n")
    for disp, repo in MODELS:
        model, tok = load(repo)
        rows = []
        for case in runner_js.JS_CASES:
            prompt = tok.apply_chat_template(
                [{"role": "user", "content": build_prompt(case)}],
                add_generation_prompt=True, tokenize=False)
            text = ""
            for r in stream_generate(model, tok, prompt, max_tokens=200):
                text += r.text
            try:
                intent = extract_json(text)
                if intent.get("check_type") not in runner_js.CHECK_TYPES:
                    raise ValueError("bad check_type")
                sc = runner_js.score(case, runner_js.render(case, intent))
                ok, disc, ct = True, sc["discriminates"], intent.get("check_type")
            except Exception as e:
                ok, disc, ct = False, False, f"err:{str(e)[:20]}"
            rows.append((case, ok, disc, ct))
            print(f"  {disp} {case}: json_ok={ok} discriminates={disc} ct={ct}", flush=True)
        del model, tok; gc.collect(); mx.clear_cache()
        n = len(rows)
        detail = " ".join(f"{c}:{'D' if d else ('J' if o else 'x')}" for c, o, d, _ in rows)
        line = f"{disp} | {sum(r[1] for r in rows)}/{n} | {sum(r[2] for r in rows)}/{n} | {detail}"
        print("  => " + line, flush=True)
        with open(SUMMARY, "a") as f:
            f.write(line + "\n")
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
