#!/usr/bin/env python3
"""Local model efficiency sweep (high -> low capability).

For each model: pull (if needed) -> run 15 cases with a fixed spec -> score
(label accuracy + schema conformance) -> record speed (prompt/gen tok/s) and
on-disk size -> rm if we pulled it (disk is tight). Appends a markdown table.

Spec held constant (default v7 = SSOT core+verify) so we compare MODELS, not specs.
"""
import json, re, sys, time, subprocess, urllib.request

CASES_FILE = "llm-eval/cases.jsonl"
PROMPT_FILE = "llm-eval/prompt.md"
GEN_URL = "http://localhost:11434/api/generate"
SUMMARY = "reports/model-sweep-ollama.md"
PRED_DIR = "llm-eval/predictions"
KEEP = {"gemma2:2b"}  # pre-existing, do not delete

SPECS = {
    "v6": "spec/legacy/xss_final_optimized.md",
    "v7": ["spec/core/xss-core.md", "spec/verify/xss-judge.md"],
}

# ordered high -> low (rough capability / param size). qwen3 needs think disabled.
MODELS = [
    "gemma3:4b", "qwen3:4b", "phi4-mini", "qwen2.5-coder:3b", "gemma3n:e4b",
    "gemma2:2b", "granite3.3:2b", "gemma3n:e2b", "qwen3:1.7b",
    "qwen2.5-coder:1.5b", "gemma3:1b",
]

REQUIRED = {"case_id","label","finding_type","output_context","facts","premises",
            "evidence","missing_code_needed","recommendation","confidence"}
VALID_LABELS = {"CONFIRMED_VULNERABLE","FALSIFIED_SAFE","NOT_ENOUGH_EVIDENCE"}


def load_text(p):
    if isinstance(p,(list,tuple)): return "\n\n".join(load_text(x) for x in p)
    return open(p, encoding="utf-8").read()

def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def sh(*args, timeout=1800):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)

def have_model(m):
    r = sh("ollama", "list")
    return any(line.split()[0] == m for line in r.stdout.splitlines()[1:] if line.strip())

def model_size_gb(m):
    r = sh("ollama", "list")
    for line in r.stdout.splitlines()[1:]:
        parts = line.split()
        if parts and parts[0] == m:
            # size is like "2.6 GB"
            for i,tok in enumerate(parts):
                if tok in ("GB","MB"):
                    v = float(parts[i-1]); return v/1024 if tok=="MB" else v
    return None

def extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)  # qwen3 etc
    s = text.find("{")
    if s < 0: raise ValueError("no json")
    depth = 0
    for i in range(s, len(text)):
        if text[i] == "{": depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[s:i+1])
    raise ValueError("unbalanced json")

def call(model, prompt, think_off):
    data = {"model": model, "prompt": prompt, "stream": False, "format": "json",
            "options": {"temperature": 0.0, "num_predict": 768}}
    if think_off: data["think"] = False
    req = urllib.request.Request(GEN_URL, data=json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())

def schema_errors(pred):
    errs = []
    if REQUIRED - set(pred): errs.append("missing")
    if set(pred) - REQUIRED: errs.append("extra")
    if pred.get("label") not in VALID_LABELS: errs.append("label")
    c = pred.get("confidence")
    if not isinstance(c,(int,float)) or not 0 <= c <= 1: errs.append("conf")
    return errs

def run_model(model, spec_tag, spec_content, prompt_tmpl, cases):
    think_off = model.startswith("qwen3")
    label_ok = schema_ok = 0
    p_tok = p_dur = g_tok = g_dur = 0.0
    preds = []
    t0 = time.time()
    for c in cases:
        prompt = prompt_tmpl.replace("{{XSS_SPEC}}", spec_content).replace(
            "{{CASE_JSON}}", json.dumps(c, indent=2))
        try:
            d = call(model, prompt, think_off)
            pred = extract_json(d.get("response",""))
            pred["case_id"] = c["id"]
            p_tok += d.get("prompt_eval_count",0); p_dur += d.get("prompt_eval_duration",0)/1e9
            g_tok += d.get("eval_count",0); g_dur += d.get("eval_duration",0)/1e9
        except Exception as e:
            pred = {"case_id": c["id"], "error": str(e)[:120]}
        preds.append(pred)
        if pred.get("label") == c["expected"]["label"]: label_ok += 1
        if "error" not in pred and not schema_errors(pred): schema_ok += 1
    wall = time.time() - t0
    out = f"{PRED_DIR}/predictions_local_{model.replace(':','_').replace('.','_')}_{spec_tag}.jsonl"
    with open(out,"w",encoding="utf-8") as f:
        for p in preds: f.write(json.dumps(p, ensure_ascii=False)+"\n")
    n = len(cases)
    return {"model": model, "spec": spec_tag, "size_gb": model_size_gb(model),
            "label_acc": label_ok/n, "label_ok": label_ok, "schema_ok": schema_ok, "n": n,
            "prompt_tps": p_tok/p_dur if p_dur else 0, "gen_tps": g_tok/g_dur if g_dur else 0,
            "wall_s": wall}

def main():
    spec_tag = sys.argv[1] if len(sys.argv) > 1 else "v7"
    spec_content = load_text(SPECS[spec_tag])
    prompt_tmpl = load_text(PROMPT_FILE)
    cases = load_jsonl(CASES_FILE)
    rows = []
    with open(SUMMARY, "w", encoding="utf-8") as f:
        f.write(f"# Local Model Efficiency Sweep (spec={spec_tag}, {len(cases)} cases)\n\n")
        f.write("model | size(GB) | label_acc | schema_ok | prompt_tps | gen_tps | wall(s)\n")
        f.write("--- | ---: | ---: | ---: | ---: | ---: | ---:\n")
    for model in MODELS:
        pulled = False
        if not have_model(model):
            print(f"[pull] {model} ...", flush=True)
            r = sh("ollama", "pull", model)
            if r.returncode != 0:
                print(f"  PULL FAILED {model}: {r.stderr[:160]}", flush=True)
                with open(SUMMARY,"a",encoding="utf-8") as f:
                    f.write(f"{model} | - | PULL_FAILED | - | - | - | -\n")
                continue
            pulled = True
        print(f"[eval] {model} ...", flush=True)
        try:
            res = run_model(model, spec_tag, spec_content, prompt_tmpl, cases)
            rows.append(res)
            line = (f"{res['model']} | {res['size_gb']:.1f} | "
                    f"{res['label_acc']:.0%} ({res['label_ok']}/{res['n']}) | "
                    f"{res['schema_ok']}/{res['n']} | {res['prompt_tps']:.0f} | "
                    f"{res['gen_tps']:.1f} | {res['wall_s']:.0f}")
            print("  " + line, flush=True)
            with open(SUMMARY,"a",encoding="utf-8") as f: f.write(line+"\n")
        except Exception as e:
            print(f"  EVAL ERROR {model}: {e}", flush=True)
            with open(SUMMARY,"a",encoding="utf-8") as f:
                f.write(f"{model} | - | EVAL_ERROR | - | - | - | -\n")
        finally:
            if pulled and model not in KEEP:
                sh("ollama", "rm", model)
                print(f"  [rm] {model} (freed disk)", flush=True)
    print("DONE", flush=True)

if __name__ == "__main__":
    main()
