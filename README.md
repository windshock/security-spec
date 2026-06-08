# Security Spec — XSS 표준 + LLM 판정 평가

이 프로젝트는 **XSS 대응 표준**과, 그 표준을 **LLM 보안 리뷰에 적용해 모델을 비교하는 평가 하니스**를 담는다.

핵심 목표 두 가지:

1. 개발자와 AI가 **같은 XSS 합격/불합격 기준**을 쓰게 한다.
2. 여러 LLM이 같은 코드 조각을 보고 **취약/안전/증거부족을 얼마나 일관되게 판정**하는지 비교해, 가장 효율적인 모델을 찾는다.

> 처음 들어온 LLM/에이전트는 [`AGENTS.md`](AGENTS.md)를 먼저 읽으면 전체 지도를 가장 빠르게 잡을 수 있다.

## 디렉터리 구조

```text
.
├── README.md              ← 이 파일 (사람용 개요)
├── AGENTS.md              ← LLM/에이전트용 온보딩 (지도 + 규약 + 주의점)
├── spec/                  ← XSS 표준 (단일 진실 원천 + 오버레이)
│   ├── README.md          ← 3층 구조 설명
│   ├── core/xss-core.md   ← SSOT: 규범 규칙만 (XSS-Cn ID)
│   ├── verify/xss-judge.md← 검증 오버레이 (판정 절차·verdict) — eval이 먹는 스펙
│   ├── dev/               ← 개발 오버레이 (authoring): nextjs-vercel.md, spring.md
│   ├── test/              ← 테스트 생성 오버레이: junit5-xss.md, intent-schema.md
│   └── legacy/            ← 원본 모놀리식 표준 + 실험 변형 (provenance, eval 베이스라인)
│       ├── xss.md                 (v1, 원본 full 표준)
│       ├── xss_final_optimized.md (v6, ad-hoc slim)
│       └── xss_{minimal,structured,algorithmic}.md, xss_logical*.json
├── llm-eval/              ← 평가 하니스
│   ├── README.md          ← 하니스 사용법
│   ├── AGENT_PROTOCOL.md  ← 판정 시 따라야 할 절차
│   ├── CASE_AUTHORING.md  ← 케이스 작성 가이드
│   ├── prompt.md          ← 모든 모델에 주는 고정 프롬프트 ({{XSS_SPEC}}, {{CASE_JSON}})
│   ├── cases.jsonl        ← 평가 케이스 15개 (각 줄 = 독립 코드 리뷰 사례)
│   ├── output.schema.json ← 모델 출력 JSON 스키마
│   ├── score.py           ← 채점기
│   ├── run_eval.py        ← Gemini(API) 평가 실행
│   ├── run_eval_local.py  ← Ollama 로컬 모델 평가 실행
│   ├── run_model_sweep.py ← Ollama 다중 모델 효율 스윕
│   ├── run_model_sweep_mlx.py ← MLX-LM 다중 모델 효율 스윕
│   ├── predictions/       ← 모델 출력 모음 (predictions_*.jsonl)
│   └── sample-predictions/good.jsonl
├── test-eval/             ← 회귀 테스트 생성 eval (차등 실행)
│   ├── README.md          ← 두 트랙(Java/JS) + intent+템플릿 아키텍처
│   ├── runner.py / render_junit.py      ← Java(JUnit5) 러너·렌더러
│   ├── runner_js.py                     ← JS(Jest) 러너·렌더러
│   ├── sweep_intent_mlx.py / sweep_intent_js_mlx.py  ← intent+템플릿 스윕
│   ├── sweep_mlx.py       ← raw-Java 모델 스윕 (비교용)
│   ├── fixtures/          ← 케이스별 vuln/safe 구현 (Java) + js/fixtures (JS·TSX)
│   ├── gold/              ← 사람이 쓴 기준 테스트 (하니스 검증용)
│   └── js/                ← Jest 하니스 (jsdom·react-dom·babel)
├── reports/               ← 실험 결과 문서
│   ├── SUMMARY.md         ← ★ 전체 요약 (마스터) — 먼저 읽을 것
│   ├── eval-results.md    ← 판정 eval (스펙 v1/v6/v7)
│   ├── model-sweep-mlx.md ← 판정 로컬 모델 효율 프런티어
│   └── test-gen-*.md      ← 테스트 생성 결과 (intent-vs-raw, js-intent, 14b-java-full, sweep-mlx)
└── mlx-bench/             ← 런타임 벤치 (MLX-LM vs Ollama 속도·prompt-cache)
```

## 핵심 개념

### 판정 라벨 (3개로 고정)

