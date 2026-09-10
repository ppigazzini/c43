# Decimal context analysis for Euler's formula

## Scope and recommendation

This analysis covers the public real, complex, and matrix entry points for

```text
E(z) = exp(i z).
```

Retain p39 for direct Real34 inputs. This is the narrowest established context among 34, 39, 51, and 75 digits. The implementation delegates its nontrivial work to the audited complex exponential and sine/cosine kernels. The accepted p39-to-p34 boundary effect is outside this analysis.

## Finite complex inputs

For `z=a+ib`, multiplication by `i` is an exact copy-and-sign operation:

```text
i z = -b + i a,
E(z) = exp(-b) cos(a) + i exp(-b) sin(a).
```

The scalar exponential has relative error at most one p39 ulp, or `1E-38`, before final conversion. The trigonometric helper reduces the phase at p12321 on builds with sufficient memory, retains the reduced angle at p75, evaluates its series at p51, and shortens each component to p39. Its series bound is below `1.6E-46` relative for a nonzero first-octant component. The p39 component conversion and closing product each contribute at most `u39=5E-39`.

Combining the exponential error, trigonometric conversion, and closing multiplication gives less than `2.01E-38` relative component error before second-order terms when the mathematical component is nonzero. Near a trigonometric zero, the sine/cosine analysis supplies the corresponding absolute phase bound. There is no addition or subtraction in either output component.

The p39 exponent range prevents premature work overflow. A deliberate p34 public mutation fails at

```text
z = -14149.38539644841072829055748903542 i
```

under rounding mode 4. The exact magnitude lies above the decimal128 finite range, but directed conversion requires the largest finite value. P34 overflows inside the exponential and returns infinity; p39 keeps the intermediate until the final conversion and returns `9.999999999999999999999999999999999E6144`.

P51 and p75 add no required margin because the audited exponential and trigonometric results already meet the Real34 target at p39.

## Tagged real angles

A real input with an angular tag represents the phase in degrees, gradians, DMS, or multiples of pi. The former route converted the complete value to radians at p39 before trigonometric reduction. Near a source-unit quadrant, subtraction of a multiple of pi then amplified the conversion error.

The revised route gives the original tagged value directly to `C47_WP34S_Cvt2RadSinCosTan`. That helper removes the quadrant in the exact source unit and converts only the small residual to radians. For

```text
179.9999999999999999999999999999999 degrees,
```

the mathematical imaginary component is

```text
1.7453292519943295769236907684886127...E-33.
```

The former conversion order differs by about `2.08E-39`, leaving only about six correct significant digits in this small component. Source-unit reduction produces the expected 34-digit value. Untagged reals and integer inputs retain their radian interpretation.

## Infinite components

With special results enabled, an infinite phase `a` remains undefined and returns two NaNs. An infinite imaginary component controls only the magnitude when the phase is finite:

```text
b = +Infinity  => exp(-b) = 0,
b = -Infinity  => exp(-b) = +Infinity.
```

These values now enter `expComplex`, which preserves the signs of zero or infinity selected by `cos(a)` and `sin(a)`. The former pre-check returned two NaNs for every infinite complex component. When special results are disabled, either infinite component continues to report the existing domain error.

NaNs retain the complex exponential behavior. Matrices use the same real or complex callback for each element.

## Tests

The new cases are in the existing `eulersFormula.txt` file-driven suite. They check both components through digit 34 in all seven output modes, source-unit cancellation near 180 degrees, finite phases beside both signs of infinite imaginary part, zero signs through reciprocals, and the directed upper-range result.

With the final fixture, the former implementation succeeds in 46 of 55 focused checks. The revised p39 implementation succeeds in all 55. A deliberate p34 mutation succeeds in 54 of 55 and fails the directed range case described above.
