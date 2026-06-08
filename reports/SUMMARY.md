# Security-Spec — 전체 요약 (마스터)

이 저장소가 무엇을 했고, 무엇을 결론냈으며, 다음에 무엇을 할지 한 곳에 정리한다.
세부는 각 `reports/*.md`, `spec/`, `test-eval/`, `llm-eval/` 참조.

## 프로젝트 한 줄

XSS 대응 **표준(spec)** + 그 표준을 LLM에 적용해 **(1) 취약점 판정**과 **(2) 회귀 테스트 생성**을
시키고 **어떤 모델이 가장 효율적인지** 측정하는 실험 저장소. 생성 테스트는 **Jazzer / Jazzer.js
퍼징 서버**의 시드로 넘어간다.

## 진행한 4개 실험 스레드

### 1. 스펙 구조: 모놀리식 → 코어 SSOT + 오버레이
- `xss.md`(원본, `spec/legacy/`로 이동)는 규범+개발가이드+판정루브릭이 섞인 모놀리식.
- → `spec/core/`(SSOT, `XSS-Cn` ID) + `spec/verify/`(판정) + `spec/dev/`(스택별 작성) + `spec/test/`(테스트 생성).
- 규칙 본문은 core에만, 오버레이는 ID 인용 → 드리프트 차단.

### 2. 판정(verify) eval — `reports/eval-results.md`
- 프롬프트에 스펙 전체 주입. **작은 모델은 비대 스펙에서 붕괴**(gemma2:2b: full 6.7% → slim 93~100%).
- 큰 모델(gemini-flash-lite)은 full/slim 모두 100%. → **검증 스펙 슬림화 이득은 로컬/소형 모델에서 결정적.**
- SSOT 파생 slim 스펙(v7)이 라벨 정확도 1위.

### 3. 런타임 벤치 — `mlx-bench/RESULTS.md`
- MLX-LM vs Ollama(M1 Pro 16GB). MLX 생성 ~8–12% 빠름. **prompt-cache**로 고정 prefix prefill ~30% 절약.
- 로컬 모델 평가에 MLX 채택.

### 4. 테스트 생성(test-gen) eval — `test-eval/`, `reports/test-gen-*.md`
- 채점 = **차등 실행**(생성 테스트가 취약 구현엔 FAIL, 수정 구현엔 PASS). gold로 하니스 정확성 검증.
- **raw 코드 직접 생성**: 작은 모델 붕괴, 14B만 로직 7/7 — 그러나 표면 4/7(전부 닫는 괄호 1개 슬립).
  LLM 1-shot 수리는 무효(temp 0 동일 재현).
- **intent-JSON + 결정적 템플릿**으로 전환(아래) → 컴파일 실패 소멸, 소형 모델로 충분.

## 검증된 최종 아키텍처

```
LLM         : 테스트 의도(payload + check_type)만 JSON 출력   ← Coder-3B로 충분
Renderer    : JUnit5(Java) / Jest(JS·TSX) 코드를 결정적으로 생성 → 항상 컴파일
Differential: vuln→fail / safe→pass (exit code)로 채점
            → Jazzer(JVM) / Jazzer.js(Node) 퍼징 서버에 시드로 전달
```

두 트랙:
- **Java 7케이스**: JUnit5 `@WebMvcTest`, jbang + ConsoleLauncher. (001·002·010·012·013·014·015)
- **JS/TSX 6케이스**: Jest(+jsdom, react-dom/server). 4 시나리오(domresult·domhref·reacthtml·reactscript).
- `NOT_ENOUGH_EVIDENCE`(003·011)는 정의된 동작이 없어 test-gen 제외(verify엔 유지).

## 효율 정답

| 방식 | Java 7 | JS 4 | 비용 |
| --- | --- | --- | --- |
| Coder-14B **raw-Java** | 4/7 (컴파일 3실패) | — | 토큰 ~2100 |
| **Coder-3B intent+템플릿** | **7/7** | **4/4** | 토큰 ~270, ~29s |
| Coder-1.5B intent+템플릿 | 5/7 | — | 토큰 ~270, ~14s |

> **Qwen2.5-Coder-3B + intent-JSON + 결정적 템플릿** = 전 13 테스트 케이스를 컴파일-안전한
> discriminating 테스트로, 14B raw 대비 ~1/10 토큰·수 배 빠르게 생성.
> 효율 무릎(knee) = **3B** (verify·test-gen 양쪽 동일). 1.5B는 5/7로 하락.

## 핵심 교훈

1. 스펙은 슬림할수록 소형 모델에 유리(판정).
2. LLM에게 **raw 코드를 직접** 시키지 말 것 — 사소한 syntax slip이 치명적이고 LLM 수리는 무효.
   **intent + 결정적 렌더러**가 정답(논문 흐름과 일치: YATE/TestART의 rule/template repair).
3. 그러면 **모델 크기 의존이 사라진다** — 비싼 14B보다 싼 3B가 안정성·비용 모두 우위.

## 다음 단계 (미완) — 실제 코드 일반화 검증

지금까지 결과는 **우리가 만든 15개 합성 케이스 + 손으로 짠 vuln/safe 짝 + 시나리오를 모델에
떠먹여준** 조건. **thesis의 가장 약한 고리** = "우리가 안 만든 실제 코드에서도 되는가".

검증 계획:
- 실제 repo(예: Spring PetClinic, Next.js 샘플)의 **실 컨트롤러/컴포넌트**를 입력.
- 시나리오·진입점을 **떠먹이지 않고** 모델이 스스로 (a) sink/컨텍스트 식별, (b) intent 산출하는지.
- 손으로 짠 vuln/safe 짝 없이 차등 채점을 어떻게 할지(= 수정본 자동 생성 또는 mutation) 설계 필요.
- 통과하면 제품화(파이프라인 CLI), 실패하면 그 격차가 다음 작업.
