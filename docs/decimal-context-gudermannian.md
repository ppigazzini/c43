# Decimal context analysis for the Gudermannian functions

## Scope and result

This analysis covers the public scalar and complex `gd` and `invGd` routes, their reusable real and complex helpers, and elementwise matrix evaluation. Long-integer and short-integer conversion is outside the scope.

| Calculation | Former context | Selected context | Result |
| --- | ---: | ---: | --- |
| finite scalar `gd` | 39 | 39 | a tanh/atan identity removes subtraction at zero |
| finite scalar `invGd` | 39 | 39 | an asinh/tan identity removes addition to `pi/4` at zero |
| finite complex `gd` | 39 | 39 | local identities protect zero neighbourhoods; the established branch formula remains elsewhere |
| finite complex `invGd` | 39 | 39 | local identities protect even- and odd-pi neighbourhoods; the established branch formula remains elsewhere |
| real and complex matrices | 39 | 39 | every element uses the corresponding scalar calculation |

P39 is the narrowest established context for all four public routes. P34 has neither the arithmetic margin nor the wide exponent range used by the audited tangent, hyperbolic tangent, arctangent, and inverse-hyperbolic-sine dependencies. P51 and p75 add no needed digit after the stable local rewrites.

The working context uses round-to-nearest, ties-to-even. Decimal128 conversion applies the selected calculator mode. Differences caused only by the accepted p39-to-p34 boundary effect are outside this analysis.

## Scalar Gudermannian

The former formula was

```text
gd(x) = 2*atan(exp(x)) - pi/2.
```

For a tiny `x`, the p39 exponential rounds to one and the subtraction returns zero. The revised formula is

```text
t = tanh(x/2)
gd(x) = 2*atan(t).
```

The division by two is exact in the p39 exponent range. The completed hyperbolic-tangent analysis bounds its stable p39 arithmetic by twice the `expm1` relative bound plus less than `3.01e-38`. The completed `expm1` analysis has a conservative p39 bound below `9.1e-37` in its small-argument region. Thus the relative perturbation in nonzero `t` is below `1.86e-36`, apart from second-order terms.

For real `|t| <= 1`,

```text
|t / ((1+t^2)*atan(t))| <= 1.
```

The input perturbation is therefore not amplified. Adding the completed p39 arctangent bound below `7e-36` and the closing multiplication gives a conservative relative bound below `9e-36` for every finite nonzero scalar result. This is less than one tenth of the smallest relative decimal128 spacing.

Both signs of zero use an explicit exact branch. Infinite inputs return signed `pi/2`, and NaN propagates.

## Scalar inverse Gudermannian

The former formula was

```text
invGd(x) = ln(tan(x/2 + pi/4)).
```

The addition rounds to `pi/4` when `x` is tiny. The revised real-domain formula is

```text
invGd(x) = asinh(tan(x)),  |x| < pi/2.
```

The trigonometric audit uses a 12,321-digit radian reduction where memory permits, a p75 reduced angle, a p51 series, and the requested p39 tangent. Its p51 series error is below `1.6e-46`; the p39 division supplies the first relevant working-width rounding. The relative condition of the following transformation is

```text
|t / (sqrt(1+t^2)*asinh(t))| <= 1.
```

The completed scalar asinh bound is below `1.2e-36`. Including the tangent rounding gives a conservative relative bound below `1.3e-36`. Near either domain endpoint, the wide angle reduction retains the distance from `pi/2`, while the asinh transformation damps relative perturbation in the large tangent.

Both zero signs receive explicit treatment. A NaN now propagates instead of reporting a domain error. Inputs with `|x| >= pi/2` retain the domain error.

## Complex Gudermannian near a zero

The complex definition keeps the established branch selection

```text
gd(z) = 2*atan(exp(z)) - pi/2
```

away from a zero. Near zero this expression subtracts nearby order-one values and can erase either small component. The same defect recurs at the repeated zeros `z=2*pi*i*k`.

Set

```text
w = tanh(z/2).
```

The tangent addition identity gives

```text
atan(exp(z)) - pi/4 = atan(w)
```

on the local branch connected to each zero. The implementation first limits the search to `|Re(z)| < 0.1`, computes `w`, and selects

