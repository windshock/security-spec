#!/usr/bin/env python3
"""Local model efficiency sweep on MLX-LM (high -> low capability).

For each model: load (auto-download from HF) -> run 15 cases with a fixed spec
-> score (label accuracy + schema conformance) -> record speed (prompt/gen tps)
-> free model + delete HF cache (disk is tight, ~22GB free).

Spec held constant (default v7 = SSOT core+verify) so we compare MODELS not specs.
NOTE: MLX-LM generate() is NOT grammar-constrained like Ollama format:json, so
JSON/schema conformance is a real variable here (reported honestly).

Run inside the mlx-lm venv:
    /tmp/mlx-bench/.venv/bin/python llm-eval/run_model_sweep_mlx.py v7
"""
import gc, json, re, shutil, sys, time
from pathlib import Path

import mlx.core as mx
from mlx_lm import load, stream_generate

CASES_FILE = "llm-eval/cases.jsonl"
PROMPT_FILE = "llm-eval/prompt.md"
SUMMARY = "reports/model-sweep-mlx.md"
PRED_DIR = "llm-eval/predictions"
HUB = Path.home() / ".cache/huggingface/hub"

SPECS = {
    "v6": "spec/legacy/xss_final_optimized.md",
    "v7": ["spec/core/xss-core.md", "spec/verify/xss-judge.md"],
}

# (display, hf_repo). Ordered high -> low capability. All 4bit for fair comparison.
MODELS = [
    ("Gemma4-E4B",        "mlx-community/gemma-4-e4b-it-4bit"),
    ("Gemma3-4B",         "mlx-community/gemma-3-4b-it-4bit"),
    ("Qwen3-4B",          "mlx-community/Qwen3-4B-4bit"),
    ("Phi-4-mini",        "mlx-community/Phi-4-mini-instruct-4bit"),
    ("Gemma3n-E4B",       "mlx-community/gemma-3n-E4B-it-4bit"),
    ("Qwen2.5-Coder-3B",  "mlx-community/Qwen2.5-Coder-3B-Instruct-4bit"),
    ("Gemma4-E2B",        "mlx-community/gemma-4-e2b-it-4bit"),
    ("Gemma2-2B(anchor)", "mlx-community/gemma-2-2b-it-4bit"),
    ("Granite3.3-2B",     "mlx-community/granite-3.3-2b-instruct-4bit"),
    ("Gemma3n-E2B",       "mlx-community/gemma-3n-E2B-it-4bit"),
    ("Qwen3-1.7B",        "mlx-community/Qwen3-1.7B-4bit"),
    ("Qwen2.5-Coder-1.5B","mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit"),
    ("Gemma3-1B",         "mlx-community/gemma-3-1b-it-4bit"),
]
KEEP = {"mlx-community/gemma-2-2b-it-4bit"}  # already cached, don't delete

REQUIRED = {"case_id","label","finding_type","output_context","facts","premises",
            "evidence","missing_code_needed","recommendation","confidence"}
VALID_LABELS = {"CONFIRMED_VULNERABLE","FALSIFIED_SAFE","NOT_ENOUGH_EVIDENCE"}


def load_text(p):
    if isinstance(p,(list,tuple)): return "\n\n".join(load_text(x) for x in p)
    return open(p, encoding="utf-8").read()

def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    s = text.find("{")
    if s < 0: raise ValueError("no json")
    depth = 0
    for i in range(s, len(text)):
        if text[i] == "{": depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0: return json.loads(text[s:i+1])
    raise ValueError("unbalanced")

def schema_bad(pred):
    if REQUIRED - set(pred): return True
    if set(pred) - REQUIRED: return True
    if pred.get("label") not in VALID_LABELS: return True
    c = pred.get("confidence")
    if not isinstance(c,(int,float)) or not 0 <= c <= 1: return True
    return False

def cache_dir(repo):
    return HUB / ("models--" + repo.replace("/", "--"))

