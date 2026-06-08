# MLX-LM vs Ollama 벤치마크

로컬 LLM 런타임 비교 — security-hypothesis-lab 에이전트 백엔드 후보 평가용.

## 환경

| 항목 | 값 |
|---|---|
| 머신 | Apple M1 Pro, 16 GB unified memory |
| OS | macOS (darwin 23.6.0) |
| 측정일 | 2026-06-08 |
| MLX | mlx 0.31.2 / mlx-lm 0.31.3 (Python 3.13 venv, uv) |
| Ollama | 0.30.4 |

## 테스트한 모델 (현재까지)

| 런타임 | 모델 | 양자화 | 비고 |
|---|---|---|---|
| MLX-LM | `mlx-community/gemma-2-2b-it-4bit` | 4-bit | HF에서 ~1.5GB 다운로드 |
| Ollama | `gemma2:2b` | Q4 (기본) | 기존 설치분 |

> ⚠️ **단일 케이스다.** gemma2 2B / 4bit 한 패밀리만 측정. 7~8B·다른 패밀리 미측정.
> 아래 수치를 다른 체급으로 일반화하지 말 것.

## 결과 1 — 생성 속도 head-to-head (`bench.py`, max_tokens=120)

고정 prefix = security-hypothesis-lab `SKILL.md` (837 prompt tokens), task 1줄.

| config | prompt_tok | prefill_tps | gen_tps | wall_s |
|---|---|---|---|---|
| mlx cold (no cache) | 837 | 384 | 80.4 | 3.85 |
| mlx warm (no cache) | 837 | 788 | 79.7 | 2.75 |
| mlx + prompt-cache (※결함 측정) | 837 | 750 | 76.4 | 2.89 |
| ollama cold | 837 | 732 | 72.9 | 19.24 |
| ollama warm (resident) | 837 | 20085 | 75.9 | 1.78 |

- **생성 토큰/초: MLX ~80 vs Ollama ~73–76 → MLX ~8–12% 빠름.**
- 콜드 스타트: MLX 3.85s(Metal 컴파일 포함) vs Ollama 19.24s(모델 로드). resident 후엔 둘 다 빠름.
- `bench.py`의 prompt-cache 행은 **결함 측정**(전체 프롬프트를 재투입해 prefill 스킵 실패). 올바른 측정은 결과 2.
- ollama warm은 동일 prefix 반복 요청에 **자동 인메모리 prefix 캐싱**이 걸려 prefill을 사실상 스킵(20085 tps).

## 결과 2 — MLX prompt-cache 올바른 측정 (`cache_test.py`)

824-token 고정 SYSTEM prefix를 캐시에 1회 prime → task만 바꿔 suffix 토큰만 처리.

| config | prefill_tok | gen_tps | wall_s |
|---|---|---|---|
| no-cache task0 | 834 | 82.1 | 2.64 |
| no-cache task1 | 834 | 82.1 | 2.63 |
| prime prefix (824 tok, 1회성) | 824 | — | 0.91 |
| **cached task1 (suffix only)** | **10** | 81.8 | **1.84** |

- prefill 834→10 토큰으로 스킵 → task당 **~30% 단축** (2.63 → 1.84s).
- 생성 tps는 동일(~82). 절약은 **순수 prefill 스킵**에서 발생.
- 이득은 **고정 prefix가 길수록 / 모델이 클수록 커진다.**
- MLX 캐시는 파일로 직렬화해 프로세스 재시작 후 재사용 가능(Ollama 인메모리 캐싱은 resident일 때만, 제어/저장 불가).

## 결론

- **순수 생성 속도 + 프롬프트 캐시 직접 제어/저장** → MLX-LM 우위 *(직접 측정됨, 단 2B/4bit 한정)*.
- **편의성·모델관리·툴콜링 신뢰도** → Ollama 우위 *(일반적 관찰, 이번 벤치 미검증)*.
- 에이전트 루프(도구 다수 호출)는 당분간 Ollama로 구동, 고정 프롬프트 속도 실험·캐시 제어는 MLX-LM 하이브리드 권장.

## 다음 실험 (미완)

1. 7~8B(예: `mlx-community/Qwen2.5-7B-Instruct-4bit` vs `qwen2.5:7b`)로 격차·메모리 압박 재측정.
2. `mlx_lm.server` 띄워 OpenAI 호환 툴콜 신뢰도 검증 (에이전트 백엔드 적합성의 관건).

## 재현

```bash
cd mlx-bench
uv venv --python 3.13 .venv && . .venv/bin/activate
uv pip install mlx-lm
python bench.py        # head-to-head (Ollama 실행 + gemma2:2b 필요)
python cache_test.py   # prompt-cache 올바른 측정
```
