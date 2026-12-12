# RuneTree multipleOf Policy — Scale-to-Integer Specification Addendum

**Status**: Adopted 2026-11-15; clarified and incorporated 2026-11-18

**Applies to**: RTJ format version 1.0 draft

## Normative Definition

A `multipleOf` declaration MUST contain a positive finite binary64 divisor. Evaluate decoded binary64 operands using the following scale-to-integer procedure. A safe integer is an integer of magnitude at most 2^53−1.

1. If the value is nonfinite, or the divisor is nonfinite or nonpositive, return false.
2. If both operands are safe integers, return whether their exact integer remainder is zero.
3. Let digits be the maximum fractional-decimal-digit count of the two operands. The count is zero for integers and for nonzero magnitudes below 10^-6. Otherwise it is the smallest nonnegative k for which a fixed-point decimal with k fractional digits rounds back to the operand under binary64 round-to-nearest, ties-to-even. This defines the shortest fixed-point digit count independently of a language's default number formatting; exponent spellings and trailing zeros in the input do not affect it.
4. Let scale be 10^digits evaluated as binary64. Multiply each operand by scale in binary64, rounding each product to nearest with ties to even.
5. Round each product to the nearest integer, with halfway ties toward positive infinity (for example, 1.5 becomes 2 and −1.5 becomes −1). Signed zero compares equal to zero.
6. If either rounded product is not a safe integer, or the rounded divisor is zero, return false.
7. Return whether the exact integer remainder of the rounded value divided by the rounded divisor is zero.

The divisor declaration check is distinct from constraint evaluation: a positive finite divisor outside the safe-integer range is a valid declaration, but evaluation fails when the scaled operands violate step 6. The procedure intentionally accepts 0.3 with divisor 0.1 and 5e-324 with divisor 1; the latter scales and rounds to zero. It rejects 0.31 with divisor 0.1. Arbitrary-precision implementations MUST reproduce these binary64-based results rather than substitute exact decimal divisibility.

## Relationship to the format draft

The [format draft (now the frozen contract)](../../spec/rtj/v1/candidate.md#adopted-cross-library-multipleof-policy) contains the same procedure. This revision specifies the digit-count threshold and halfway rounding explicitly without changing the adopted reader policy. Generic JSON Schema validation alone does not assess this Item-value rule.

## Rationale

Binary64 modulo alone rejects common decimal pairs such as 0.3 and 0.1. The adopted rule scales and rounds the decoded operands before checking integer divisibility. Binary64 multiplication can round; it is not generally exact. Native shortest-number formatting also differs across languages, so the normative digit-count definition takes precedence over formatter defaults. Exact decimal arithmetic is permitted only when it reproduces the procedure's observable results.
