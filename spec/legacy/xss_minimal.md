# XSS 대응 표준 (최소화 버전)

## 목적
신뢰할 수 없는 값이 출력 컨텍스트에 따라 실행 가능한 코드로 반영되지 않도록 한다.

## 판정 원칙
1. **신뢰 경계:** 모든 외부 입력(Query, Body, Header, Cookie, DB, API 등)은 신뢰할 수 없는 값으로 취급한다.
2. **출력 컨텍스트 식별:** 값이 HTML 본문, 속성, URL, JavaScript, CSS, HTML 조각 중 어디로 출력되는지 먼저 확인한다.
3. **방어 기법 적용:** 
   - 텍스트 노출 시: 컨텍스트별 인코딩 또는 텍스트 전용 렌더링 함수 사용.
   - HTML 노출 시: 검증된 Sanitizer(DOMPurify, jsoup 등) 사용 및 허용 정책(Allowlist) 확인.
   - URL/리다이렉트 시: Scheme(http, https) 및 Host 허용 목록 검증.

## 금지 사항
- 신뢰할 수 없는 값을 `innerHTML`, `dangerouslySetInnerHTML`, `th:utext`, `out.println` 등에 직접 전달.
- URL 검증 없이 `href`, `src`, `redirect` 등에 사용.
- 사용자 입력을 `<script>`, inline event handler, `eval` 등에 삽입.
- 블랙리스트 필터(특정 태그 제거 등)만 사용.

## AI 판정 기준
- **CONFIRMED_VULNERABLE:** 코드상에서 표준 위반과 XSS 위험이 확인됨.
- **FALSIFIED_SAFE:** 보안 표준에 따른 방어 로직이 확인되어 취약점 주장이 반박됨.
- **NOT_ENOUGH_EVIDENCE:** Sanitizer 구현체, Validator 설정, 템플릿 환경 등 판정에 필요한 핵심 코드가 누락됨. 
  - *주의:* 함수의 이름만 보고 안전하다고 가정해서는 안 됨.

## 리뷰 체크리스트
- 모든 외부 입력이 적절한 인코딩/필터링을 거치는가?
- 위험한 Sink 함수를 사용하고 있는가?
- 리다이렉트/URL 이동 시 허용 목록을 검증하는가?
- HTML 조각 렌더링 시 신뢰할 수 있는 Sanitizer를 사용하는가?
