# Linear interpolation decimal context

## Scope and result

This audit covers `linpol`, the public `LINPOL` entry, real and complex decimal128 coefficients, and the time, date, angle, and scalar combinations that
use the same numeric kernel. Short and long integer arithmetic is outside this audit, although converted integer operands continue to use the
existing wide conversion context.

The finite kernel retains `ctxtReal75`. Linear interpolation can cancel two exact 68-digit products to a decimal128-sized residue. P51 loses that
residue, so p75 is the narrowest established project context. The revised code also evaluates infinite endpoints according to their interpolation
weights and gives exact precedence to `p=0` and `p=1`.

| Route | Working context | Reason |
| --- | --- | --- |
| Finite same-sign endpoints | 75 | `a + p*(b-a)` can cancel during extrapolation |
| Finite opposite-sign endpoints | 75 | `(1-p)*a + p*b` can cancel two products containing up to 68 coefficient digits |
| Infinite endpoints | 75 for `1-p` | The exact sign is determined by the two finite weights; no magnitude arithmetic is attempted |
| Complex coefficients | 75 per component | The real and imaginary components use the same scalar kernel |
| Final decimal128 value | 34 | The selected calculator rounding mode is applied at conversion |

Differences confined to the accepted p39-to-p34 conversion boundary are outside this analysis.

## Finite arithmetic and the p51 rejection

For endpoints with different signs, the implementation uses two fused operations:

```text
x = fma(-p, a, a)
r = fma( p, b, x)
```

This is `(1-p)*a + p*b`. For decimal128 `a`, `b`, and `p` in the interpolation interval, each product has at most 68 coefficient digits. P75 can retain
each product and their cancellation before the final conversion. The same-sign path uses

```text
d = b - a
r = fma(d, p, a).
```

This form is monotone between finite same-sign endpoints and keeps the small endpoint difference before multiplication. Extrapolation can still be
ill-conditioned when the exact result is close to zero, which is why that path also uses p75.

The focused discriminator uses

```text
M = 10000000000000000000000000000000000
P = 3141592653589793238462643383279503
A = 1669324476710274429562172822101162
B = 3644300365144359323354466838840005

a = -A
b = B
p = P/M
```

These integers obey the exact identity

```text
P*(A+B) - A*M = 1.
```

Therefore the interpolation result is exactly `1/M = 1e-34`. The p75 kernel returns `1e-34`. A deliberate p51 substitution returns
`-1.0746206787082485e-18`, losing the residue and its sign. The p51 focused result is 24 successes from 25 checks. P39 and p34 provide still fewer
coefficient digits, and p34 also has insufficient exponent range for general finite products.

The condition number of the mathematical interpolation is unbounded when the result approaches zero. No fixed width can give a uniform relative
error bound for every extrapolation input. P75 is selected because it evaluates the complete 68-digit product cancellation for decimal128 operands,
not because a universal relative bound exists for arbitrary converted long integers.

## Infinite endpoints

For finite `p`, the defining weights are

```text
w[a] = 1-p
w[b] = p.
```

The former special-value path returned an infinite endpoint without considering its weight. It consequently returned the wrong endpoint for `p=0`
or `p=1`, and the wrong infinity sign when extrapolation made a weight negative.

The revised order is:

1. Propagate NaN and reject an infinite weight.
2. Return `a` exactly for `p=0` and `b` exactly for `p=1`.
3. Return identical endpoints exactly, including equal signed infinities.
4. For one infinite endpoint, multiply its sign by the sign of its weight.
5. For two opposite infinities, return their common signed infinity when the weighted contributions have the same sign, and NaN otherwise.

This gives, for example,

```text
LINPOL(+Infinity, 1, 2)       = -Infinity
LINPOL(1, +Infinity, -1)      = -Infinity
LINPOL(+Infinity, -Infinity, 2) = -Infinity.
```

Complex interpolation applies these rules independently to both components. The existing special-result flag controls whether the resulting
infinity can be placed in a calculator register.

## Verification

The final existing-file `LINPOL` set contains 25 checks and succeeds completely. With the final tests and former source, 20 checks succeed and five
infinity-weight checks fail. The p51 finite-kernel mutation succeeds in 24 checks and fails only the exact 67-place cancellation discriminator.

The tests cover exact endpoint selection, interpolation and extrapolation with one or two infinities, opposite infinities, NaN propagation, the exact
finite cancellation, real and complex coefficients, time/type dispatch already present in the file, and converted integer operands. No separate test
program is added.

The integrated repository run succeeds for all 16,228 checks with no GMP allocation left active. The changed source compiles without a diagnostic;
the existing macOS linker section-alignment message remains.
