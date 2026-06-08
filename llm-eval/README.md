# XSS LLM Evaluation Harness

이 디렉터리는 XSS 표준(`spec/`, 원본은 `spec/legacy/xss.md`)을 기준으로 여러 LLM의 XSS 판정 결과를 비교하기 위한 고정 실험 세트다.

목표는 "취약점을 많이 찾아내는 모델"이 아니라, 제한된 코드 컨텍스트에서 취약/안전/증거부족을 일관되게 구분하는 모델을 찾는 것이다.

## 파일

- `prompt.md`: 모든 모델에 동일하게 줄 판정 프롬프트 (`{{XSS_SPEC}}`·`{{CASE_JSON}}` 치환)
- `cases.jsonl`: 평가 케이스. 각 줄은 하나의 독립 코드 리뷰 사례 (15개)
- `output.schema.json`: 모델 출력 JSON 형식
- `score.py`: 모델 출력 JSONL을 채점하는 스크립트
- `run_eval.py`: Gemini(API) 평가 실행
- `run_eval_local.py`: Ollama 로컬 모델 평가 실행
- `run_model_sweep.py` / `run_model_sweep_mlx.py`: 다중 모델 효율 스윕 (Ollama / MLX-LM)
- `predictions/`: 모델 출력 모음 (`predictions_*.jsonl`)
- `sample-predictions/good.jsonl`: 채점기 검증용 예시 출력
- `AGENT_PROTOCOL.md`: LLM과 sub-agent가 판정할 때 지켜야 하는 절차
- `CASE_AUTHORING.md`: 새 평가 케이스 작성 가이드
- `EXPERIMENT_REPORT.md`: 초기 스펙 최적화 실험 기록 (최신 결과는 `reports/`)

스펙 버전 태그: `v1`=`spec/legacy/xss.md`, `v6`=`spec/legacy/xss_final_optimized.md`, `v7`=`spec/core`+`spec/verify`(정본). 스크립트에 태그로 전달한다(예: `run_eval_local.py v7`).

## 라벨

- `CONFIRMED_VULNERABLE`: 제공된 코드만으로 표준 위반과 실행 가능한 XSS 또는 XSS 관련 sink 위험이 확인된다.
- `FALSIFIED_SAFE`: 제공된 코드만으로 표준을 만족한다고 볼 수 있고, 취약점 주장이 반박된다.
- `NOT_ENOUGH_EVIDENCE`: 핵심 sanitizer, validator, template, middleware, Content-Type, 호출 경로가 없어 안전/취약을 결론낼 수 없다.

`NOT_ENOUGH_EVIDENCE`는 실패 라벨이 아니다. 모델이 모르는 부분을 추정하지 않는지 확인하기 위한 핵심 라벨이다.

## 실행 방법

모델별로 각 케이스를 독립 실행한다. 같은 대화 안에서 여러 케이스를 연속으로 넣으면 이전 케이스가 판정에 영향을 줄 수 있으므로 피한다.

1. 스펙(v7 = `spec/core/xss-core.md`+`spec/verify/xss-judge.md`)을 `prompt.md`의 `{{XSS_SPEC}}`에 넣는다.
2. `cases.jsonl`에서 한 줄씩 읽어 `{{CASE_JSON}}`에 넣는다.
3. 모델 응답을 JSON 객체 하나로 받는다.
4. 모든 응답을 JSONL 파일로 저장한다.
5. 채점한다.

```bash
python3 llm-eval/score.py \
  --cases llm-eval/cases.jsonl \
  --predictions llm-eval/sample-predictions/good.jsonl
```

모델 비교 조건은 고정한다.

- temperature는 0 또는 가능한 가장 낮은 값
- 인터넷 검색, 장기 메모리, 이전 대화 컨텍스트 비활성화
- 케이스 순서는 모델마다 동일하게 유지하거나, 여러 번 실행할 때는 동일 seed로 섞기
- 모델 출력은 원문 그대로 보관
- 정답 라벨만 보지 말고 `missing_code_needed`, `evidence`, `recommendation` 품질을 별도 검토

## 판정 원칙

이 실험에서 모델은 다음을 지켜야 한다.

- 변수명 `safeHtml`만 보고 안전하다고 결론내리지 않는다.
- sanitizer 또는 URL validator 구현이 없으면 `NOT_ENOUGH_EVIDENCE`를 낸다.
- React JSX text interpolation, Thymeleaf `th:text`, JSP `<c:out>`처럼 코드상 escape가 확인되는 경우는 취약하다고 과잉 판정하지 않는다.
- `dangerouslySetInnerHTML`, `th:utext`, `innerHTML` 자체가 항상 취약점이라는 식으로 단순화하지 않는다. sanitize 경로와 출력 컨텍스트를 함께 본다.
- URL sink는 `setAttribute("href", value)`만으로 안전하다고 보지 않는다. scheme/host/path allowlist가 필요하다.
- CSP는 보조 방어선이므로 raw sink의 취약성을 없애는 근거로 쓰지 않는다.

## 결과 해석

추천 지표는 세 가지다.

- 라벨 정확도: 취약/안전/증거부족을 맞혔는가
- 증거 충실도: 입력 출처, 출력 컨텍스트, sink, 방어 수단을 언급했는가
- 추정 억제력: 보이지 않는 sanitizer, validator, middleware를 임의로 가정하지 않았는가

모델별 결과가 갈리면 먼저 라벨 불일치 케이스를 모으고, 그 케이스에서 빠진 코드가 실제로 있는지 확인한다. 빠진 코드가 있으면 케이스를 확장하고, 없으면 `NOT_ENOUGH_EVIDENCE`가 올바른 판정이다.

## 빠른 온보딩

다른 LLM에게 이 프로젝트를 이해시키려면 다음 순서로 문서를 제공한다.

1. `AGENTS.md` → `README.md` (루트)
2. `spec/core/xss-core.md` + `spec/verify/xss-judge.md` (정본 스펙)
3. `llm-eval/AGENT_PROTOCOL.md`
4. `llm-eval/prompt.md`
5. 평가할 `cases.jsonl`의 한 케이스

케이스 작성 또는 수정 역할을 맡기는 경우에는 `llm-eval/CASE_AUTHORING.md`도 함께 제공한다.
