# Time-value-of-money decimal contexts

## Scope and result

This audit covers the analytical PV, FV, PMT, N, and PPER/a calculations in
`src/c47/solver/tvm.c`, the effective-rate conversion, and the numerical
primitives shared with the iterative TVM and amortisation paths. The iterative
interest solver, iterative CPER/a calculation, and amortisation formulae retain
their established algorithms.

The revised analytical routines target faithful 34-digit results. They do not
claim universal correct rounding for transcendental approximations or for an
arbitrarily ill-conditioned cash-flow cancellation. Differences caused only by
conversion from p39 to Real34 are outside this audit.

| Calculation | Selected context | Reason |
| --- | ---: | --- |
| effective periodic rate | 51 | a large exponent can amplify p39 logarithm error beyond 34 digits |
| PV, FV, and PMT | 51 | stable `ln1p` and `expm1` formulae retain about nine decimal guard digits before cancellation |
| PV, FV, or PMT after more than seven lost places | 75 | the wider retry protects cancellation in the closing cash-flow sum |
| N | 51, then 75 after more than seven lost places | algebraic near-unity logarithms remove avoidable quotient error |
| PPER/a without payments | 39 | the stable ratio formula and audited logarithms retain over two guard digits |
| EFF%/a commands and automatic I%/a conversion | 51 | the same effective-rate exponent bound applies |
| iterative interest solver and amortisation | established p39, p42, and p51 choices | only the exponential wrapper call changes |
| final calculator value | Real34 | conversion applies the selected result mode |

The p39, p51, and p75 work contexts retain round-to-nearest, ties-to-even. The
selected one of seven result modes is applied at the final Real34 conversion.
The directed-mode cases in `tvm.txt` confirm both endpoints around an inexact
negative result.

## Effective periodic rate

For nominal annual percentage `I`, compound frequency `C`, and payment
frequency `P`, write

```text
ic = I/(100*C),
r  = C/P,
x  = r*ln1p(ic),
ip = expm1(x).
```

This arrangement avoids subtracting one from a rounded power. It also preserves
a tiny rate: both `ln1p` and `expm1` have relative condition close to one at
zero. The equality `C=P` returns `ic` directly.

For a finite nonzero Real34 effective result, positive `x` can approach the
upper range transition near `6145*ln(10)`, about 14149. The audited logarithm
bound scales conservatively to about `9.1e-37` relative at p39. Its contribution
to the absolute error in `x` can therefore approach `1.3e-32`, which becomes a
similar relative error in `exp(x)`. P39 cannot establish 34 correct digits over
the complete range.

At p51 the corresponding contribution is below `1.3e-44`. The divisions,
multiplication, and p51 exponential add less than the same decimal order. Thus
the effective factor has about nine decimal guard digits even near the Real34
range edge. P34 has no work-digit margin, and p39 is insufficient at that edge,
so p51 is the narrowest established fixed context for this route.

The annual rate must make `1+ic` positive. Compound and payment frequencies
must be finite and positive. The analytical TVM route rejects a NaN or infinite
annual rate. The public effective-rate commands accept positive infinity as the
corresponding positive-infinite rate, reject NaN, and reject the lower endpoint.
In particular, `EFF%/a=-100` has no finite nominal rate. Both conversions now
accept valid negative rates above that endpoint.

## Why a nonzero rate cannot use the zero-rate formula

The former analytical code treated `abs(ip)<1e-37` as zero. The approximation
error is controlled by `N*ip`, not by `ip` alone. Real34 inputs can make the
first quantity order one while the second is tiny. With

```text
N = 1e40, I = 1e-38, C = P = 1,
```

the periodic rate is `1e-40` and the growth factor tends to `exp(1)`. The old
zero-rate branch returned `-1` for both the PV and FV examples. The revised
code selects the limiting formula only for exact zero. It returns

```text
PV  = -0.3678794411714423215955237701614609,
FV  = -2.718281828459045235360287471352662,
PMT = -1.581976706869326424385002005109012e-40.
```

The corresponding N calculation now returns
`6.931471805599453094172321214581766e39`; the former branch divided by zero.

## Stable analytical formulae

Let

```text
L = ln1p(ip),
k = 1+p*ip,
d = exp(-N*L),
g = exp( N*L),
A = k*PMT/ip.
```

The ordinary regions use `expm1` for `1-d` or `g-1`:

```text
PV  = -(k*PMT*(1-d)/ip + FV*d),
FV  = -(PV*g + k*PMT*(g-1)/ip),
PMT = -(PV+FV*d)*ip/(k*(1-d)).
```

