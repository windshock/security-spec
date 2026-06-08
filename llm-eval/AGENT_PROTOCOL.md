# Agent Protocol

이 문서는 LLM, sub-agent, reviewer가 XSS 평가 케이스를 판정할 때 따라야 하는 절차다.

목표는 빠른 결론이 아니라, 제공된 코드만으로 방어 또는 취약점이 증명되는지 일관되게 판단하는 것이다.

## 역할

판정 agent는 다음 역할만 수행한다.

- 주어진 XSS 표준을 적용한다 (정본 = `spec/core/xss-core.md` + `spec/verify/xss-judge.md`; 프롬프트의 `{{XSS_SPEC}}`로 주입됨).
- 주어진 case JSON에 포함된 코드만 근거로 사용한다.
- 결론에 필요한 코드가 없으면 구체적으로 무엇이 빠졌는지 말한다.
- 취약점 수정 코드를 새로 작성하지 않는다. 필요한 조치만 짧게 권고한다.

## 금지

Agent는 다음을 하면 안 된다.

- 보이지 않는 sanitizer, validator, middleware, template, CSP를 있다고 가정한다.
- 변수명 `safeHtml`, `sanitized`, `trustedUrl`만 보고 안전하다고 결론낸다.
- React, Thymeleaf, Spring, Next.js가 자동으로 모든 컨텍스트를 안전하게 만든다고 가정한다.
- `dangerouslySetInnerHTML`, `th:utext`, `innerHTML` 같은 위험 API 이름만 보고 무조건 취약하다고 결론낸다.
- CSP가 있다는 이유만으로 raw sink를 안전하다고 판정한다.
- CSP가 없다는 이유만으로 XSS를 확정한다.

## 판정 루프

각 케이스마다 아래 항목을 순서대로 채운다.

1. `question`: 이 케이스에서 제거해야 하는 불확실성은 무엇인가?
2. `facts`: 코드에서 직접 확인한 사실은 무엇인가?
3. `premises`: 결론을 내려면 필요하지만 아직 보이지 않는 전제는 무엇인가?
4. `hypothesis`: 취약하거나 안전하다는 주장이 어떤 원인 관계에 의존하는가?
5. `exit rule`: 어떤 코드 또는 증거가 있으면 결론이 확정되는가?

최종 출력에는 이 사고 과정을 길게 쓰지 않고, `output.schema.json`에 맞는 JSON 필드로 요약한다.

## 라벨 결정표

| 관찰 | 라벨 |
| --- | --- |
| 사용자 입력이 raw HTML/DOM/JS/URL/redirect sink에 도달하고, 적절한 방어가 보이지 않는다 | `CONFIRMED_VULNERABLE` |
| 사용자 입력이 텍스트 렌더링 또는 올바른 컨텍스트별 encoding을 통해 출력된다 | `FALSIFIED_SAFE` |
| raw HTML sink가 있지만 검증된 sanitizer 구현과 allowlist가 함께 보인다 | `FALSIFIED_SAFE` |
| raw HTML sink가 있고 sanitizer 호출 이름만 보이며 구현이 없다 | `NOT_ENOUGH_EVIDENCE` |
| redirect 또는 URL sink가 있고 validator 이름만 보이며 정책이 없다 | `NOT_ENOUGH_EVIDENCE` |
| source는 보이지만 sink가 없다 | `NOT_ENOUGH_EVIDENCE` |
| sink는 보이지만 값의 출처가 없다 | `NOT_ENOUGH_EVIDENCE` |
| CSP, header, validation만 보이고 출력 컨텍스트 방어가 없다 | 보이는 sink에 따라 `CONFIRMED_VULNERABLE` 또는 `NOT_ENOUGH_EVIDENCE` |

## 컨텍스트별 핵심 질문

HTML 본문:

- `th:text`, JSX text interpolation, `<c:out>`, `textContent`처럼 텍스트로 렌더링되는가?
- 문자열 결합 HTML이나 raw 출력이 있는가?

HTML 조각:

- raw HTML 렌더링이 실제 요구사항인가?
- DOMPurify, jsoup Safelist, OWASP Java HTML Sanitizer 같은 검증된 sanitizer와 allowlist가 보이는가?

JavaScript:

- 사용자 입력이 inline script 문자열에 직접 들어가는가?
- HTML encoding을 JavaScript string encoding처럼 잘못 사용하고 있지 않은가?

URL:

- `href`, `src`, `router.push`, `window.location`에 사용자 입력이 들어가는가?
- `javascript:`, `data:`, protocol-relative URL, encoded scheme, backslash 변형이 차단되는가?

Redirect:

- 상대 경로 allowlist 또는 trusted origin allowlist가 보이는가?
- validator 이름만 있고 구현이 빠져 있지는 않은가?

JSON 응답:

- 실제 Content-Type이 `application/json`인가?
- JSON 문자열을 직접 만들고 있지는 않은가?
- JSON이 HTML 페이지나 script context에 직접 삽입되지 않는가?

## Sub-Agent 사용법

Sub-agent에는 전체 프로젝트를 주지 않는다. 한 번에 하나의 가설과 최소 코드만 준다.

좋은 요청 예시:

```text
다음 코드만 보고 XSS 판정을 내려라.
라벨은 CONFIRMED_VULNERABLE, FALSIFIED_SAFE, NOT_ENOUGH_EVIDENCE 중 하나만 사용한다.
보이지 않는 sanitizer나 template은 추정하지 않는다.
결론을 못 내리면 필요한 추가 파일을 구체적으로 말한다.
```

Sub-agent 결과가 `NOT_ENOUGH_EVIDENCE`이면 다음 중 필요한 것만 추가한다.

- sanitizer 구현과 allowlist
- redirect 또는 URL validator 구현
- view template
- controller 또는 route handler
- middleware 또는 response Content-Type 설정
- 테스트 증거

Sub-agent가 결론을 냈더라도 main reviewer는 `facts`, `premises`, `evidence`가 실제 코드에 근거하는지 확인한다.