```text
gd(z) = 2*atan(w)
```

when `|w| < 0.1`. The transformed test finds the repeated zeros even when the raw imaginary component is large. Both formulas represent the same branch throughout this local region, so a rounded selector value near the boundary does not create a branch discontinuity.

For `|w| < 0.1`, the atan power series gives

```text
|atan(w)/w - 1| < |w|^2 / (3*(1-|w|^2)) < 0.00337,
|1/(1+w^2)| <= 1/(1-|w|^2) < 1.011.
```

The local map therefore has a normwise condition factor below `1.015`. The p39 complex tanh and arctangent analyses then retain the required decimal128 margin. An exact component zero uses an absolute error statement; no uniform componentwise-relative claim is possible there.

The nonlocal route remains at p39. Outside the selected neighbourhood its final subtraction is not responsible for a tiny norm. The completed p39 exponential and complex-arctangent bounds apply. The complex helper continues to honour a wider caller context.

## Complex inverse Gudermannian near periodic points

The established nonlocal form remains

```text
invGd(z) = ln(tan(z/2 + pi/4)).
```

The source/result aliasing is now explicit: `pi/4` is added to the computed half-input rather than to the source pointer.

Near `z=2*pi*k`,

```text
invGd(z) = asinh(tan(z))
```

on the local branch. Near `z=(2*k+1)*pi`, the corresponding branch is the reflection of this local value plus the established signed `i*pi` cut value. The implementation computes `t=tan(z)` when `|Im(z)| < 0.1` and uses the local route when `|t| < 0.1`. The sign of `cos(Re(z))`, obtained through the audited wide reducer, distinguishes the even and odd neighbourhoods. At a selected point, the cosine is close to positive or negative one, far from its sign boundary.

The completed p39 complex tangent and asinh analyses apply directly in the even neighbourhood. Reflection is exact in the odd neighbourhood, and addition of p39 `pi` affects an order-one imaginary component without erasing the small real component. The regression values preserve the project's existing signed-zero cut sides.

The local asinh map has derivative `1/sqrt(1+t^2)` and a normwise condition close to one for `|t| < 0.1`. The complex asinh analysis gives less than `1.3e-36` relative error for a nonzero real component and less than `3.7e-37` radians absolute error for its ordinary imaginary component. P39 therefore retains a decimal128 margin. Away from a selected neighbourhood, the established logarithmic branch result is bounded away from zero in norm.

## Context discriminators and periodic regressions

An independent decimal power-series computation gives

```text
gd(0.3) = 0.295598675984604137678966703688534014290530137...
invGd(0.3) = 0.304603974401704103793067467766915779175631951...

gd(0.3+0.4i)
  = 0.319305696454250568242587122091079383593921527...
  + i*0.391355791786976172468507477138065745635418187...

invGd(0.3+0.4i)
  = 0.280489856561165048611578136788980513007012353...
  + i*0.406060632506121673029721386227258148394528602...
```

The final file-driven cases assert all seven scalar output modes through digit 34. With only the scalar public work context changed to p34, 103 of 114 checks succeed and 11 fail. With only the complex public work context changed to p34, 112 of 114 checks succeed; both ordinary complex digit-34 assertions fail.

For the nearest decimal128 value above `2*pi`,

```text
6.283185307179586476925286766559006 - 2*pi
  = 2.3160566120124978835805011081538436718...e-34.
```

At `z=1e-100+i*6.283185307179586476925286766559006`, a selector restricted to the raw origin loses the `1e-100` real result. At the corresponding real input for `invGd`, it loses the displayed residual. Together with the odd-pi cases below, that restricted selector succeeds in 110 of 114 checks. The transformed selectors succeed in all 114.

The nearest decimal128 value above `pi` differs from `pi` by

```text
1.1580283060062489417902505540769218359...e-34.
```

The former inverse-complex expression loses this real displacement beside its signed `i*pi` component. The reflected local formula retains it on both signed-zero sides.

The final cases are in the existing `gd.txt` and `invGd.txt` file-driven suites. They include all scalar output modes, tiny scalar and complex inputs, ordinary complex digit-34 values, repeated even- and odd-pi points, signed zero, NaN, and real and complex matrices. No auxiliary test script is required.
