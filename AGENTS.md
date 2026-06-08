# AGENTS.md — LLM/에이전트 온보딩

이 저장소에 들어온 LLM 또는 에이전트가 5분 안에 전체 맥락을 잡도록 돕는 지도다.
(사람용 개요는 [`README.md`](README.md).)

## 이 프로젝트가 하는 일

두 가지를 한다.

1. **XSS 대응 표준 정의** — 개발자와 AI가 공유하는 합격/불합격 기준.
2. **그 표준으로 LLM을 평가** — 여러 모델이 코드 조각을 보고 `취약/안전/증거부족`을 얼마나
   일관되게 판정하는지 비교해 **가장 효율적인 모델**을 찾는다.

"취약점을 많이 찾는 모델"이 아니라 **"보이지 않는 코드를 추정하지 않고, 제한된 컨텍스트에서
일관되게 판정하는 모델"**을 찾는 것이 목표다.

## 어디에 무엇이 있나

| 하고 싶은 일 | 보는 곳 |
| --- | --- |
| XSS 규범 규칙 자체 | `spec/core/xss-core.md` (SSOT, `XSS-Cn` ID) |
| 코드 판정 방법 | `spec/verify/xss-judge.md` + `llm-eval/AGENT_PROTOCOL.md` |
| 안전한 코드 작성법 | `spec/dev/nextjs-vercel.md`, `spec/dev/spring.md` |
| 회귀 테스트 생성 방법 | `spec/test/junit5-xss.md`, `spec/test/intent-schema.md` |
| 평가 케이스 | `llm-eval/cases.jsonl` (15개, 각 줄 독립) |
| 모델에 주는 프롬프트 | `llm-eval/prompt.md` (`{{XSS_SPEC}}`·`{{CASE_JSON}}` 치환) |
| 출력 형식 | `llm-eval/output.schema.json` |
| 판정 채점 | `llm-eval/score.py` |
| 테스트 생성 eval | `test-eval/` (Java: `runner.py`/`render_junit.py`, JS: `runner_js.py`) |
| 실험 결과 / 전체 요약 | `reports/` (먼저 `reports/SUMMARY.md`) |
| 원본/실험 스펙 변형 | `spec/legacy/` |

## 반드시 아는 규약

### 판정 라벨은 정확히 3개

- `CONFIRMED_VULNERABLE` — 제공 코드만으로 위반 + 실행 가능 위험 확인
- `FALSIFIED_SAFE` — 제공 코드만으로 취약 주장 반박
- `NOT_ENOUGH_EVIDENCE` — 결론에 필요한 코드(sanitizer/validator/template/middleware/
  Content-Type/호출경로)가 안 보임. **실패가 아니라 핵심 정답.**

### 판정 5원칙 (`spec/verify/xss-judge.md`의 요약)

1. 변수명(`safeHtml`)은 증거가 아니다 — 구현이 안 보이면 `NOT_ENOUGH_EVIDENCE`.
2. CSP·Security header·blacklist filter는 output encoding/검증 sanitizer를 대체하지 않는다.
3. 위험 API(`dangerouslySetInnerHTML`/`th:utext`/`innerHTML`)도 정책이 보이는 검증 sanitize가
   있으면 자동 취약이 아니다. 단 신뢰 불가 값이 검증 없이 도달하면 취약.
4. URL sink는 `setAttribute("href", v)`만으로 안전하지 않다 — scheme/host allowlist 필요.
5. SAFE와 EVIDENCE_NEEDED 사이 애매하면 `NOT_ENOUGH_EVIDENCE`.

### 스펙 버전 태그

- `v1` = `spec/legacy/xss.md` (원본 full) — 베이스라인
- `v6` = `spec/legacy/xss_final_optimized.md` (ad-hoc slim) — 베이스라인
- `v7` = `spec/core/xss-core.md` + `spec/verify/xss-judge.md` — **현행 정본**, eval 기본값

### SSOT 원칙 (스펙 수정 시)

규칙 본문은 **`spec/core/`에만** 둔다. dev/verify 오버레이는 `XSS-Cn` ID로 인용만 한다.
오버레이에 규칙을 복제하면 드리프트가 난다. legacy/는 수정하지 말 것(provenance).

## 평가 실행 방법

케이스마다 **독립 실행**(이전 대화 컨텍스트 차단), temperature 0, 검색·메모리 끔.

```bash
# 1) 채점기 확인
python3 llm-eval/score.py --cases llm-eval/cases.jsonl \
  --predictions llm-eval/sample-predictions/good.jsonl

# 2) Ollama 로컬 모델
python3 llm-eval/run_eval_local.py v7         # → llm-eval/predictions/

# 3) MLX-LM 다중 모델 스윕 (mlx-lm 설치된 venv 필요)
<mlx-venv>/bin/python llm-eval/run_model_sweep_mlx.py v7   # → reports/model-sweep-mlx.md
```

스크립트의 `SPECS` dict 값은 단일 경로 또는 경로 리스트(런타임 연결)다. 출력은
`llm-eval/predictions/`, 요약표는 `reports/`에 쓴다.

## 함정 / 주의점

- **런타임 차이**: Ollama는 `format:json`으로 출력 문법을 제약하지만 **MLX-LM 일반 generate는
  비제약** → 작은 모델 schema 깨짐이 더 많다. 두 런타임 점수를 직접 비교하지 말 것.
- **MLX `stream_generate`의 `r.text`는 증분(delta)** — 누적(`+=`)해야 전체 출력이 된다.
- **멀티모달 모델**(Gemma3n, Gemma4)은 텍스트 전용 `mlx-lm`에서 로드 실패. Gemma3n은
  `-lm-4bit` 변형으로 우회 가능, Gemma4는 released mlx-lm 미지원(미진행).
- **모델이 케이스의 `expected` 블록을 출력에 복사**하는 경향 — verify 오버레이가 이를 명시적으로
  금지한다(과거 v7 1차에서 schema 붕괴 → 가드 추가로 해결, `reports/eval-results.md` 참고).
- **테스트 생성은 raw 코드 직접 생성 금지** — 사소한 닫는 괄호 슬립으로 컴파일 실패(14B도)하고
  LLM 수리는 temp 0에서 동일 재현으로 무효. 모델은 **intent JSON(payload+check_type)**만 내고
  **결정적 렌더러**(`render_junit.py`/`runner_js.py`)가 코드를 만든다 → 항상 컴파일. (`reports/SUMMARY.md`)
- **JS 하니스 잡파일**: `test-eval/js/`의 `dimpl.js`·`rimpl.tsx`·`*gen.test.*`는 실행마다 재생성되는
  스왑 산출물(gitignore됨). `node_modules`도 gitignore — 없으면 `npm install`.
- **NEE 케이스(003·011)**는 test-gen 대상 아님(정의된 동작 없음). verify에선 15개 그대로.

## 새 LLM에게 이 프로젝트를 이해시키는 순서

1. `AGENTS.md`(이 파일) → `README.md`
2. `spec/core/xss-core.md` (규범)
3. `spec/verify/xss-judge.md` 또는 `llm-eval/AGENT_PROTOCOL.md` (판정 방법)
4. `llm-eval/prompt.md` + `cases.jsonl`의 케이스 1개
5. 케이스 작성/수정 역할이면 `llm-eval/CASE_AUTHORING.md` 추가
