# Reflected XSS 대응 표준

## 목적

요청 파라미터, 검색어, 에러 메시지, 리다이렉트 대상, 외부 API 응답 등 신뢰할 수 없는 값이 HTML, JavaScript, URL, CSS, DOM에 실행 가능한 코드로 반영되지 않도록 한다.

이 표준은 Reflected XSS를 우선 대상으로 하며, 같은 원칙을 Stored XSS와 DOM XSS에도 적용한다. Spring MVC, Spring Boot, JSP, Thymeleaf, React, Next.js, 일반 DOM 코드를 모두 포함한다.

## 문서 규칙

- `MUST`: 예외 없이 지켜야 한다. 위반 시 보안 결함으로 처리한다.
- `MUST NOT`: 사용하면 안 된다. 예외가 필요하면 보안 리뷰 승인과 테스트 근거가 필요하다.
- `SHOULD`: 기본 선택지다. 다른 방식을 쓰려면 같은 수준의 방어 근거를 남긴다.
- `MAY`: 선택 사항이다.

AI와 개발자는 이 문서를 구현 힌트가 아니라 합격/불합격 기준으로 해석한다. 코드 변경 시에는 "입력 출처", "출력 컨텍스트", "적용한 인코딩 또는 sanitize 방식", "테스트 증거"를 설명할 수 있어야 한다.

## 빠른 판정 절차

1. 값이 사용자, 외부 시스템, 저장된 사용자 콘텐츠에서 왔는가? 그렇다면 신뢰할 수 없는 값이다.
2. 값이 화면, HTML 속성, URL, script, style, redirect, JSON 응답 중 어디로 나가는가? 출력 컨텍스트를 먼저 확정한다.
3. 텍스트로 보여주면 충분한가? 충분하면 텍스트 렌더링 또는 컨텍스트별 output encoding을 사용한다.
4. HTML을 실제로 렌더링해야 하는가? 필요하면 검증된 sanitizer와 허용 정책을 사용하고 raw HTML 렌더링 지점을 한 곳으로 제한한다.
5. URL 또는 redirect인가? 파싱 후 scheme, host, path allowlist를 통과한 값만 사용한다.
6. JavaScript/CSS에 직접 삽입해야 하는가? 기본적으로 설계를 바꿔 삽입하지 않는다. 불가피하면 보안 리뷰와 테스트를 남긴다.

위 절차 중 하나라도 근거를 설명할 수 없으면 구현을 완료한 것으로 보지 않는다.

## 신뢰 경계

다음 값은 모두 신뢰할 수 없는 값으로 취급한다.

- query string, path variable, request body, form field, header, cookie
- DB에 저장된 사용자 작성 콘텐츠
- 외부 API, webhook, message queue, file upload, batch import 데이터
- validation message, exception message, 인증/인가 실패 메시지 중 사용자 입력을 포함할 수 있는 값
- URL, redirect target, deep link, callback URL

입력 검증은 데이터 형태를 제한하기 위한 절차이며, XSS 방어를 대체하지 않는다. XSS 방어는 출력 시점에 출력 컨텍스트별 인코딩 또는 sanitize로 완료한다.

## 기본 원칙

- 신뢰할 수 없는 값은 HTML이 아니라 텍스트로 렌더링해야 한다.
- 출력 시점에는 반드시 출력 컨텍스트에 맞게 인코딩해야 한다.
- HTML 렌더링이 꼭 필요하면 허용 태그/속성 기반으로 sanitize한 값만 사용해야 한다.
- URL은 렌더링 전에 canonicalize하고 허용 scheme과 host를 검증해야 한다.
- React/Next.js Server Component, Spring MVC, Thymeleaf, JSP 같은 서버 렌더링 환경도 신뢰할 수 없는 HTML을 자동으로 안전하게 만들지 않는다.
- CSP는 보조 방어선이다. XSS 방어를 CSP 하나에 의존하면 안 된다.

## 금지

- 사용자 입력 또는 외부 응답을 `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`에 직접 전달
- JSP/Servlet에서 `out.println(userInput)` 또는 문자열 결합으로 HTML 생성
- Thymeleaf에서 신뢰할 수 없는 값에 `th:utext`, `[(${...})]` 사용
- React/Next.js에서 검증되지 않은 값으로 `dangerouslySetInnerHTML` 사용
- URL 검증 없이 `href`, `src`, `redirect`, `router.push`, `window.location`, Spring MVC `redirect:` 반환값에 사용자 입력 사용
- 사용자 입력을 `<script>`, inline event handler, `eval`, `new Function`, `setTimeout(string)`에 삽입
- JSON 응답을 `text/html` Content-Type으로 반환
- 블랙리스트 필터(`<script>` 제거 등)만으로 XSS 방어
- 자체 제작 인코더나 정규식 sanitizer를 보안 경계로 사용

