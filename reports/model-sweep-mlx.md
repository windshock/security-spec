# Local Model Efficiency Sweep — MLX-LM (spec=v7, 15 cases)

Runtime: MLX-LM (not grammar-constrained → JSON conformance is a variable). Apple M1 Pro 16GB.

model | label_acc | schema_ok | json_parse | prompt_tps | gen_tps | wall(s)
--- | ---: | ---: | ---: | ---: | ---: | ---:
Gemma4-E4B | LOAD/EVAL_ERROR: Received 126 parameters not in model: 
language_model.model.layers.24.self_attn. | - | - | - | - | -
Gemma3-4B | 93% (14/15) | 14/15 | 14/15 | 308 | 52.0 | 236
Qwen3-4B | 100% (15/15) | 15/15 | 15/15 | 223 | 32.3 | 319
Phi-4-mini | 73% (11/15) | 11/15 | 11/15 | 505 | 50.7 | 177
Gemma3n-E4B | LOAD/EVAL_ERROR: 'model' | - | - | - | - | -
Qwen2.5-Coder-3B | 100% (15/15) | 15/15 | 15/15 | 567 | 59.8 | 138
Gemma4-E2B | LOAD/EVAL_ERROR: Received 140 parameters not in model: 
language_model.model.layers.15.self_attn. | - | - | - | - | -
Gemma2-2B(anchor) | 80% (12/15) | 13/15 | 15/15 | 818 | 69.4 | 177
Granite3.3-2B | 87% (13/15) | 14/15 | 14/15 | 711 | 70.2 | 136
Gemma3n-E2B | LOAD/EVAL_ERROR: 'model' | - | - | - | - | -
Qwen3-1.7B | 47% (7/15) | 0/15 | 12/15 | 719 | 98.9 | 93
Qwen2.5-Coder-1.5B | 27% (4/15) | 7/15 | 13/15 | 1329 | 124.5 | 65
Gemma3-1B | 53% (8/15) | 5/15 | 12/15 | 2162 | 137.3 | 122
Gemma3n-E4B-lm | 93% (14/15) | 14/15 | 14/15 | 372 | 33.1 | 264

## 마무리 노트

- **Gemma3 (3-4B/3-1B)**: 텍스트 모델, 정상 완료.
- **Gemma3n (멀티모달)**: 표준 4bit는 텍스트 전용 mlx-lm에서 실패. **언어모델 전용 `-lm-4bit` 변형으로 해결** — Gemma3n-E4B-lm = 93%(14/15), gen 33 t/s, 264s. Gemma3n-E2B-lm은 사용자 요청으로 중단(미측정).
- **Gemma4 (E2B/E4B)**: 멀티모달 아키텍처 + released mlx-lm 0.31.3 미지원(param mismatch). `mlx-vlm` 경로가 필요하나 **사용자 결정으로 미진행**.

## 효율 프런티어 결론 (spec=v7, 15 cases, MLX-LM)

- **승자: Qwen2.5-Coder-3B** — label·schema 100%, gen 60 t/s, wall 138s (100% 그룹 중 최속).
- Qwen3-4B도 100%지만 32 t/s/319s로 비용 큼 → Coder-3B가 지배.
- **knee = 3B**. 2B 이하는 정확도 급락(Granite 87% → Gemma2 80% → 1~1.7B 50%±, schema 붕괴).
- 주의: MLX는 grammar-constrained JSON이 아니라 작은 모델 schema가 Ollama 대비 더 깨짐(예: Qwen3-1.7B schema 0/15). Ollama 점수와 직접 비교 금지.
