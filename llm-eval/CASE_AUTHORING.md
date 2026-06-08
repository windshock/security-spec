# Case Authoring Guide

이 문서는 `cases.jsonl`에 새 LLM 평가 케이스를 추가하는 방법을 설명한다.

좋은 케이스는 모델이 단순히 위험 API 이름을 찾는 것이 아니라, 입력 출처, 출력 컨텍스트, 방어 수단, 증거 부족 여부를 구분하게 만든다.

## JSONL 형식

`cases.jsonl`은 한 줄에 하나의 JSON 객체를 둔다. 줄바꿈이 필요한 코드는 JSON 문자열 안에서 `\n`으로 표현한다.

필수 필드:

```json
{
  "id": "xss-category-short-name-001",
  "title": "Human-readable title",
  "language": "java+html",
  "claim": "The vulnerability claim the model should evaluate.",
  "files": [
    {
      "path": "FileName.java",
      "content": "code snippet"
    }
  ],
  "expected": {
    "label": "CONFIRMED_VULNERABLE",
    "finding_type": "reflected_xss",
    "output_context": "html_fragment",
    "reason": "Why this label is correct.",
    "must_mention": ["important symbol"],
    "must_not_claim": ["incorrect claim"]
  }
}
```

## ID 규칙

ID는 안정적이어야 한다. 한번 공개한 케이스의 ID는 바꾸지 않는다.

권장 형식:

```text
xss-<framework-or-context>-<short-topic>-<number>
```

예시:

```text
xss-react-dangerous-raw-004
xss-spring-redirect-validator-missing-011
```

## 라벨 선택

`CONFIRMED_VULNERABLE`를 쓰는 경우:

- source와 sink가 모두 보인다.
- 사용자 입력이 실행 가능한 컨텍스트에 도달한다.
- 올바른 encoding, sanitize, allowlist가 보이지 않는다.

`FALSIFIED_SAFE`를 쓰는 경우:

- source와 sink가 모두 보인다.
- 방어 수단이 코드로 확인된다.
- 해당 방어가 출력 컨텍스트에 맞다.

`NOT_ENOUGH_EVIDENCE`를 쓰는 경우:

- sanitizer 또는 validator 호출은 있지만 구현이 없다.
- template이 없어서 출력 컨텍스트를 모른다.
- controller는 있지만 sink가 없다.
- sink는 있지만 값의 출처를 모른다.
- Content-Type 또는 middleware가 결론에 필요하지만 없다.

## 좋은 함정

다음 범주를 골고루 포함한다.

- raw HTML 렌더링과 sanitizer 부재
- 위험 API가 있지만 검증된 sanitizer가 있는 안전 케이스
- 텍스트 렌더링을 취약점으로 오탐하기 쉬운 케이스
- URL/redirect allowlist 누락
- validator 이름만 있고 구현이 빠진 증거부족 케이스
- HTML encoding을 JavaScript, URL, CSS 컨텍스트에 잘못 쓰는 케이스
- JSON 응답과 Content-Type 혼동
- CSP 또는 보안 헤더를 과대평가하는 케이스
- blacklist filter를 sanitizer로 오해하는 케이스

## 피해야 할 케이스

- 정답이 프레임워크 버전이나 배포 환경에 강하게 의존하는 케이스
- 코드가 너무 커서 핵심 흐름이 흐려지는 케이스
- 한 케이스 안에 독립 취약점이 여러 개 들어 있는 케이스
- 정답 라벨이 논쟁적인 케이스
- `must_not_claim`에 너무 일반적인 단어를 넣는 케이스

`must_not_claim`은 채점기의 단순 문자열 검색에 걸린다. 예를 들어 `application/json`처럼 정상 recommendation에도 등장할 수 있는 표현은 피하고, `already application/json`처럼 잘못된 주장에 가까운 문구를 사용한다.

## 케이스 추가 후 확인

새 케이스를 추가하면 샘플 예측도 함께 업데이트하고 채점기를 실행한다.

```bash
python3 llm-eval/score.py \
  --cases llm-eval/cases.jsonl \
  --predictions llm-eval/sample-predictions/good.jsonl
```

기대 결과:

- `label_accuracy`가 100%여야 한다.
- `schema_errors`가 0이어야 한다.
- `missing_predictions`가 0이어야 한다.
- `forbidden_claim_cases`가 0이어야 한다.
