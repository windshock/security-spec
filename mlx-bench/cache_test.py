"""MLX prompt-cache 올바른 측정: 고정 SYSTEM prefix를 캐시에 채우고,
서로 다른 task는 suffix 토큰만 넘겨 prefill을 건너뛴다."""
import time
import mlx.core as mx
from mlx_lm import load, stream_generate
from mlx_lm.models.cache import make_prompt_cache
from pathlib import Path

MODEL = "mlx-community/gemma-2-2b-it-4bit"
SKILL = Path("/Users/1004276/.claude/skills/security-hypothesis-lab/SKILL.md").read_text()
SYSTEM = "You are a security research assistant.\n\n# Loaded skill\n" + SKILL
TASKS = [
    "List 3 testable hypotheses for a suspected HTTP request smuggling finding.",
    "List 3 testable hypotheses for a suspected web cache poisoning finding.",
]
MAX_TOKENS = 120

model, tok = load(MODEL)

def ids_for(task):
    msgs = [{"role": "user", "content": SYSTEM + "\n\n# Task\n" + task}]
    return tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)

# 두 task의 토큰 공통 prefix = 고정 SYSTEM 부분
a, b = ids_for(TASKS[0]), ids_for(TASKS[1])
L = 0
for x, y in zip(a, b):
    if x != y: break
    L += 1
print(f"full prompt tokens: task0={len(a)} task1={len(b)} | shared prefix={L}")

def warmup():
    for _ in stream_generate(model, tok, mx.array(a), max_tokens=2): pass
warmup()

# --- (1) no cache: 전체 프롬프트 매번 prefill ---
def run_full(ids, label):
    t0=time.time(); last=None
    for r in stream_generate(model, tok, mx.array(ids), max_tokens=MAX_TOKENS): last=r
    return label, last.prompt_tokens, round(last.prompt_tps,1), round(last.generation_tps,1), round(time.time()-t0,2)

# --- (2) cached prefix: SYSTEM을 캐시에 한 번 채우고, task suffix만 처리 ---
cache = make_prompt_cache(model)
prefix = mx.array(a[:L])
t0=time.time()
model(prefix[None], cache=cache); mx.eval([c.state for c in cache])
prime_s = round(time.time()-t0,2)

def run_cached(full_ids, label):
    suffix = full_ids[L:]
    t0=time.time(); last=None
    for r in stream_generate(model, tok, mx.array(suffix), max_tokens=MAX_TOKENS, prompt_cache=cache): last=r
    return label, last.prompt_tokens, round(last.prompt_tps,1), round(last.generation_tps,1), round(time.time()-t0,2)

rows = [
    run_full(a, "no-cache task0"),
    run_full(b, "no-cache task1"),
    (f"prime prefix ({L} tok)", L, "-", "-", prime_s),
    run_cached(b, "cached task1 (suffix only)"),
]

print(f"\n{'config':<32}{'prefill_tok':>12}{'prefill_tps':>13}{'gen_tps':>9}{'wall_s':>8}")
print("-"*74)
for r in rows:
    print(f"{r[0]:<32}{str(r[1]):>12}{str(r[2]):>13}{str(r[3]):>9}{str(r[4]):>8}")