## 권장

- JSP: `JSTL <c:out>`, `fn:escapeXml`, OWASP Java Encoder 등 컨텍스트별 인코더 사용
- Thymeleaf: HTML 본문은 `th:text` 또는 `[[${...}]]` 사용, HTML 조각은 sanitize 후 제한적으로만 `th:utext` 사용
- Spring MVC: `@Controller`는 raw HTML 문자열을 직접 만들지 말고 템플릿 엔진의 escape 기능 또는 OWASP Java Encoder를 사용
- Spring REST API: JSON은 `application/json; charset=utf-8`로 반환하고, HTML 문서처럼 렌더링될 수 있는 Content-Type을 사용하지 않음
- DOM: `textContent`, `innerText`, 안전한 속성 할당 사용. 단, URL 속성은 별도 allowlist 검증
- React/Next.js: JSX text interpolation 사용. raw HTML은 sanitize 컴포넌트 또는 함수로 캡슐화
- HTML sanitize: OWASP Java HTML Sanitizer, jsoup Safelist, DOMPurify 등 검증된 라이브러리 사용
- URL: `http:`, `https:` 등 허용 scheme만 통과시키고 `javascript:`, `data:`, `vbscript:`는 기본 차단
- 보조 방어: Spring Security 또는 gateway에서 nonce/hash 기반 CSP 적용 검토

## 컨텍스트별 처리 기준

| 출력 위치 | MUST 처리 기준 |
| --- | --- |
| HTML 본문 | HTML entity encoding 또는 텍스트 렌더링 |
| HTML 속성 | HTML attribute encoding. 속성값은 반드시 따옴표로 감싼다 |
| URL 속성 | URL canonicalize 후 scheme/host allowlist 검증, 파라미터만 percent encoding |
| JavaScript 문자열 | 삽입 금지 원칙. 불가피하면 JS string encoding 및 따옴표 고정 |
| CSS 값 | 사용자 입력 삽입 금지 원칙. 불가피하면 엄격한 구조 검증 |
| HTML 조각 | sanitize 후 허용 태그/속성만 렌더링 |
| JSON 응답 | `application/json` Content-Type, HTML 페이지에 직접 삽입 금지 |
| 리다이렉트 | 상대 경로 allowlist 또는 신뢰된 origin allowlist 검증 |

서로 다른 컨텍스트가 중첩되면 가장 안쪽 컨텍스트부터 처리한다. 예를 들어 URL 파라미터를 HTML 속성에 넣는 경우 URL 파라미터 인코딩과 HTML attribute encoding이 모두 필요하다.

## Spring MVC/Thymeleaf 기준

BAD:

```java
@GetMapping("/search")
String search(@RequestParam String q, Model model) {
  model.addAttribute("resultHtml", "<b>" + q + "</b>");
  return "search";
}
```

```html
<div th:utext="${resultHtml}"></div>
```

GOOD:

```java
@GetMapping("/search")
String search(@RequestParam String q, Model model) {
  model.addAttribute("keyword", q);
  return "search";
}
```

```html
<div th:text="${keyword}"></div>
```

HTML 조각이 비즈니스 요구사항이면 Controller에서 문자열 결합으로 만들지 않는다. sanitize 전용 컴포넌트를 두고 허용 정책을 코드로 고정한다.

```java
@Component
class HtmlSanitizer {
  private final org.jsoup.safety.Safelist safelist = org.jsoup.safety.Safelist.basic()
      .removeTags("img")
      .removeAttributes(":all", "style");

  String sanitize(String html) {
    return org.jsoup.Jsoup.clean(html, safelist);
  }
}
```

```java
@PostMapping("/comments")
String create(@RequestParam String body, Model model) {
  model.addAttribute("safeBodyHtml", htmlSanitizer.sanitize(body));
  return "comment";
}
```

```html
<div th:utext="${safeBodyHtml}"></div>
```

`th:utext`는 sanitize된 변수에만 허용한다. 변수명은 `safe...Html`처럼 sanitize 완료 상태를 드러내야 하며, 리뷰에서 sanitizer 호출 경로를 확인할 수 있어야 한다.

## Spring 리다이렉트 기준

BAD:

```java
@PostMapping("/login")
String login(@RequestParam String next) {
  return "redirect:" + next;
}
```

GOOD:

```java
private static final Set<String> ALLOWED_REDIRECT_PATHS = Set.of(
    "/dashboard",
    "/profile"
);

@PostMapping("/login")
String login(@RequestParam(defaultValue = "/dashboard") String next) {
  if (!ALLOWED_REDIRECT_PATHS.contains(next)) {
    return "redirect:/dashboard";
  }
  return "redirect:" + next;
}
```

