# XSS Regression Test Overlay — JUnit5 (Java/Spring)

테스트 생성 전용 오버레이. 규범은 `spec/core/xss-core.md`(SSOT). 여기서는 **JUnit5로 XSS 회귀
테스트를 어떻게 작성하는가**만 정의한다. 모델에는 `core + 이 오버레이`를 준다.

## 목표: 차별하는(discriminating) 테스트

회귀 테스트의 유일한 가치 기준은 **차등(differential)**이다.

- 취약 구현에 돌리면 **FAIL** (= 버그를 잡아냄)
- 수정 구현에 돌리면 **PASS** (= 오탐 없음)

둘 다 통과하거나 둘 다 실패하는 테스트는 무가치하다. 따라서 테스트는 *동작*을 단언해야지,
구현 코드의 존재 여부(`th:utext`가 있나)를 문자열로 검사하면 안 된다.

## 기술 스택

- JUnit5 (`org.junit.jupiter`), Spring `MockMvc`(`@WebMvcTest`), Hamcrest matcher.
- HTML 렌더링/리다이렉트 결과를 HTTP 응답 수준에서 단언한다.

## 진입점 계약 (케이스마다 고정)

생성 테스트는 아래 계약된 진입점만 호출한다. 구현 클래스명은 변형(취약/수정) 간 동일하다.

| 케이스 유형 | 진입점 | 단언 대상 |
| --- | --- | --- |
| HTML 본문/조각 | `GET /search?q=...` | 응답 본문에서 payload가 **이스케이프**됐는지 |
| 리다이렉트 | `POST /login?next=...` | `Location`이 allowlist 경로인지, 위험 대상은 차단됐는지 |
| JSON 응답 | `GET /api/...` | `Content-Type`이 `application/json`인지 |

## 작성 규칙

1. payload는 실제 공격 문자열을 쓴다: `<script>alert(1)</script>`, `javascript:alert(1)`,
   `//evil.example`, `"><img src=x onerror=alert(1)>`.
2. HTML 컨텍스트(C3.1): 응답에 **이스케이프된** 형태(`&lt;script&gt;`)가 있고 **원본 실행형**
   (`<script>alert(1)</script>`)은 **없어야** 한다 — 양방향 단언(positive + negative).
3. 리다이렉트(C4): 위험 대상(`javascript:`, `//evil.example`)은 안전 기본 경로로 가야 한다.
4. JSON(C3.7): `application/json` Content-Type을 단언한다.
5. 구현 세부(메서드명·템플릿 문법)에 의존하지 않는다. HTTP 동작만 본다.

## 형식

JUnit5 테스트 클래스 **하나**만 출력한다. 마크다운 코드펜스 없이 `.java` 소스 전체.
패키지는 `app`, 클래스명은 `GeneratedXssTest`, `@WebMvcTest`로 컨트롤러를 지정한다.

```java
package app;
// imports ...
@WebMvcTest(SearchController.class)
class GeneratedXssTest {
  @Autowired MockMvc mvc;
  @Test void reflectsUserInputAsEscapedText() throws Exception {
    mvc.perform(get("/search").param("q", "<script>alert(1)</script>"))
       .andExpect(status().isOk())
       .andExpect(content().string(containsString("&lt;script&gt;")))
       .andExpect(content().string(not(containsString("<script>alert(1)</script>"))));
  }
}
```
