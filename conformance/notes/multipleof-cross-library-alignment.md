# multipleOf Cross-Library Alignment Plan

Status (2026-11-15): **TypeScript, C#, Go, Rust, Python, and Java implement the unified Scale-to-Integer `multipleOf` policy in their readers.** The six readers agree on the shared decimal cases and the subnormal regression. See [RuneTree multipleOf Policy Addendum](runetree-multipleof-policy-addendum.md).

## Current status (2026-11-18)

The policy is incorporated into the November 18 format and conformance drafts and pinned baseline. The fractional-divisor supplemental expectation is now accept. Java writer and process-level assessment, formerly listed below as open, have since completed for the scoped candidate; see the Java reader evidence (`runetree-java-reader/journal/portable-reader-plan.md`, private repository). Packaged C# also passed the prior 41-case baseline with zero skips. The November 15 tables below are historical results, not qualification of the new baseline.

## Policy Decision

**Scale-to-Integer** was selected for cross-library multipleOf evaluation.

### Rationale

IEEE 754 binary64 arithmetic produces incorrect results for decimal divisibility checks
(e.g. `0.3 % 0.1 !== 0` in every language using hardware floats). The prior safe-integer-only
approach avoided the issue by restricting multipleOf to integer divisors, but this blocks
legitimate use cases like `multipleOf: 0.1` for currency validation.

**Scale-to-Integer** solves this by:
1. Counting fractional decimal digits in both value and divisor
2. Multiplying both by 10^(max digits) to produce integers
3. Checking integer divisibility on the scaled values
4. Guarding that both scaled values remain safe integers (|n| ≤ 2^53 − 1)

The normative digit-count definition avoids differences between native language formatters. Binary64 scaling can round; evaluation uses the specified rounding and safe-integer guards.

### Spec Language