외부 이동이 필요한 경우에는 `URI`로 파싱해 scheme과 host를 allowlist로 검증한다. `javascript:alert(1)`, protocol-relative URL(`//evil.example`), backslash 변형, 인코딩 우회값은 차단되어야 한다.

## Spring Security 헤더 기준

Spring Security 기본 보안 헤더는 유지해야 한다. CSP는 기본으로 추가되지 않으므로 애플리케이션별 정책을 명시적으로 설정한다.

```java
@Configuration
@EnableWebSecurity
class SecurityConfig {
  @Bean
  SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
    http.headers(headers -> headers
        .contentSecurityPolicy(csp -> csp
            .policyDirectives(
                "default-src 'self'; " +
                "script-src 'self'; " +
                "object-src 'none'; " +
                "base-uri 'self'; " +
                "frame-ancestors 'none'"
            )
        )
    );
    return http.build();
  }
}
```

inline script가 필요한 서비스는 nonce 또는 hash 기반 정책을 사용한다. `'unsafe-inline'`은 신규 코드에서 사용하지 않는다. 운영 적용 전에는 `Content-Security-Policy-Report-Only`로 영향 범위를 확인할 수 있다.

## JSP/Servlet 예시

BAD:

```java
String title = request.getParameter("title");
out.println("<h1>" + title + "</h1>");
```

GOOD:

```jsp
<h1><c:out value="${param.title}" /></h1>
```

GOOD:

```java
import org.owasp.encoder.Encode;

String title = request.getParameter("title");
out.println("<h1>" + Encode.forHtml(title) + "</h1>");
```

## DOM 예시

BAD:

```js
const keyword = new URLSearchParams(location.search).get("q");
document.querySelector("#result").innerHTML = keyword;
```

GOOD:

```js
const keyword = new URLSearchParams(location.search).get("q") ?? "";
document.querySelector("#result").textContent = keyword;
```

URL 속성은 `setAttribute`만으로 충분하지 않다. scheme allowlist를 먼저 적용한다.

```js
function toSafeHttpUrl(value) {
  const url = new URL(value, location.origin);
  if (!["http:", "https:"].includes(url.protocol)) {
    throw new Error("Blocked unsafe URL");
  }
  return url.toString();
}

link.setAttribute("href", toSafeHttpUrl(userInput));
```

## React/Next.js 예시

BAD:

```tsx
export default function Page({ searchParams }: {
  searchParams: { q?: string };
}) {
  return <div dangerouslySetInnerHTML={{ __html: searchParams.q ?? "" }} />;
}
```

GOOD:

```tsx
export default function Page({ searchParams }: {
  searchParams: { q?: string };
}) {
  return <div>{searchParams.q ?? ""}</div>;
}
```

HTML 렌더링이 필요한 경우에는 sanitize를 한 곳으로 모은다.

```tsx
import DOMPurify from "isomorphic-dompurify";

export function SanitizedHtml({ html }: { html: string }) {
  const sanitized = DOMPurify.sanitize(html, {
    USE_PROFILES: { html: true },
  });

  return <div dangerouslySetInnerHTML={{ __html: sanitized }} />;
}
```

Next.js에서 inline script가 필요한 경우에도 사용자 입력을 스크립트 문자열에 넣지 않는다.

BAD:

```tsx
<Script id="tracking" dangerouslySetInnerHTML={{
  __html: `window.keyword = "${searchParams.q}"`,
}} />
```

GOOD:

```tsx
<div data-keyword={searchParams.q ?? ""} />
```

## AI 구현 절차

AI가 이 표준에 따라 코드를 생성하거나 수정할 때는 다음 순서를 따른다.

1. 신뢰할 수 없는 입력 출처를 식별한다.
2. 값이 도달하는 출력 위치를 HTML 본문, 속성, URL, JavaScript, CSS, HTML 조각, JSON, redirect 중 하나로 분류한다.
3. 컨텍스트별 MUST 처리 기준을 적용한다.
4. raw HTML 요구사항이 있으면 검증된 sanitizer와 허용 정책을 사용하고, raw HTML 렌더링 지점을 한 곳으로 제한한다.
5. Spring 코드에서는 controller, view template, `@ControllerAdvice`, `SecurityFilterChain`, `MockMvc` 테스트를 함께 확인한다.
6. 금지 API를 발견하면 안전 API로 바꾸고, 동등 기능을 유지하는 테스트를 추가한다.

AI는 "프레임워크가 자동으로 escape할 것"이라고 추정하면 안 된다. 실제 template 문법, 렌더링 함수, Content-Type, redirect 처리 코드를 근거로 판단해야 한다.

## 리뷰 체크리스트

