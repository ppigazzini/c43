# Decimal context for real `sqrt(1+x^2)`

## Scope and result

This analysis covers the real34 input route in `sqrt1Px2Real`. The complex route is unchanged. A 39-digit fused multiply-add computes `1+x^2`, and a 39-digit square root produces the working result before conversion to real34.

The 39-digit working result has relative error below `7.51e-39` for every finite real34 input. This is more than the required 34-digit accuracy margin. The analysis does not claim universal correctly rounded real34 output after the final 39-to-34-digit conversion.

## Conditioning and range

For

\[
f(x)=\sqrt{1+x^2},
\]

the relative condition number is

\[
\kappa(x)=\left|\frac{x f'(x)}{f(x)}\right|=\frac{x^2}{1+x^2}\leq 1.
\]

The function is well-conditioned over the complete finite input range. A finite real34 input has adjusted exponent between `-6176` and `6144`. Its square therefore remains well inside the `-999999` to `999999` exponent range configured for `ctxtReal39`. Since `1+x^2 >= 1`, neither operation needs scaling to prevent intermediate overflow or underflow.

## Forward error at 39 digits

Let `p=39`, `u=0.5*10^(1-p)=5e-39`, and `s=1+x^2`. The working context uses round-to-nearest-even. A correctly rounded fused multiply-add gives

\[
\widehat{s}=s(1+\delta_1),\qquad |\delta_1|\leq u.
\]

The exact square root of `widehat(s)` differs from `sqrt(s)` by at most

\[
\left|\sqrt{1+\delta_1}-1\right|\leq\frac{u}{1+\sqrt{1-u}}.
\]

The correctly rounded square root contributes one further relative error of at most `u`. Including the product of these two errors gives

\[
\frac{|\widehat{f}-f|}{|f|}<7.51\mathbin{\cdot}10^{-39}.
\]

The bound is uniform because the conditioning never exceeds one and the exponent range prevents exceptional intermediate rounding.

## Context selection

Repeating the bound at 34 digits gives approximately `7.5e-34` relative error. That does not leave a complete 34-digit accuracy margin across two rounded operations. The 39-digit context reduces the bound by five decimal orders and is the narrowest established working context above 34 digits. The 51-digit context therefore uses twelve unnecessary working digits for this real route.

## Verification

The ordinary `sqrt1Px2.txt` cases include the smallest real34 subnormal, `x=1`, and the largest finite real34 value. These cover the lower input exponent, a representative conditioned value, and the upper input exponent without relying on final-digit equality.

The complex function has separate cancellation and branch behaviour and remains dependent on the complex square-root analysis.
