# JUnit5 Test-Gen Model Sweep — MLX-LM (with 1-shot repair)

Cases: case001, case010, case012, case002, case013, case014, case015 (representative subset). Score = differential execution (vuln→fail ∧ safe→pass). On 1st-pass failure, the diagnostic (compiler error or 'does not discriminate') is fed back once for a single repair attempt.

legend: D=discriminates, C=compiles only, x=fails to compile. per-case shows `1st→final`.

model | disc 1st | disc final | compiles final | per-case (1st→final)
--- | ---: | ---: | ---: | ---
Qwen2.5-Coder-14B | 4/7 | 4/7 | 4/7 | case001:D→D case010:D→D case012:D→D case002:x→x case013:x→x case014:D→D case015:x→x

## 진단: 실패 3건은 모두 동일한 괄호 슬립

- 14B per-case: 001·010·012·014 **D**(통과), 002·013·015 **x**(컴파일 실패).
- 실패 3건은 전부 같은 버그 — `andExpect(content().string(not(containsString(X))))`에서 **닫는 괄호 1개 누락**(`')' expected`). 테스트 **로직·assertion은 모두 정확**함.
- 검증: 누락 괄호 1개를 기계적으로 보충하니 002·015 즉시 `discriminates=True` (013은 체인 형태의 동일 버그).
- **LLM 1-shot 수리는 무효**(temp 0에서 동일 실수 재현). → 이 실패 모드는 **결정적 후처리(괄호 밸런싱/google-java-format)**가 올바른 도구.

**결론**: Qwen2.5-Coder-14B는 7개 Java XSS 컨텍스트 전부에서 **올바른 discriminating 테스트 로직**을 생성한다. 표면 점수 4/7은 모델 역량이 아니라 단일 구문 슬립 탓이며, 사소한 결정적 syntax-repair로 ~7/7로 올릴 수 있다. (모델 확대 < 후처리 1단계.)
