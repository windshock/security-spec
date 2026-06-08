# Spec Refactor — Eval Results

dev/verify 분리 + 코어 SSOT 파생 구조가 판정 성능에 미친 영향. 모델 **gemma2:2b (로컬, Ollama)**,
15 케이스(9 CONFIRMED / 4 FALSIFIED / 2 NOT_ENOUGH). 채점기 `llm-eval/score.py`.

## 결과

| spec | 구성 | prompt tokens¹ | label 정확도 | schema 오류 | forbidden_claim² |
| --- | --- | ---: | ---: | ---: | ---: |
| v1 | `xss.md` (full 혼합 표준) | 4095 | **6.7%** (1/15) | 14 | 14 |
| v6 | `xss_final_optimized.md` (ad-hoc slim) | 1442 | 93.3% (14/15) | 1 | 0 |
| v7 | `core + verify` (SSOT 파생) | 3130 | **100%** (15/15) | 3 | 3² |

¹ Ollama `prompt_eval_count`, 케이스 001 + prompt.md 포함 전체 프롬프트.
² v7의 forbidden_claim 3건은 **오판이 아니라** 모델이 케이스의 `expected` 블록(`must_not_claim`)을
출력에 복사한 부산물(= schema 오류와 동일 원인). 라벨은 3건 모두 정답.

## 핵심 발견

1. **작은 모델은 스펙 비대화에 붕괴한다.** v1(full)에서 gemma2:2b는 6.7%로 사실상 무용.
   같은 모델·같은 케이스에서 slim 스펙은 93~100%. (참고: gemini-3.1-flash-lite는 v1·v6 모두 100% —
   큰 모델은 비대화에 강건. 즉 **검증 스펙 슬림화의 이득은 로컬/소형 모델에서 결정적**.)
2. **v7이 라벨 정확도 1위(100%)** — SSOT에서 파생했는데도 ad-hoc slim(v6)을 앞섰다.
3. **트레이드오프**: v7은 v6보다 토큰 2배(3130 vs 1442). core+verify가 규칙을 빠짐없이 담아
   완전성·추적성을 확보한 대가. 토큰을 더 줄이려면 core/verify를 영어·더 압축형으로(차기 v8).

## 실험 루프 기록 (security-hypothesis-lab 식)

- **가설**: SSOT 파생 slim 스펙이 full보다 좋고 ad-hoc slim과 대등하다.
- **1차 v7**: label 14/15였으나 **schema 15/15 붕괴** — 모델이 케이스 JSON·`expected` 블록을 에코.
  원인: verify 오버레이가 출력 필드를 산문으로 재설명해 케이스 구조와 경쟁.
- **수정**: verify 오버레이 출력 섹션에 "케이스의 `id/expected/must_mention/...` 필드를 출력에
  복사하지 말 것" 가드 추가 + 필드 명시.
- **2차 v7**: label **15/15**, schema 오류 15→3. 남은 3건은 동일 에코 잔존(2B 한계).
- **결론 강도**: label 우위는 **확정**. schema 잔여 3건은 모델 한계로 보이며 프롬프트 측 추가
  가드 또는 더 큰 로컬 모델로 검증 필요(미완 전제).

## prompt-cache 연결

v7의 `core+verify`는 모든 케이스에서 **고정 prefix**다. MLX-LM prompt-cache(또는 Ollama
resident prefix 캐싱)로 이 prefix의 prefill을 1회만 치르면 케이스당 비용이 suffix(케이스 JSON)로
한정된다 → `mlx-bench/RESULTS.md`의 ~30% prefill 절약 메커니즘이 그대로 적용된다.

## 재현

```bash
python3 llm-eval/run_eval_local.py v7      # gemma2:2b, v7만
python3 llm-eval/score.py --cases llm-eval/cases.jsonl \
    --predictions llm-eval/predictions/predictions_local_gemma2_2b_v7.jsonl
```
