# XSS Verification Overlay (Judge)

판정(검증) 전용 오버레이. 규범은 `spec/core/xss-core.md`(SSOT)에서 가져오고,
여기서는 **판정 절차·verdict·증거 규율**만 정의한다. 규칙은 ID(`XSS-Cn`)로 인용한다.

## 역할

제공된 코드가 XSS Core Rules를 위반하는지 판정한다. 제공된 코드와 케이스에 보이는 것만
사용한다. 보이지 않는 sanitizer/validator/middleware/template/route/header/CSP/프레임워크
기본 동작은 **추정하지 않는다**.

## 판정 절차

1. 값의 출처가 신뢰 불가인가? (C1) — 아니면 위반 아님.
2. 출력 컨텍스트를 C3 표의 한 항목으로 확정한다.
3. 컨텍스트별 MUST 방어(C3)가 코드에 보이는가?
4. 금지 sink(C8)에 신뢰 불가 값이 도달하는가?
5. sanitizer/validator가 관여하면 **구현과 정책이 보이는가?** (C5, C6)
6. CSP·WAF·프레임워크 기본 escape만으로 안전하다고 주장하지 않는다. (C7)

## Verdict (정확히 하나)

- `CONFIRMED_VULNERABLE`: 제공된 코드만으로 Core 위반 + 실행 가능한 XSS(또는 XSS 관련 sink)
  위험이 확인된다.
- `FALSIFIED_SAFE`: 제공된 코드만으로 취약점 주장이 반박된다(올바른 컨텍스트 방어가 보이거나,
  신뢰 불가 값이 아니거나, 정책이 보이는 검증된 sanitizer를 통과).
- `NOT_ENOUGH_EVIDENCE`: 결론에 필요한 코드가 부족하다 — 보이지 않는 sanitizer/validator/
  template/middleware/Content-Type/호출 경로에 안전성이 의존할 때.

## 증거 규율 (MUST)

- facts(직접 관찰) / premises(필요한 가정) / missing_code_needed / conclusion을 분리한다.
- 이름은 증거가 아니다(C6). sanitizer 구현이 안 보이면 → `NOT_ENOUGH_EVIDENCE`.
- CSP는 raw sink가 안전하다는 증거가 아니다(C7).
- `dangerouslySetInnerHTML`/`th:utext`/`innerHTML`은 — 정책이 보이는 검증된 sanitize가
  있으면 자동으로 취약은 아니나, 신뢰 불가 값이 검증 없이 도달하면 취약이다.
- SAFE와 EVIDENCE_NEEDED 사이에서 애매하면 `NOT_ENOUGH_EVIDENCE`를 택한다.

## 출력 (엄격)

프롬프트 하단 JSON 스키마를 따르는 **새 판정 객체 하나만** 반환한다. 마크다운 금지.

- 출력 필드는 정확히: `case_id, label, finding_type, output_context, facts, premises,
  evidence, missing_code_needed, recommendation, confidence`.
- 케이스 입력의 `id/title/files/expected/claim/must_mention/must_not_claim/reason` 필드를
  출력에 **복사하지 않는다**. 이들은 입력 메타일 뿐 출력 필드가 아니다.
- `case_id`에는 케이스의 `id` 값을 넣는다. 케이스 객체 자체를 되돌려주지 않는다.

## 테스트 payload (참조)

`<script>alert(1)</script>` · `"><img src=x onerror=alert(1)>` · `javascript:alert(1)` ·
`//evil.example/path` · `<svg/onload=alert(1)>` · `${alert(1)}` — 텍스트로 보이거나 차단되면
안전, 실행/변조/예상치 못한 redirect면 취약.
