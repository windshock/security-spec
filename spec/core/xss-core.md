# XSS Core Rules (SSOT)

이 문서는 XSS 방어의 **규범적 단일 진실 원천(SSOT)**이다. 프레임워크에 독립적이며,
개발 오버레이(`spec/dev/*`)와 검증 오버레이(`spec/verify/*`)는 모두 이 규칙을 인용(cite)해
파생된다. 규칙 본문을 다른 파일에 복제하지 않는다 — 항상 ID로 참조한다.

## C0. 문서 규칙

- `MUST` / `MUST NOT`: 예외 없이 적용. 위반은 보안 결함.
- `SHOULD`: 기본 선택지. 다른 방식은 동등한 방어 근거를 남긴다.
- 각 규칙은 `XSS-Cn` ID를 가진다. 오버레이는 이 ID로만 참조한다.

## C1. 신뢰 경계 (Untrusted Sources)

다음은 모두 신뢰할 수 없는 값이다.

- query string, path variable, request body, form field, header, cookie
- DB에 저장된 사용자 작성 콘텐츠
- 외부 API, webhook, message queue, file upload, batch import 데이터
- validation/exception/인가 실패 메시지 중 사용자 입력을 포함할 수 있는 값
- URL, redirect target, deep link, callback URL

`MUST`: 위 출처에서 온 값은 출력 시점에 방어한다.

## C2. 입력 검증 ≠ XSS 방어

`MUST`: 입력 검증(형태 제한)은 XSS 방어를 **대체하지 않는다**. XSS 방어는 출력 시점에
출력 컨텍스트별 인코딩 또는 검증된 sanitize로 완료한다.

## C3. 출력 컨텍스트별 MUST 방어

| ID | 출력 컨텍스트 | MUST 방어 |
| --- | --- | --- |
| C3.1 | HTML 본문 | HTML entity encoding 또는 텍스트 렌더링 |
| C3.2 | HTML 속성 | HTML attribute encoding + 속성값을 따옴표로 감쌈 |
| C3.3 | URL 속성 | canonicalize 후 scheme/host allowlist 검증, 파라미터만 percent-encoding (→ C4) |
| C3.4 | JavaScript 문자열 | 삽입 금지 원칙. 불가피하면 JS string encoding + 따옴표 고정 |
| C3.5 | CSS 값 | 사용자 입력 삽입 금지 원칙. 불가피하면 엄격한 구조 검증 |
| C3.6 | HTML 조각 | 검증된 sanitizer로 허용 태그/속성만 렌더링 (→ C5) |
| C3.7 | JSON 응답 | `application/json` Content-Type. HTML 페이지에 직접 삽입 금지 |
| C3.8 | 리다이렉트 | 상대경로 allowlist 또는 신뢰 origin allowlist 검증 (→ C4) |

`MUST`: 컨텍스트가 중첩되면 가장 안쪽부터 처리한다(예: URL 파라미터를 HTML 속성에 넣으면
URL 인코딩 + HTML attribute encoding 모두 필요).

## C4. URL / 리다이렉트 allowlist

`MUST`: URL은 렌더링·이동 전에 파싱·canonicalize하고 허용 scheme과 host/path를 검증한다.

- 허용 scheme: `http:`, `https:`만. `javascript:`, `data:`, `vbscript:`는 기본 차단.
- protocol-relative(`//host`), backslash 변형, 인코딩 우회값은 차단되어야 한다.
- 내부 이동은 정적 경로 또는 allowlist를 통과한 상대 경로만.

## C5. Sanitizer 가시성 (검증 가능성)

`MUST`: raw HTML 렌더링이 필요하면 검증된 sanitizer 라이브러리와 **코드로 고정된 허용 정책**을
사용하고, raw HTML 렌더링 지점을 한 곳으로 제한한다.

`MUST NOT`: 블랙리스트 필터(`<script>` 제거 등), 자체 제작 인코더/정규식 sanitizer를
보안 경계로 사용.

## C6. 이름은 증거가 아님 (Name Neutrality)

`MUST`: `safeHtml`, `sanitizedQuery` 같은 변수/함수 이름은 안전성의 증거가 **아니다**.
sanitizer 또는 redirect validator의 **구현이 보이지 않으면** 이름만 보고 안전하다고 결론내리지 않는다.

## C7. 보조 방어선

`MUST`: 다음은 보조 근거일 수 있으나 출력 인코딩·검증된 sanitize를 **대체하지 않는다**.

- CSP (Content-Security-Policy)
- WAF / gateway 필터
- 프레임워크 기본 escape (서버 렌더링 포함). "프레임워크가 알아서 escape할 것"이라고 추정하지 않는다.

## C8. 금지 sink (모든 스택 공통)

`MUST NOT`: 신뢰할 수 없는 값을 검증 없이 아래에 전달.

- `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`
- `eval`, `new Function`, `setTimeout(string)`, inline event handler, `<script>` 본문
- React/Next.js `dangerouslySetInnerHTML` (검증된 sanitize 없이)
- Thymeleaf `th:utext`, `[(${...})]` (sanitize 없이)
- JSP/Servlet `out.println(userInput)` / 문자열 결합 HTML
- 검증 없는 `href`, `src`, `redirect`, `router.push`, `window.location`, Spring `redirect:` 반환값

## 참고 기준

- OWASP XSS Prevention Cheat Sheet
- OWASP DOM-based XSS Prevention Cheat Sheet
