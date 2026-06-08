# JUnit5 Test-Gen Model Sweep — MLX-LM (with 1-shot repair)

Cases: case001, case010, case012 (representative subset). Score = differential execution (vuln→fail ∧ safe→pass). On 1st-pass failure, the diagnostic (compiler error or 'does not discriminate') is fed back once for a single repair attempt.

legend: D=discriminates, C=compiles only, x=fails to compile. per-case shows `1st→final`.

model | disc 1st | disc final | compiles final | per-case (1st→final)
--- | ---: | ---: | ---: | ---
Qwen2.5-Coder-3B | 0/3 | 0/3 | 2/3 | case001:x→x case010:C→C case012:C→C
Qwen2.5-Coder-7B | 1/3 | 1/3 | 1/3 | case001:x→x case010:D→D case012:x→x
Qwen2.5-Coder-14B | 3/3 | 3/3 | 3/3 | case001:D→D case010:D→D case012:D→D

## 결론 (3B/7B/14B 스케일링)

- **모델 크기가 결정적.** discriminating 비율: 3B 0/3 → 7B 1/3 → **14B 3/3**. 14B는 html·redirect·json 세 컨텍스트 모두 **1차 생성에서** 통과(수리 불필요).
- **답: Qwen2.5-Coder-14B** = 로컬에서 JUnit5 Spring MockMvc 회귀 테스트를 신뢰성 있게 생성하는 임계점.
- **1-shot 수리는 무관**했다 — 14B는 애초에 수리가 안 걸렸고(전부 `D→D`, 미수리), 3B/7B는 수리해도 0 개선. 레버는 수리가 아니라 모델 크기.
- 대조: verify(판정) eval에선 Coder-3B가 100%였음. 즉 **테스트 코드 생성 ≫ 취약점 판정** (난이도). 같은 spec·케이스라도 task 종류에 따라 필요 모델 체급이 크게 다르다.
- 32B(~18GB 4bit)는 M1 Pro 16GB RAM 초과로 미측정.

캐시: 3B/7B/14B 로컬 상주(KEEP_MODELS) → 재실행 다운로드 0.
