"""MLX-LM vs Ollama head-to-head + prompt-cache 효과 측정.

고정 prefix = security-hypothesis-lab SKILL.md (실제 사용 시나리오 모사).
varying = 짧은 task 한 줄.
"""
import sys, time, json, urllib.request
from pathlib import Path

from mlx_lm import load, stream_generate
from mlx_lm.models.cache import make_prompt_cache

MODEL = "mlx-community/gemma-2-2b-it-4bit"
SKILL = Path("/Users/1004276/.claude/skills/security-hypothesis-lab/SKILL.md").read_text()
SYSTEM = "You are a security research assistant.\n\n# Loaded skill\n" + SKILL
TASK = "List 3 testable hypotheses for a suspected HTTP request smuggling finding. Be concise."
MAX_TOKENS = 120


def build_prompt(tok):
    msgs = [{"role": "user", "content": SYSTEM + "\n\n# Task\n" + TASK}]
    return tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)


def run_mlx(model, tok, prompt, cache=None, label=""):
    t0 = time.time()
    last = None
    for resp in stream_generate(model, tok, prompt, max_tokens=MAX_TOKENS, prompt_cache=cache):
        last = resp
    wall = time.time() - t0
    return {
        "label": label,
        "prompt_tokens": last.prompt_tokens,
        "prompt_tps": round(last.prompt_tps, 1),
        "gen_tokens": last.generation_tokens,
        "gen_tps": round(last.generation_tps, 1),
        "wall_s": round(wall, 2),
    }


def run_ollama(prompt_text):
    payload = {
        "model": "gemma2:2b",
        "messages": [{"role": "user", "content": prompt_text}],
        "stream": False,
        "options": {"num_predict": MAX_TOKENS},
    }
    req = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.loads(r.read())
    wall = time.time() - t0
    pe = d.get("prompt_eval_count", 0)
    ped = d.get("prompt_eval_duration", 1) / 1e9
    ec = d.get("eval_count", 0)
    ed = d.get("eval_duration", 1) / 1e9
    return {
        "label": "ollama gemma2:2b",
        "prompt_tokens": pe,
        "prompt_tps": round(pe / ped, 1) if ped else None,
        "gen_tokens": ec,
        "gen_tps": round(ec / ed, 1) if ed else None,
        "wall_s": round(wall, 2),
    }


def main():
    print(f"loading {MODEL} (first run downloads ~1.5GB)...", flush=True)
    model, tok = load(MODEL)
    prompt = build_prompt(tok)

    rows = []
    # MLX cold (no cache, warmup is also this run's compile)
    rows.append(run_mlx(model, tok, prompt, cache=None, label="mlx cold (no cache)"))
    # second cold run = steady state without prompt cache
    rows.append(run_mlx(model, tok, prompt, cache=None, label="mlx warm (no cache)"))

    # prompt cache: precompute KV for the fixed SYSTEM prefix, reuse for the task
    prefix = tok.apply_chat_template(
        [{"role": "user", "content": SYSTEM}], add_generation_prompt=False, tokenize=False
    )
    cache = make_prompt_cache(model)
    # prime the cache with the fixed prefix (prefill only)
    for _ in stream_generate(model, tok, prefix, max_tokens=1, prompt_cache=cache):
        break
    # now a real task reusing that cache — should skip most prefill
    rows.append(run_mlx(model, tok, prompt, cache=cache, label="mlx + prompt-cache (prefix primed)"))

    # Ollama
    try:
        rows.append(run_ollama(SYSTEM + "\n\n# Task\n" + TASK))  # cold
        rows.append(run_ollama(SYSTEM + "\n\n# Task\n" + TASK))  # warm (in-mem prefix cache)
        rows[-1]["label"] = "ollama warm (resident)"
        rows[-2]["label"] = "ollama cold"
    except Exception as e:
        print("ollama error:", e)

    print("\n=== RESULTS (max_tokens=%d) ===" % MAX_TOKENS)
    hdr = f"{'config':<36}{'prompt_tok':>11}{'prefill_tps':>13}{'gen_tps':>9}{'wall_s':>8}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(f"{r['label']:<36}{r['prompt_tokens']:>11}{str(r['prompt_tps']):>13}{str(r['gen_tps']):>9}{r['wall_s']:>8}")


if __name__ == "__main__":
    main()