def run_one(disp, repo, spec_tag, spec, tmpl, cases):
    is_qwen3 = "qwen3" in repo.lower()
    model, tok = load(repo)
    label_ok = schema_ok = parse_ok = 0
    p_tok=p_dur=g_tok=g_dur=0.0
    preds=[]
    t0=time.time()
    for c in cases:
        filled = tmpl.replace("{{XSS_SPEC}}", spec).replace("{{CASE_JSON}}", json.dumps(c, indent=2))
        kw = {"add_generation_prompt": True, "tokenize": False}
        if is_qwen3: kw["enable_thinking"] = False
        prompt = tok.apply_chat_template([{"role":"user","content":filled}], **kw)
        last=None; text=""
        for r in stream_generate(model, tok, prompt, max_tokens=900):
            text += r.text; last = r  # r.text is an incremental delta — accumulate
        try:
            pred = extract_json(text); pred["case_id"] = c["id"]; parse_ok += 1
        except Exception as e:
            pred = {"case_id": c["id"], "error": str(e)[:80]}
        if last:
            p_tok+=last.prompt_tokens; p_dur+=last.prompt_tokens/max(last.prompt_tps,1e-9)
            g_tok+=last.generation_tokens; g_dur+=last.generation_tokens/max(last.generation_tps,1e-9)
        preds.append(pred)
        if pred.get("label")==c["expected"]["label"]: label_ok+=1
        if "error" not in pred and not schema_bad(pred): schema_ok+=1
    wall=time.time()-t0
    out=f"{PRED_DIR}/predictions_mlx_{disp.replace('/','_').replace('(','').replace(')','')}_{spec_tag}.jsonl"
    with open(out,"w",encoding="utf-8") as f:
        for p in preds: f.write(json.dumps(p,ensure_ascii=False)+"\n")
    n=len(cases)
    del model, tok; gc.collect(); mx.clear_cache()
    return {"disp":disp,"n":n,"label_ok":label_ok,"schema_ok":schema_ok,"parse_ok":parse_ok,
            "prompt_tps":p_tok/p_dur if p_dur else 0,"gen_tps":g_tok/g_dur if g_dur else 0,"wall":wall}

def main():
    spec_tag = sys.argv[1] if len(sys.argv)>1 else "v7"
    spec=load_text(SPECS[spec_tag]); tmpl=load_text(PROMPT_FILE); cases=load_jsonl(CASES_FILE)
    with open(SUMMARY,"w",encoding="utf-8") as f:
        f.write(f"# Local Model Efficiency Sweep — MLX-LM (spec={spec_tag}, {len(cases)} cases)\n\n")
        f.write("Runtime: MLX-LM (not grammar-constrained → JSON conformance is a variable). Apple M1 Pro 16GB.\n\n")
        f.write("model | label_acc | schema_ok | json_parse | prompt_tps | gen_tps | wall(s)\n")
        f.write("--- | ---: | ---: | ---: | ---: | ---: | ---:\n")
    for disp, repo in MODELS:
        existed = cache_dir(repo).exists()
        print(f"[load] {disp}  ({repo})", flush=True)
        try:
            r = run_one(disp, repo, spec_tag, spec, tmpl, cases)
            line=(f"{r['disp']} | {r['label_ok']/r['n']:.0%} ({r['label_ok']}/{r['n']}) | "
                  f"{r['schema_ok']}/{r['n']} | {r['parse_ok']}/{r['n']} | "
                  f"{r['prompt_tps']:.0f} | {r['gen_tps']:.1f} | {r['wall']:.0f}")
            print("  "+line, flush=True)
        except Exception as e:
            line=f"{disp} | LOAD/EVAL_ERROR: {str(e)[:80]} | - | - | - | - | -"
            print("  "+line, flush=True)
        with open(SUMMARY,"a",encoding="utf-8") as f: f.write(line+"\n")
        if not existed and repo not in KEEP:
            shutil.rmtree(cache_dir(repo), ignore_errors=True)
            print(f"  [rm cache] {repo}", flush=True)
    print("DONE", flush=True)

if __name__=="__main__":
    main()