| 라벨 | 의미 |
| --- | --- |
| `CONFIRMED_VULNERABLE` | 제공된 코드만으로 표준 위반 + 실행 가능한 XSS(또는 XSS 관련 sink) 위험이 확인됨 |
| `FALSIFIED_SAFE` | 제공된 코드만으로 취약점 주장을 반박할 수 있음 |
| `NOT_ENOUGH_EVIDENCE` | 결론에 필요한 sanitizer·validator·template·middleware·Content-Type·호출 경로가 빠져 있음 |

`NOT_ENOUGH_EVIDENCE`는 **실패가 아니라**, 보이지 않는 코드를 추정하지 않는 모델인지 확인하는 핵심 정답이다.

### 스펙 3층 구조 (드리프트 방지)

원본 `spec/legacy/xss.md`는 개발 가이드·검증 루브릭·규범이 한 파일에 섞인 모놀리식이었다. 이를 분리했다:

- **core** = 규범의 단일 진실 원천(SSOT). 규칙 본문은 여기에만 존재하고 `XSS-Cn` ID를 가진다.
- **verify** = 판정 절차/verdict. core를 ID로 인용. **eval은 `core+verify`만 주입**한다.
- **dev** = 스택별 안전 구현 패턴. core를 ID로 인용.

자세한 내용은 [`spec/README.md`](spec/README.md).

### 스펙 버전 태그 (eval용)

| 태그 | 내용 | 용도 |
| --- | --- | --- |
| `v1` | `spec/legacy/xss.md` (원본 full) | 베이스라인 |
| `v6` | `spec/legacy/xss_final_optimized.md` (ad-hoc slim) | 베이스라인 |
| `v7` | `spec/core/xss-core.md` + `spec/verify/xss-judge.md` (SSOT 파생 slim) | **현행 정본** |

## 빠른 시작

```bash
# 채점기 동작 확인 (샘플 예측)
python3 llm-eval/score.py --cases llm-eval/cases.jsonl \
  --predictions llm-eval/sample-predictions/good.jsonl

# Ollama 로컬 모델로 v7 스펙 평가
python3 llm-eval/run_eval_local.py v7
python3 llm-eval/score.py --cases llm-eval/cases.jsonl \
  --predictions llm-eval/predictions/predictions_local_gemma2_2b_v7.jsonl

# MLX-LM 다중 모델 효율 스윕 (mlx-lm venv 필요)
<mlx-venv>/bin/python llm-eval/run_model_sweep_mlx.py v7
```

## 지금까지의 핵심 발견

- **작은 모델은 스펙 비대화에 붕괴한다.** gemma2:2b는 v1(full) 6.7% → v6/v7(slim) 93~100%. 큰 모델(gemini-flash-lite)은 v1·v6 모두 100% → **검증 스펙 슬림화 이득은 로컬/소형 모델에서 결정적.** (→ `reports/eval-results.md`)
- **로컬 모델 효율 프런티어의 무릎은 3B.** MLX-LM 스윕에서 **Qwen2.5-Coder-3B**가 라벨·스키마 100%이면서 최속(gen 60 t/s, wall 138s). 2B 이하는 정확도 급락. (→ `reports/model-sweep-mlx.md`)
- 주의: Ollama는 `format:json`으로 출력을 문법 제약하지만 **MLX-LM 일반 generate는 비제약** → 작은 모델 schema 깨짐이 더 많고, 두 런타임 점수는 직접 비교 금지.
- **테스트 생성은 intent+템플릿이 정답.** 모델이 raw 코드를 직접 쓰면 사소한 괄호 슬립으로 컴파일 실패(14B raw-Java도 3/7 실패). 모델은 **의도(payload+check_type) JSON**만 내고 결정적 렌더러가 JUnit5/Jest 코드를 만들면 항상 컴파일되고, **Coder-3B가 전 13케이스(Java 7 + JS/TSX 6) discriminating** — 14B raw 대비 ~1/10 토큰. (→ `reports/SUMMARY.md`, `reports/test-gen-*.md`)

> **전체 결론·다음 단계는 [`reports/SUMMARY.md`](reports/SUMMARY.md) 한 곳에 정리되어 있다.**

## 운영 원칙 (모델·사람 공통)

- 전체 코드를 한 번에 넣지 않는다. 가설별로 필요한 코드만 점진 확장한다.
- 변수명(`safeHtml`)만 보고 안전하다고 판단하지 않는다.
- CSP·Security header·validation·blacklist filter는 output encoding/검증된 sanitizer를 대체하지 않는다.
- 위험 API 이름만 보고 취약하다 단정하지 않는다. 검증된 sanitizer가 sink 직전에 있는지 확인한다.
- 케이스를 독립 실행한다. 이전 케이스 대화가 다음 판정에 섞이면 안 된다.
