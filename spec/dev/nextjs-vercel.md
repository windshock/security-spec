# Next.js / Vercel Secure Coding Overlay (XSS)

개발(authoring) 오버레이. 규범은 `spec/core/xss-core.md`(SSOT). 여기서는 "처음부터 어떻게
작성하면 Core를 만족하는가"를 스택별 패턴으로 제시한다. 판정 기준이 아니라 구현 기본값이다.

## 기본 규칙 (C1, C3.1)

신뢰 불가 입력(searchParams, params, request body, formData, headers, cookies, 외부 API/CMS
콘텐츠, webhook, Edge Config 값)은 기본적으로 **JSX text interpolation**으로 렌더링한다.

```tsx
// Good
<div>{searchParams.q ?? ''}</div>
// Avoid — C8
<div dangerouslySetInnerHTML={{ __html: searchParams.q ?? '' }} />
```

## Raw HTML (C5, C8)

`dangerouslySetInnerHTML`을 직접 쓰지 않는다. 정책이 코드로 고정된 표준 컴포넌트로만 사용한다.

```tsx
import DOMPurify from 'isomorphic-dompurify';

export function SanitizedHtml({ html }: { html: string }) {
  const sanitized = DOMPurify.sanitize(html, { USE_PROFILES: { html: true } });
  return <div dangerouslySetInnerHTML={{ __html: sanitized }} />;
}
```

## URL / navigation (C3.3, C3.8, C4)

`router.push` / `redirect` / `NextResponse.redirect`에 searchParams·nextUrl·formData·cookie를
직접 넣지 않는다. 정적 경로 또는 allowlist 통과 내부 경로만.

```ts
const ALLOWED_PATHS = new Set(['/dashboard', '/profile']);
export function toSafeInternalPath(v?: string | null) {
  if (!v || !v.startsWith('/') || v.startsWith('//') || !ALLOWED_PATHS.has(v)) return '/dashboard';
  return v;
}
// router.push(toSafeInternalPath(searchParams.next));
```

외부 URL 이동은 URL 파서 + protocol/host allowlist 모두 확인. React의 attribute escaping은
`href`/`src`의 scheme을 안전하게 만들지 않는다.

```ts
export function toSafeHttpUrl(value: string) {
  const url = new URL(value, 'https://example.com');
  if (!['http:', 'https:'].includes(url.protocol)) throw new Error('Blocked unsafe URL');
  return url.toString();
}
```

## Script로 데이터 전달 (C3.4, C8)

`next/script`·inline script에 사용자 입력을 문자열 interpolation으로 넣지 않는다.
`data-*` 속성·JSON API·server props 등 프레임워크가 escape하는 경로를 쓴다.

```tsx
// Avoid
<Script id="t" dangerouslySetInnerHTML={{ __html: `window.k="${searchParams.q}"` }} />
// Prefer
<div data-keyword={searchParams.q ?? ''} />
```

## CSP (C7)

CSP는 유지하되 `dangerouslySetInnerHTML`·unsafe navigation·inline script 삽입을 정당화하는
근거로 쓰지 않는다. 기본 방어는 안전한 렌더링·sanitizer·URL allowlist.

## 테스트

UI/route handler가 사용자 입력을 렌더링하거나 이동에 쓰면 `spec/verify/xss-judge.md`의
payload 세트로 텍스트화/차단을 확인한다.
