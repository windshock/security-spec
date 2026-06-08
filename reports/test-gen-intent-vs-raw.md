# Intent-JSON + Template vs Raw-Java — MLX-LM

Model emits test INTENT (payload + check_type); deterministic renderer makes the JUnit5 Java. Score = differential execution on the rendered test. Cases: case001, case010, case012, case002, case013, case014, case015 (7 Java).

model | json_ok | discriminates | gen_tokens(total) | wall(s)
--- | ---: | ---: | ---: | ---:
Coder-1.5B-intent | 7/7 | 5/7 | 271 | 14.4
Coder-3B-intent | 7/7 | 7/7 | 272 | 29.3
Coder-7B-intent | 7/7 | 7/7 | 288 | 62.8

Reference (raw-Java mode, earlier run): Coder-14B = 4/7 discriminate, 3/7 compile-fail (all single paren slips; logic correct on all 7).
