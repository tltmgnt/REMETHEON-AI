# Canonical JSON numeric contract (proposal)

Status: proposed; not yet implemented or parity-verified.

This contract applies only to the numeric token in the canonical JSON byte stream used
by `evidence.digest`. Object keys remain sorted by Unicode code point, strings are
UTF-8 with JSON escaping, and arrays retain input order.

## Numeric domain and normalization

1. JSON integer tokens are mathematical integers, not binary floating-point values.
   Preserve arbitrary precision and emit base-10 digits with no leading plus sign,
   no leading zeroes (except `0`), and no redundant negative sign on zero.
   This includes values outside signed/unsigned 64-bit ranges.
2. JSON fractional or exponent tokens are interpreted as IEEE-754 binary64.
   Reject values that overflow to infinity or are otherwise non-finite.
3. Emit finite binary64 values using the ECMAScript/JCS shortest-round-trip
   serialization rule (RFC 8785, section 3.2.2.3), not either language's default
   serializer. This rule defines exponent thresholds and exponent syntax.
4. Normalize negative zero (`-0.0`, `-0e0`) to the canonical token `0`.
   An integer token `-0` also canonicalizes to `0`.
5. Numeric spelling is not significant after parsing: `1.0`, `1e0`, and `1.000`
   have the same binary64 value and canonical token `1`. Integer `1` also emits
   `1`; digest canonicalization does not preserve a lexical integer/float distinction.
6. Reject non-standard JSON constants `NaN`, `Infinity`, and `-Infinity`, including
   when nested in arrays or objects.

## Acceptance criteria

- Python and Rust produce identical canonical UTF-8 bytes and SHA-256 for every
  shared fixture.
- Parsing does not route arbitrary-precision integer tokens through binary64.
- Float fixtures cover both sides of JCS decimal/exponent thresholds, exponent
  sign formatting, subnormal values, the largest finite binary64, rounding ties,
  and signed zero.
- Invalid/non-finite inputs fail closed in both implementations.
- The differential test compares canonical bytes as well as digest outputs; matching
  hashes alone is not a useful diagnostic for a serialization mismatch.
- Keep the parity registry at `differential_tests_pending` until these criteria
  pass in CI and the implementation/evidence is reviewed.

## Reference

RFC 8785: JSON Canonicalization Scheme (JCS), particularly number serialization.
This proposal deliberately retains arbitrary-precision JSON integers as a
REMETHEON extension; therefore it is not a claim of full RFC 8785 compliance.