The adopted policy is incorporated into the [format draft (now the frozen contract)](../../spec/rtj/v1/candidate.md#adopted-cross-library-multipleof-policy) and matching [addendum](runetree-multipleof-policy-addendum.md). Those documents define digit counting, the 10^-6 threshold, binary64 products, halfway ties toward positive infinity, and scaled safe-integer guards.

### Divisor Validation (restrict/declaration path)

A multipleOf divisor in a field constraint declaration must be a positive finite number.
The prior requirement of a positive safe integer is relaxed to allow decimal divisors.

## Library Status

| Library | multipleOf Status | Compliant with Unified Policy | Action Required |
| --- | --- | --- | --- |
| **runetree-ts** | ✅ Implemented | ✅ Yes | Done — scale-to-integer in `constraints.ts` |
| **runetree-rust** | ✅ Implemented | Matches measured unified-policy cases | Done |
| **runetree-py** | ✅ Implemented | Matches measured unified-policy cases | Done |
| **runetree-csharp** | ✅ Implemented | Matches measured unified-policy cases | Done |
| **runetree-go** | ✅ Implemented | Matches measured unified-policy cases | Done |
| **runetree-java** | ✅ Portable loading and numeric evaluator implemented | Matches measured unified-policy operand pairs and fixture verdicts | Completed subsequently; see Java reader plan |

## Implementation Plan

### Phase 1: Already Complete
- [x] runetree-ts: Unified `multipleOf` policy implemented in `src/core/constraints.ts`, `src/core/restrict.ts`
  - `fractionalDigits()` and `isMultipleOf()` helper functions
  - Test suite: `test/core/safe-integer-multiple-of.test.mjs` — 31 tests passing
  - All 115 constraint-related tests passing
  - Conformance: `value.decimal-exact` case passes

### Phase 2: C# Update (runetree-csharp)
- [x] Accept positive finite divisors in declaration validation and the schema audit.
- [x] Implement scale-to-integer evaluation with the safe-integer guard and TypeScript rounding.
- [x] Remove the fractional-divisor skip and verify `value.decimal-exact` through the harness.
- [x] Add decimal divisibility and divisor-validation regression cases.

### Phase 3: Go Update (runetree-go)
- [x] Accept positive finite divisors and scale operands with `math.Pow10` in `internal/rtj/check.go`. Round ties toward positive infinity to match TypeScript.
- [x] Require the pinned manifest verdict for `value.decimal-exact` in the conformance adapter.
- [x] Add decimal and rounding-boundary regressions and run both baselines.

### Phase 4: Java (runetree-java)

- [x] Expose `NumericConstraints.isValidMultipleOfDivisor(double)` and `satisfiesMultipleOf(double, double)` for values decoded as binary64.
- [x] Use the shortest fixed-point digit count, zero fractional digits for scientific notation, ties toward positive infinity, and the scaled safe-integer guard.
- [x] Add a regression that parses `5e-324` to `Double.MIN_VALUE` and accepts it with divisor `1`.
- [x] Wire the evaluator into the library reader. Validate declarations during RuneSet resolution and apply effective numeric constraints to stored values.
- [x] Complete writer and process-level assessment (subsequently completed; see the Java reader plan). Historical scope at the time: The library fixture run covers parse, schema, semantics, and processing. A complete normalized round trip requires a writer.

### Rust and Python follow-up

- [x] Replace exact decimal divisibility with binary64 scaling, ties toward positive infinity, scaled safe-integer guards, and integer remainder.
- [x] Add a regression for `5e-324` with `multipleOf: 1` to each library's constraint tests.
- [x] Verify the shared baseline and the subnormal fixture through both portable readers.

### No Action Required
- **runetree-se**: Frontend/editor, not a constraint-evaluating library.
- **runetree-ts-state**, **runetree-rust-state**: State layers delegate constraint evaluation to their core libraries.
- **runetree-ts-delta**, **runetree-ts-ws**, **runetree-ang-ws**: Application layers, not constraint-evaluating.

## Conformance Verification

### Results on 2026-11-15

The shared `rtj-portable-baseline-2026-11-14-candidate` manifest ran through all five portable readers. Rust's adapter used a temporary copy of the shared baseline in its expected directory layout.

| Reader | Shared baseline | `value.decimal-exact` | `value.decimal-inexact` | `5e-324` with `multipleOf: 1` |
| --- | --- | --- | --- | --- |
| TypeScript | 41 passed | Accept | Reject | Accept |
| C# | 28 passed, 13 skipped | Accept | Reject | Accept |
| Go | 37 library and 4 schema cases passed | Accept | Reject | Accept |
| Rust | 37 passed, 4 schema cases skipped | Accept | Reject | Accept |
| Python | 41 passed | Accept | Reject | Accept |

All baseline runners reported zero failures. C# includes its 13 skips in its reported pass count of 41. Both decimal cases ran in all five readers. C# and Go each passed all 20 next-baseline cases. Python's full suite passed 613 tests.

The subnormal regression uses the shared decimal-exact fixture with value `5e-324` and divisor `1`. The scale-to-integer policy assigns zero fractional digits to scientific notation and rounds the scaled value to zero, so the expected verdict is **accept**. Rust and Python previously rejected the probe under exact decimal arithmetic. Both now accept it. The permanent regressions live in the Rust and Python constraint suites, outside the pinned manifest.

The full Rust suite now passes, including corpus tests and doctests. The boundary tests accept arrays and objects with 4,096 entries and reject them at 4,097. The corpus fixture generator now permits the 4,097-entry rejection case, and the unsafe-integer `multipleOf` fixture expects the unified policy's rejection. The final run used `cargo test --offline --no-fail-fast --quiet`.

The Java numeric API matched TypeScript on 6,009 binary64 operand pairs on Temurin 18.0.2.1. These included both shared decimal fixtures (exact accepted, inexact rejected), `5e-324` with divisor `1` (accepted), and rounding and safe-integer boundary cases.

The Java library reader also accepted the subnormal under an inherited `multipleOf: 1` constraint and rejected an inexact value through the same loading path. The shared baseline's 40 parse, schema, semantic, and processing cases passed. All 20 next-baseline cases passed with the scale-to-integer fractional-divisor expectation used by the other updated readers. The round-trip fixture's input loaded in document order. Normalized serialization and exchange remain outside this run. See the Java executable plan (`runetree-java-reader/journal/portable-reader-plan.md`, private repository) for the process adapter.

## Reference

- Unified `multipleOf` implementation in TS: `runetree-ts/src/core/constraints.ts` (`fractionalDigits`, `isMultipleOf`)
- Rust implementation: `runetree-rust/src/multiple_of.rs` (`MultipleOf::divides`)
- Python implementation: `runetree-py/src/runetree/_core/constraints.py` (`_is_multiple_of`)
- Java implementation: `NumericConstraints` (`runetree-java/src/main/java/dev/runetree/rtj/NumericConstraints.java`, private repository)
- [RuneTree multipleOf Policy Addendum](runetree-multipleof-policy-addendum.md)
- Shared case manifest (`specs/conformance-baseline/cases.json`, an earlier baseline that is not published)
