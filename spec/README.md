# XSS Spec — 3-layer structure

원본 `spec/legacy/xss.md`는 개발 가이드·검증 루브릭·규범이 한 파일에 섞인 혼합 표준이었다. 문제 두 가지:

1. **드리프트**: 슬림 변형(`spec/legacy/xss_*.md`)들이 원본과 독립적으로 손으로 작성돼 규칙이 어긋날 수 있다.
2. **eval 비효율**: 판정 프롬프트(`llm-eval/prompt.md`)가 전체를 통째로 주입 → 작은/로컬 모델이 붕괴
   (gemma2:2b: full 6.7% vs slim 93.3%. 상세 → `reports/eval-results.md`).

이를 **코어 SSOT + 오버레이** 구조로 해소한다.

```
spec/
  core/xss-core.md        ← SSOT: 규범 규칙만 (XSS-Cn ID). 프레임워크 무관.
  verify/xss-judge.md     ← 검증 오버레이: 판정 절차+verdict. eval이 먹는 건 core+verify.
  dev/nextjs-vercel.md    ← 개발 오버레이 (authoring). core ID 인용.
  dev/spring.md           ← 개발 오버레이 (authoring). core ID 인용.
```

- **규칙 본문은 core에만 존재**한다. 오버레이는 `XSS-Cn` ID로만 인용 → 드리프트 차단.
- **eval(판정)** = `core + verify` 만 주입 (dev 오버레이 제외) → 슬림 + 결정적.
- **개발 skill(예: Next.js/Vercel)** = `core + dev/<stack>` 사용.

## eval 스펙 태그

`llm-eval/run_eval_local.py`의 `SPECS`:
- `v1` = `spec/legacy/xss.md` (full, 베이스라인)
- `v6` = `spec/legacy/xss_final_optimized.md` (기존 ad-hoc slim)
- `v7` = `[spec/core/xss-core.md, spec/verify/xss-judge.md]` (SSOT 파생 slim, **현행 정본**)

결과: `reports/eval-results.md`(스펙 v1/v6/v7 판정 성능), `reports/model-sweep-mlx.md`(모델 효율 프런티어).