These forms have finite annuity ratios as `ip` tends to zero and avoid the
subtraction of two rounded exponentials.

When a negative rate makes `d` very large, the PV calculation uses

```text
PV = -(A + d*(FV-A)).
```

When a positive rate makes `g` very large, FV uses

```text
FV = A - g*(PV+A).
```

An exact zero coefficient is resolved before multiplication by an infinite
growth factor. Thus `N=1e10`, `ip=1`, `PV=-1`, and `PMT=1` returns the exact FV
of one instead of an infinity-minus-infinity NaN. The analogous negative-rate
PV case returns two.

For a very large discount factor, PMT divides numerator and denominator by
`d` before evaluation:

```text
PMT = ip*(FV+PV/d)/(k*(1-1/d)).
```

This returns negative one in the regression where the former expression
formed two infinities.

## Closing cancellation and the p75 retry

Each closing addition records the difference between the larger input adjusted
exponent and the result adjusted exponent. P51 is retained while that loss is
at most seven decimal places. Combining the effective-factor bound above with
seven lost places gives a conservative relative work error of a few times
`1e-37`, leaving more than two decimal digits before Real34 conversion.

Larger cancellation repeats the complete calculation at p75, including the
effective rate and exponential. The corresponding full-range factor error is
of order `1e-68` before cancellation. This gives a wide margin for ordinary
cash flows and materially improves results whose order-one terms cancel through
most Real34 input digits. The regression

```text
N=2, I=1, C=P=1, PMT=1,
FV=-2.010000000000000000000000000000001
```

now gives

```text
PV=9.802960494069208901088128614841682e-34.
```

A p51-only mutation retains 18 significant digits. Cancellation can be
arbitrarily ill-conditioned on a mathematical zero, so no fixed p75 method can
prove 34 relative digits for every nonzero result. The selected method supplies
an absolute p75 error bound in that region and improves the former p39 or p51
evaluation without imposing p75 on ordinary calls.

## N and PPER/a logarithms

For a zero payment, N formerly evaluated `ln(-FV/PV)`. If the magnitude ratio
is close to one, the p51 quotient discards the small difference before the
logarithm. The revised identity is

```text
delta = (abs(FV)-abs(PV))/abs(PV),
N     = ln1p(delta)/ln1p(ip).
```

The subtraction of two Real34 magnitudes is exact at p51. The two adjacent
input magnitudes in the file-driven case now give

```text
N=8.140432908641469017985986641907630e-32.
```

For a nonzero payment, define

```text
A = -FV*ip + PMT*k,
B =  PV*ip + PMT*k.
```

Rather than form `A/B`, the code uses the exact algebraic difference

```text
A-B = -(PV+FV)*ip
```

and evaluates `ln1p((A-B)/B)`. Cancellation in `A` or `B` participates in the
p75 retry decision. This changes the near-unity payment case from about 18
correct digits to the 34-digit reference.

The payment-free PPER/a route derives its effective rate from the same stable
cash-flow ratio. P39 is sufficient here: the logarithm and `expm1` bounds are
below a few times `1e-36` relative, and no large exponential is formed. The
adjacent-magnitude regression returns
`12284358967426055754009029804414.47`.

## Shared paths and dispatch

The direct `decNumberExp` call now uses the project `realExp` wrapper, and all
zero predicates use the `realIsZero` wrapper. CPER/a uses the shared constant
`1e-37` for its p39 convergence test instead of parsing a decimal literal at
runtime. Its iterative update is otherwise unchanged. The interest solver and
amortisation code retain their established p39, p42, and p51 choices; an audit
of those algorithms remains separate from this analytical work.

TVM reserved variables are permanent Real34 scalar registers. There is no
elementwise matrix route. `fnEffToI` uses the scalar register conversion and
rejects a matrix input through the established type error.

## Regression evidence

On the unchanged base, the four tiny-rate cases returned `-1`, `-1`, `-1e-40`,
and a division-by-zero error. Three overflowing-factor cases returned NaN. The
near-unity N examples retained about 18 correct digits, and the closing PV
cancellation retained 18 digits. `fnEffToI(-50)` rejected a valid input.

A deliberate mutation that restored the fixed zero threshold and disabled the
p75 retry succeeded in 159 of 166 focused checks. The seven failures comprise
the four tiny-rate and directed-mode cases plus the closing cancellation. The
direct-quotient PPER/a mutation succeeded in 166 of 167 checks and retained
eight significant digits in its adjacent-magnitude case. The selected code
succeeds in all 168 focused checks in `tvm.txt` and `tvm_cov.txt`. No
additional executable test is required.
