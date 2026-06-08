# test-eval/ — JUnit5 회귀 테스트 생성 평가 (차등 실행)

"어떤 모델이 XSS 회귀 테스트(JUnit5) 코드를 잘 만드는가"를 측정하는 하니스.
verify eval(라벨 일치)과 달리, **생성된 테스트를 실제로 실행**해 채점한다.

## 채점 기준: 차등 실행 (differential execution)

생성된 테스트는 같은 시나리오의 두 구현에 각각 돌린다.

- **취약 구현 → FAIL** (버그를 잡아냄)
- **수정 구현 → PASS** (오탐 없음)

`discriminates = (vuln→fail) ∧ (safe→pass)`. 둘 다 통과/실패면 무가치한 테스트.
판정 신호 = JUnit Platform ConsoleLauncher **exit code** (0=all pass, 1=fail).

## 실행 스택: jbang + ConsoleLauncher (Maven 불필요)

jbang 0.138엔 `jbang test`가 없어, **ConsoleLauncher를 `--main`으로** 돌린다.
모델은 평범한 JUnit5 클래스만 출력하고, 하니스가 `--deps`/`--sources`/`--files`로
의존성과 fixture(취약 또는 수정 컨트롤러+템플릿)를 주입한다.

검증된 호출 (케이스 001, @WebMvcTest, ~3s/run 워밍 후):

```bash
DEPS="org.springframework.boot:spring-boot-starter-web:3.2.5,\
org.springframework.boot:spring-boot-starter-thymeleaf:3.2.5,\
org.springframework.boot:spring-boot-starter-test:3.2.5,\
org.junit.platform:junit-platform-console:1.10.2"

jbang --main org.junit.platform.console.ConsoleLauncher \
  --deps "$DEPS" \
  --sources test-eval/fixtures/case001/App.java,test-eval/fixtures/case001/<variant>/SearchController.java \
  --files "templates/search.html=test-eval/fixtures/case001/<variant>/templates/search.html" \
  <GeneratedTest.java> \
  execute --select-class=app.<TestClass> --details=summary --disable-banner
# exit 0 = pass, exit 1 = fail
```

주의: jbang은 스크립트 뒤 인자를 그대로 넘기므로 `--`를 붙이지 않는다. `execute` 토큰은 필요.

## 디렉터리

```
test-eval/
  fixtures/caseNNN/
    App.java                      # 공유 @SpringBootApplication
    vuln/SearchController.java + templates/...   # 취약 구현
    safe/SearchController.java + templates/...   # 수정 구현
  gold/caseNNN/GoldXssTest.java   # 사람이 쓴 기준 테스트(하니스 검증용)
  predictions/                    # (예정) 모델별 생성 테스트
```

## 대상 케이스

`llm-eval/cases.jsonl` 중 **CONFIRMED_VULNERABLE + FALSIFIED_SAFE 13개**.
`NOT_ENOUGH_EVIDENCE`(003, 011)는 정의된 안전/취약 동작이 없어 차별 테스트 불가 → 제외.
(NEE는 verify eval에선 15개 그대로 유지.)

## 진입점 계약

생성 테스트가 하니스에 바인딩되도록, 케이스마다 고정 진입점을 모델에 알려준다.
HTML: `GET /search?q=`, 리다이렉트: `POST /login?next=`, JSON: `GET /api/...`.
규범·작성 규칙은 `spec/test/junit5-xss.md`.

## 두 트랙 (Java / JS) — 퍼징 서버 정합

| 트랙 | 케이스 | 테스트 포맷 | 실행기(차등 채점) | 퍼징 서버 |
| --- | --- | --- | --- | --- |
| Java | 7 (001·002·010·012·013·014·015) | JUnit5 `@WebMvcTest` | jbang + ConsoleLauncher exit code | Jazzer (JVM) |
| JS/TSX | 6 (007/008·009·004/005·006) | Jest (`test()`) | `jest` exit code | Jazzer.js (Node) |

JS 시나리오(4): `domresult`(007/008), `domhref`(009), `reacthtml`(004/005), `reactscript`(006).
JS 하니스는 `test-eval/js/`(jest@29 + jsdom, react-dom/server + babel for TSX, isomorphic-dompurify).

## 검증된 아키텍처: intent-JSON + deterministic 렌더러

모델이 raw 코드(Java/Jest)를 직접 쓰면 사소한 syntax slip(닫는 괄호 등)으로 컴파일 실패가 잦다
(14B raw-Java도 3/7 컴파일 실패 — 전부 괄호 1개). 그래서:

```
LLM         : 테스트 의도(payload + check_type)만 JSON 출력   ← 소형 모델로 충분
Renderer    : JUnit5(render_junit.py) / Jest(runner_js.py) 코드 생성 → 항상 컴파일
Differential: vuln→fail / safe→pass (exit code)
            → Jazzer / Jazzer.js 퍼징 서버에 시드로 전달
```

## 핵심 결과 (효율 정답)

| 방식 | Java 7 | JS 4 | 비용 |
| --- | --- | --- | --- |
| Coder-14B **raw-Java** | 4/7 (컴파일 3실패) | — | 토큰 ~2100, 느림 |
| **Coder-3B intent+템플릿** | **7/7** | **4/4** | 토큰 ~270, 29s |
| Coder-1.5B intent+템플릿 | 5/7 | — | 토큰 ~270, 14s |

**정답: Qwen2.5-Coder-3B + intent + 결정적 템플릿** — 전 13 케이스(7 Java + 6 JS/TSX) discriminating
테스트를 컴파일-안전하게, 14B raw 대비 ~1/10 토큰·수 배 빠르게 생성. 효율 무릎 = 3B(1.5B는 5/7로 하락).
결과: `reports/test-gen-intent-vs-raw.md`(Java), `reports/test-gen-js-intent.md`(JS),
`reports/test-gen-14b-java-full.md`(raw-Java 비교), `reports/test-gen-sweep-mlx.md`(3B/7B/14B raw).

## 스크립트

- `runner.py` / `render_junit.py` — Java 차등 러너 / JUnit5 렌더러 (`selftest`, `gold`)
- `runner_js.py` — JS 차등 러너 + Jest 렌더러 (`selftest`)
- `sweep_mlx.py` — raw-Java 모델 스윕 (1-shot repair 포함)
- `sweep_intent_mlx.py` — Java intent+템플릿 스윕
- `sweep_intent_js_mlx.py` — JS intent+템플릿 스윕
- spec: `spec/test/junit5-xss.md`, `spec/test/intent-schema.md`
