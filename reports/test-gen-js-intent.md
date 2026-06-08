# JS Intent + Jest-Template — MLX-LM (DOM track)

Model emits intent; runner_js renders a Jazzer.js-compatible Jest test; scored by differential `jest` exit code. Cases: domresult (007/008), domhref (009).

model | json_ok | discriminates | per-case
--- | ---: | ---: | ---
Coder-3B-js | 4/4 | 4/4 | domresult:D domhref:D reacthtml:D reactscript:D

## 결론

Coder-3B intent + 결정적 Jest 렌더러 = **4/4 discriminate** (DOM 2 + React 2 시나리오, 6개 JS/TSX 케이스 커버).
- 렌더러가 Jest 문법을 소유 → 생성물은 항상 실행 가능(Java 트랙의 괄호 슬립 같은 문제 없음).
- 차등 채점은 `jest` exit code (Java의 ConsoleLauncher exit code와 동일 메커니즘).
- 생성 테스트는 **Jazzer.js-호환 Jest** 포맷 → 퍼징 서버에 시드로 전달.

스택: jest@29 + jest-environment-jsdom (DOM), babel(@babel/preset-react,typescript) + react-dom/server
(React), isomorphic-dompurify, TextEncoder 폴리필(jest.setup.js).
