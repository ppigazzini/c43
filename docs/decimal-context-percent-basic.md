# Decimal context analysis for basic percentage functions

## Scope

This analysis covers `fnPercent` and `fnPercentT` for real inputs.  The
statistics-based percentage functions, margin calculations and mean-relative
forms need separate multi-operation analyses.

## `fnPercent`

`percentReal` evaluates `x*y/100`.  The division by 100 is an exact decimal
exponent adjustment, so the only rounded operation is the multiplication.  A
single correctly rounded multiplication in `ctxtReal34` returns the required
real34 result directly.  A context below 34 digits cannot represent every
exact real34 product.  The existing `ctxtReal34` call is minimal.

## `fnPercentT`

`percentTReal` evaluates `100*x/y`.  Multiplication by 100 is again an exact
exponent adjustment.  The division is the sole rounded operation.  Under the
requested correctly rounded division assumption,

```
fl34(100*x/y) = RN34(100*x/y).
```

The error is at most one half ulp in nearest modes and less than one ulp in a
directed mode.  The former p39 operation added five working digits before a
second conversion to real34, but those digits cannot improve the result model
once 39-to-34 conversion differences are excluded.  The public call now uses
`ctxtReal34`.

Scaling the numerator changes only its decimal exponent.  The division
determines real34 overflow or underflow, including inputs at both real34
exponent limits.  The added file-driven cases exercise those limits.

Zero-denominator and special-result branches are selected before the division
and are independent of coefficient width.
