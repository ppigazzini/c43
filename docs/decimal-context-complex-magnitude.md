# Decimal context analysis for complex magnitude

## Scope

This analysis covers the real34 result route through `magnitudeCplx`,
`complexMagnitude2` and `complexMagnitude`.  Matrix and solver callers are
separate because they can supply wider inputs and use the magnitude inside a
larger algorithm.

The implementation evaluates

```
p = RN(a * a)
s = RN(b * b + p)
r = sqrt(s)
```

at 39 digits, then converts `r` to real34.

## Finite error bound

For a nearest-mode decimal context with `p` digits, use
`u = 0.5 * 10^(1-p)`.  Let the exact squared magnitude be
`S = a^2 + b^2`.  The rounded product changes `a^2` by at most `u*a^2`, and
the fused multiply-add rounds its complete sum once.  As all terms are
non-negative,

```
|s - S| / S <= 2*u + u^2 = E.
```

The exact square-root propagation is bounded by

```
|sqrt(s) - sqrt(S)| / sqrt(S) <= E / (1 + sqrt(1-E)).
```

The square-root operation adds at most one further `u` relative error.  At
39 digits, `u = 5E-39`; including the product between the two bounds gives a
total below `1.01E-38`.  This leaves almost five decimal guard digits before
the real34 conversion.

At 34 digits, the same bound approaches `1.01E-33`, so the two rounded
operations plus square root do not retain a complete 34-digit margin.  A
context narrower than 34 digits is also unable to represent all exact real34
magnitudes.  Among the established contexts, `ctxtReal39` is therefore the
narrowest suitable choice.

The accepted 39-to-34 double-rounding difference is outside this decision.

## Range and special values

Finite real34 components have adjusted exponents from -6176 through 6144.
Their squares have adjusted exponents from -12352 through 12288, inside the
wide exponent range of `ctxtReal39`.  The working calculation therefore does
not overflow or underflow before the real34 conversion.  An exact zero pair
produces zero.

NaN and infinity results follow the existing multiply, fused multiply-add and
square-root wrapper semantics.  No coefficient-width increase changes those
classifications.

## Decision

Keep `ctxtReal39` in `magnitudeCplx`.  `ctxtReal51` and `ctxtReal75` add no
useful accuracy for a real34 result, while `ctxtReal34` lacks a proven final
34-digit margin for this three-operation route.