- URL/query/body/header/cookie 값이 HTML 또는 DOM에 반영되는 지점이 있는가?
- `innerHTML`, `dangerouslySetInnerHTML`, `document.write`, `eval` 계열 사용이 있는가?
- Thymeleaf `th:utext`, JSP scriptlet, Servlet `out.println`, 문자열 결합 HTML이 있는가?
- 출력 컨텍스트가 HTML 본문, 속성, URL, JavaScript, CSS 중 어디인지 구분했는가?
- URL 이동 또는 링크 생성 시 scheme/host/path allowlist를 적용했는가?
- Markdown/리치텍스트/외부 HTML은 sanitize 후 렌더링하는가?
- API 응답 Content-Type이 실제 포맷과 일치하는가?
- Spring `@ControllerAdvice`와 validation 메시지에 원본 입력값을 그대로 포함하지 않는가?
- Spring Security 기본 헤더를 비활성화하지 않았는가?
- CSP를 적용했다면 report-only 검증 또는 운영 영향 검토가 있는가?

## AI 판정 실험 기준

LLM 또는 sub-agent로 취약점 여부를 판정할 때는 전체 코드를 한 번에 넣는 방식보다, 가설별로 필요한 코드만 확장하는 방식을 사용한다.

판정 결과는 다음 중 하나로 고정한다.

- `CONFIRMED_VULNERABLE`: 제공된 코드만으로 표준 위반과 실행 가능한 XSS 또는 XSS 관련 sink 위험이 확인된다.
- `FALSIFIED_SAFE`: 제공된 코드만으로 취약점 주장이 반박된다.
- `NOT_ENOUGH_EVIDENCE`: sanitizer, validator, template, middleware, Content-Type, 호출 경로 등 결론에 필요한 코드가 부족하다.

AI는 반드시 입력 출처, 출력 컨텍스트, 적용된 방어, 남은 미확인 전제를 분리해서 설명해야 한다. sanitizer 또는 redirect validator의 구현이 보이지 않으면 이름만 보고 안전하다고 결론내리지 않는다. CSP, Spring Security header, validation, blacklist filter는 보조 근거일 수 있으나 출력 인코딩 또는 검증된 sanitize를 대체하지 않는다.

모델별 성능 비교는 `llm-eval/`의 고정 프롬프트, 케이스, JSON 출력 스키마, 채점기를 사용한다. 각 케이스는 독립 실행하고, 이전 케이스의 대화 컨텍스트가 다음 판정에 섞이지 않도록 한다.

## 테스트 기준

다음 payload가 화면에서 텍스트로 보이거나 차단되어야 하며, alert 실행, DOM 변조, 외부 전송, 예상하지 않은 redirect가 발생하면 실패다.

```text
<script>alert(1)</script>
"><img src=x onerror=alert(1)>
javascript:alert(1)
//evil.example/path
<svg/onload=alert(1)>
${alert(1)}
```

Spring MVC/Thymeleaf 화면은 `MockMvc`로 최소한 다음을 검증한다.

```java
@WebMvcTest(SearchController.class)
class SearchControllerTest {
  @Autowired
  MockMvc mockMvc;

  @Test
  void searchRendersUserInputAsEscapedText() throws Exception {
    mockMvc.perform(get("/search").param("q", "<script>alert(1)</script>"))
        .andExpect(status().isOk())
        .andExpect(content().string(containsString("&lt;script&gt;alert(1)&lt;/script&gt;")))
        .andExpect(content().string(not(containsString("<script>alert(1)</script>"))));
  }
}
```

redirect는 차단 케이스를 별도로 검증한다.

```java
@Test
void loginRejectsUnsafeRedirectTarget() throws Exception {
  mockMvc.perform(post("/login").param("next", "javascript:alert(1)"))
      .andExpect(status().is3xxRedirection())
      .andExpect(redirectedUrl("/dashboard"));
}
```

## 예외 승인 기준

다음 중 하나라도 해당하면 보안 리뷰 승인이 필요하다.

- raw HTML 렌더링
- inline script 또는 inline event handler
- 외부 origin으로 redirect
- `data:` URL 허용
- CSP에서 `'unsafe-inline'` 또는 넓은 wildcard 사용
- Spring Security headers 비활성화

예외 문서에는 비즈니스 필요성, 허용 범위, 적용한 sanitizer 또는 allowlist, 테스트 결과, 만료일을 포함한다.

## 참고 기준

- OWASP Cross Site Scripting Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html
- OWASP DOM based XSS Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html
- Spring Security HTTP Response Headers: https://docs.spring.io/spring-security/reference/features/exploits/headers.html
- Thymeleaf 3.1 Using Thymeleaf: https://www.thymeleaf.org/doc/tutorials/3.1/usingthymeleaf.html
- React `dangerouslySetInnerHTML` reference: https://react.dev/reference/react-dom/components/common#dangerously-setting-the-inner-html
- Next.js `next/script` guide: https://nextjs.org/docs/app/guides/scripts
