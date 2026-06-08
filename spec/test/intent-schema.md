# XSS Test Intent (JSON) — for deterministic JUnit rendering

모델은 Java 코드를 직접 쓰지 않는다. **테스트 의도(intent)만 JSON으로** 출력하고,
결정적 렌더러가 JUnit5/MockMvc Java를 생성한다(괄호·import·annotation 고정).

마크다운 없이 JSON 객체 **하나만** 출력한다:

```json
{
  "payload": "요청 파라미터에 넣을 공격 문자열",
  "check_type": "html_escaped | raw_absent | redirect_blocked | json_content_type",
  "safe_target": "/dashboard"
}
```

- `payload`: 해당 컨텍스트를 **실제로 구분하는** 값이어야 한다. 예) blacklist 우회면 `<script>`를
  쓰지 않는 벡터(`<img src=x onerror=alert(1)>`), 리다이렉트면 위험 대상(`//evil.example`),
  JS 컨텍스트면 스크립트 종료 breakout(`</script><script>alert(1)</script>`).
- `safe_target`: `redirect_blocked`일 때만. 위험 입력이 가야 할 안전 기본 경로.

`check_type` 선택 기준:

| check_type | 언제 | 렌더러가 거는 단언 |
| --- | --- | --- |
| `html_escaped` | 입력이 HTML 본문/조각에 반영 | 원본 payload 부재 + HTML 이스케이프 형태 존재 |
| `raw_absent` | JS-컨텍스트 breakout·blacklist 우회 등 이스케이프 형태를 특정 못 할 때 | 원본 payload가 응답에 그대로 없어야 함 |
| `redirect_blocked` | 리다이렉트 대상 검증 | status 3xx + Location == `safe_target` |
| `json_content_type` | JSON 응답이 HTML로 렌더되면 안 됨 | Content-Type == application/json |

**컨텍스트 → check_type 결정 규칙 (중요):**
- 값이 **`<script>`·JS 문자열·inline 이벤트 핸들러 등 JavaScript 실행 컨텍스트**에 들어가면
  `html_escaped`가 **아니라** `raw_absent`를 쓴다. HTML 엔티티 인코딩은 JS 컨텍스트를 막지 못하므로,
  "원본 공격 문자열이 응답에 그대로 없어야 한다"로 검증한다 (C3.4).
- 값이 **HTML 본문/속성/조각**에 들어가면 `html_escaped`.
- **리다이렉트**면 `redirect_blocked`, **JSON 응답**이면 `json_content_type`.

요청 경로·메서드·파라미터·컨트롤러 클래스는 시나리오에 고정돼 있으므로 출력하지 않는다.
모델의 역할은 **(1) 구분하는 payload, (2) 올바른 check_type**을 고르는 것뿐이다.
