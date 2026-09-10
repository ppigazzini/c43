# Decimal context analysis for delta percentage

## Scope

This analysis covers the two-real-input route through `fnDeltaPercent` and
`deltaPercentReal`:

```
f(x,y) = 100 * (x-y) / y.
```

Statistics-based mean-relative variants are separate.

## Error analysis

Let `u = 0.5 * 10^(1-p)` for a p-digit nearest-mode working context.  When
`x` and `y` are close enough for cancellation to be severe, their difference
is exact because the operands are within a factor of two.  Otherwise the
rounded subtraction gives

```
d_hat = (x-y) * (1 + delta1),  |delta1| <= u.
```

The correctly rounded division contributes a second relative error bounded by
`u`.  Multiplication by 100 is an exact decimal exponent adjustment.  For a
finite non-zero result,

```
|f_hat-f| / |f| <= 2*u + u^2.
```

At p39 this is less than `1.01E-38`, leaving almost five decimal guard digits
before conversion to real34.  At p34 it is slightly above `1E-33`, which does
not retain a complete 34-digit margin.

The p39 exponent range also contains the exact difference and quotient for
all real34 input exponents.  The final conversion applies real34 overflow or
underflow semantics.

## Direct 34-digit counterexample

For

```
x = 0.001000000000000000000000000000000001
y = 0.01100000000000000000000000000000001
```

an independent 160-digit decimal evaluation gives

```
f(x,y) =
-90.90909090909090909090909090909090826446280991735537190082644628099248685199098422238918106686701727955740728092343419165357557543883676599338097869618940584039
```

The correctly rounded real34 result ends in `091`; sequential p34 subtraction
and division instead end in `092`.  This is an intermediate-subtraction error,
not an accepted 39-to-34 conversion difference.

The file-driven case subtracts the independently computed result and scales
the residual by `1E40`.  A p34 implementation produces `1E8`; p39 produces
zero.

## Decision

Keep `ctxtReal39` in `fnDeltaPercent`.  Wider contexts do not improve the
real34 result model, while p34 is demonstrably insufficient for the existing
two-operation route.  Zero-denominator branches are selected before these
operations and are independent of coefficient width.
