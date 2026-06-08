# reports/ — 실험 결과

> 전체 여정·결론·다음 단계 한눈에: [`SUMMARY.md`](SUMMARY.md) ★ (먼저 읽을 것)

| 문서 | 질문 | 한 줄 결론 |
| --- | --- | --- |
| [`SUMMARY.md`](SUMMARY.md) | 이 저장소 전체 | 4개 실험 스레드 + 검증된 아키텍처 + 효율 정답 + 다음 단계. |
| [`eval-results.md`](eval-results.md) | 스펙을 슬림화하면 판정 성능이 좋아지나? (v1/v6/v7) | 작은 모델은 full 스펙에서 붕괴(6.7%), slim에서 93~100%. v7(SSOT 파생)이 라벨 1위. |
| [`model-sweep-mlx.md`](model-sweep-mlx.md) | 어떤 로컬 모델이 가장 효율적인가? (판정, MLX-LM, 12모델) | Qwen2.5-Coder-3B 우승(라벨·schema 100%). 효율 무릎 = 3B. |
| [`test-gen-sweep-mlx.md`](test-gen-sweep-mlx.md) | raw-Java 테스트 생성: 3B/7B/14B | 14B만 로직 7/7, 그러나 괄호 슬립으로 표면 점수 낮음. |
| [`test-gen-14b-java-full.md`](test-gen-14b-java-full.md) | 14B가 전 7 Java 케이스에서? | 4/7 표면(전부 동일 괄호 슬립; 로직은 7/7). |
| [`test-gen-intent-vs-raw.md`](test-gen-intent-vs-raw.md) | intent+템플릿 vs raw-Java | 3B intent = 7/7, 1.5B = 5/7. raw 14B(4/7) 압도. **정답 = 3B intent.** |
| [`test-gen-js-intent.md`](test-gen-js-intent.md) | JS/TSX 트랙 (Jest) | 3B intent = 4/4 (DOM+React). |

관련: 런타임 속도/prompt-cache 벤치는 [`../mlx-bench/RESULTS.md`](../mlx-bench/RESULTS.md) (MLX-LM vs Ollama).

모든 결과는 `spec` 버전 태그(v1/v6/v7)와 케이스 세트(`llm-eval/cases.jsonl`, 15개)에 묶여 있다.
재현 명령은 각 문서 하단 참조. 모델별 원시 출력은 `llm-eval/predictions/`.
