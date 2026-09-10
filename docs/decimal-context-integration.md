# Decimal contexts for numerical integration

## Scope and result claim

This analysis covers the active `USE_NEW_DEI_INTEGRATION_CODE == 2` implementation in `src/c47/solver/integrate.c`. It includes the public formula and program entry,
the requested-accuracy adjustment, the tanh-sinh, exp-sinh and sinh-sinh formulae, the exp-sinh split-point search, nested evaluation, endpoint classes and final
Real34 conversion.

The selected contexts preserve the requested relative convergence tolerance and provide a five-digit arithmetic margin over Real34 samples at full accuracy. The
claim is faithful Real34 accuracy for suitably conditioned, convergent integrals, not universal correct rounding. A discontinuity inside the interval, a highly
oscillatory integrand or cancellation that makes the integral much smaller than its sampled terms can dominate the arithmetic error at every available context.
Differences caused only by the final p39-to-p34 conversion are outside this analysis.

## Context selection

| Route | Integrand context | Quadrature context | Reason |
|---|---:|---:|---|
| `ACC = 0` or more than ten requested digits | Real34 public arithmetic | p39 | Five guard digits beyond each stored sample; extended exponent range |
| One through ten requested digits | `N + 3` digits | `N + 5` digits in a p39 allocation | Three sample digits and five quadrature digits beyond the request |
| Accuracy extraction | p39 | p39 | The logarithmic classification must not consume the requested margin |
| Exp-sinh split-point search | Real34 samples | caller p39, at most 39 digits | Its values feed the same p39 quadrature and require no wider storage |
| Final value and error | n/a | Real34 | The selected calculator rounding mode applies during result conversion |

For a finite positive tolerance `e`, the entry calculation obtains

```text
N = clamp(floor(-log10(e)), 1, 31).
```

An `ACC` value of zero selects `1E-32`. The sign of `ACC` does not describe an accuracy property, so entry uses its magnitude. This also prevents a negative
tolerance from producing a NaN logarithm and a negative termination threshold. For `N <= 10`, formula evaluation uses `N + 3` significant digits and quadrature uses
`N + 5`. The global p4, p34, p39, p51 and p75 digit settings are saved together and restored after the integral, including nested integration.

The removed `N == 6` case used a seven-digit p4 quadrature context even though formula evaluation used nine digits. Its decimal32 exponent range also excluded valid
Real34 intervals. For the whole-line Gaussian with `ACC = 1E-6`, that route returned `1.772459`, whose relative error from `sqrt(pi)` is about `2.9E-6`. It also
returned zero for the integral of one over `[1E-1000, 2E-1000]`. The general low-accuracy route uses eleven quadrature digits for this request and has the extended
p39 exponent limits.

## Transformation arithmetic

For finite limits, the implementation forms `c = (a+b)/2` and `d = (b-a)/2`. Its tanh-sinh parameterisation uses

```text
u = exp(1/t - t)
r = 2u/(1+u)
w = (t + 1/t)r/(1+u)
x = a + dr, b - dr.
```

For one infinite limit, exp-sinh uses

```text
r = exp(t - 1/(4t))
x = c + d/r, c + dr
w = r.
```

For two infinite limits, sinh-sinh replaces `r` and `w` by `(r-1/r)/2` and `(r+1/r)/2`, then evaluates `c-dr` and `c+dr`. Every transformation operation, weight,
partial sum and level estimate now uses at most p39. The exp-sinh optimiser searches powers of two for a useful `d`; unsigned shifts make those powers defined C
arithmetic before conversion to a real.

Each abscissa is converted to Real34 before the formula or program executes, and each function value returns through a Real34 register. Wider quadrature arithmetic
cannot recover information removed by those conversions. At p39, the round-to-nearest unit roundoff is at most `5E-39`. For `m` accumulated rounded additions with
`m*5E-39 < 1`, the usual forward factor is

```text
gamma_m = m*5E-39 / (1 - m*5E-39).
```

The focused cases required fewer than 300 sampled terms at any displayed level. Even several thousand operations leave the p39 accumulation error several decimal
orders below one Real34 sample unit. P51 and p75 therefore add no useful sample information. They also use the same extended `emax = 999999` and `emin = -999999` as
p39, so they add no exponent range. The previous p75 selection for a small finite endpoint beside an infinite endpoint is removed.

P34 is too narrow for the full route. A deliberate p34 candidate returned `0.9999999999999999999999999999999960` for the integral of one over `[0,1]`; p39 returns
the exact Real34 value one. P39 is therefore the narrowest established full-accuracy context. Comparisons at p51 and p75 did not improve the checked Real34 results.

## Cancellation and convergence

Tanh-sinh adds the two function values before multiplying by the common weight. Sinh-sinh forms both weighted terms in the same partial sum. These pairings preserve
the exact zero of an odd function on a symmetric interval when the Real34 samples are opposites. The regression with `x` over `[-1,1]` checks that property; a second
whole-line case adds an odd term scaled by `1E4` to a Gaussian and checks the even result.

The tail repetition stops when `abs(q) <= e*abs(p)`. A level stops the refinement when `abs(s-p) <= 10e*abs(s+p)`, or after level seven, and the returned estimate is
`abs(s-p)/(abs(s+p)+abs(s-p))`. A nearly cancelled integral has a large relative condition number because its absolute sample errors are divided by a small result.
Extra quadrature digits do not repair the Real34 sample errors in that case. The reported error and the level limit remain the applicable diagnostics.

## Endpoints, types and nesting

Finite limits select tanh-sinh, one infinite limit selects exp-sinh, and two infinite limits select sinh-sinh. Reversed limits exchange the endpoints and negate the
result. Equal endpoints return zero before quadrature; NaN endpoints return NaN. Special abscissas contribute zero, and a special integrand value contributes zero as
specified by the existing SPCRES integration behaviour. Integrable singularities at zero are covered with `x^(-0.5)` and `ln(x)`.

`fnIntegrateYX` accepts real values and complex values with a zero imaginary component. It rejects nonreal complex values and matrices without modifying X. Formula
and program evaluation use the same quadrature entry. Each invocation increments both nesting counters, restores the solver flags on exit and has its own heap values.
The low-accuracy context snapshot makes an inner integral restore the outer integral's digit settings.

The main kernel has sixteen heap reals and the exp-sinh optimiser has ten. A p75 allocation occupies 60 bytes and a p39 allocation occupies 36 bytes, so matching the
storage to the maximum context reduces their combined peak by 624 bytes. Allocation failure, endpoint rejection, user interruption and normal completion all reach
`freeWork`; `REAL_T_FREE` releases every value on targets without automatic cleanup, while the cleanup attribute performs the equivalent action on supported hosts.

## Verification

The verified references are exact elementary integrals, `sqrt(pi)`, and direct relative-error checks against the requested tolerance. Deliberately restoring the
seven-digit `ACC = 1E-6` route made three of seventeen focused checks fail: the positive-accuracy Gaussian, the tiny constant interval and the corresponding
negative-accuracy Gaussian. A deliberate p34 full-accuracy candidate made the exact constant-integral discriminator fail. The selected implementation succeeds in
all 31 expanded file-driven checks for finite, semi-infinite and whole-line intervals, endpoint singularities, reversal, cancellation, directed modes, type
conversion and NaN propagation. The final clean repository suite succeeds in all 17,385 checks with zero failures and zero GMP allocation.
