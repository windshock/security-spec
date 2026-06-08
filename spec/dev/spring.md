# Spring / Thymeleaf / JSP Secure Coding Overlay (XSS)

개발(authoring) 오버레이. 규범은 `spec/core/xss-core.md`(SSOT). 스택별 안전 구현 기본값.

## 렌더링 (C3.1, C8)

Controller에서 raw HTML 문자열을 만들지 않는다. 템플릿 escape 또는 OWASP Java Encoder 사용.

```java
// Avoid — C8: 문자열 결합 HTML
model.addAttribute("resultHtml", "<b>" + q + "</b>");  // + th:utext
// Good
model.addAttribute("keyword", q);                       // + th:text
```

- Thymeleaf: 본문은 `th:text` 또는 `[[${...}]]`. `th:utext`는 sanitize된 변수에만.
- JSP: `<c:out>`, `fn:escapeXml`, 또는 `Encode.forHtml(...)`.

## Raw HTML 조각 (C5)

sanitize 전용 컴포넌트 + 코드 고정 정책. 변수명은 `safe...Html`로 sanitize 완료를 드러낸다.

```java
@Component
class HtmlSanitizer {
  private final Safelist safelist = Safelist.basic().removeTags("img").removeAttributes(":all", "style");
  String sanitize(String html) { return Jsoup.clean(html, safelist); }
}
// model.addAttribute("safeBodyHtml", htmlSanitizer.sanitize(body));  // + th:utext
```

## 리다이렉트 (C3.8, C4)

```java
private static final Set<String> ALLOWED = Set.of("/dashboard", "/profile");
@PostMapping("/login")
String login(@RequestParam(defaultValue = "/dashboard") String next) {
  if (!ALLOWED.contains(next)) return "redirect:/dashboard";
  return "redirect:" + next;
}
```

외부 이동은 `URI`로 파싱 후 scheme/host allowlist 검증. `javascript:`, `//evil.example`,
backslash·인코딩 우회는 차단(C4).

## 보안 헤더 / CSP (C7)

Spring Security 기본 헤더 유지. CSP는 명시적으로 설정하되 보조 방어선(C7).
`'unsafe-inline'`은 신규 코드 금지, inline script는 nonce/hash. 운영 전 `Report-Only`로 검증.

```java
http.headers(h -> h.contentSecurityPolicy(csp -> csp.policyDirectives(
    "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")));
```

## 테스트 (MockMvc)

```java
mockMvc.perform(get("/search").param("q", "<script>alert(1)</script>"))
    .andExpect(content().string(containsString("&lt;script&gt;")))
    .andExpect(content().string(not(containsString("<script>alert(1)</script>"))));
mockMvc.perform(post("/login").param("next", "javascript:alert(1)"))
    .andExpect(redirectedUrl("/dashboard"));
```
