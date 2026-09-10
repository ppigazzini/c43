# Decimal context analysis for sinc and sincpi

## Scope

This analysis covers the scalar and complex entry points for `sinc(z) = sin(z)/z` and `sincpi(z) = sin(pi*z)/(pi*z)`. The zero and infinity branches are included.
The accuracy claims for sine, hyperbolic sine and hyperbolic cosine remain conditional on separate audits of their shared kernels.

## Recommendations

For scalar `sinc`, request the sine at 39 digits and divide at 39 digits. The shared trigonometric helper evaluates a 39-digit request with a 51-digit internal
series before shortening its result to 39 digits. A 75-digit division cannot recover digits beyond its two 39-digit operands. Tagged angles must enter the
trigonometric helper before conversion to radians so that quadrant reduction occurs in the exact source unit.

Keep complex `sinc` at 75 digits because its complex numerator and division can contain severe component cancellation. This route is unchanged.

Keep scalar and complex `sincpi` at 75 digits and use the 75-digit pi constant. Precision 51 cannot preserve a decimal128 input's small distance from an integer.
Detect exact integers without a remainder quotient, returning the exact zero before multiplication by pi.

## Scalar sinc

After the sine and radian denominator have been calculated, write their relative errors as `delta_s` and `delta_x`. A correctly rounded 39-digit division gives

```text
computed/sinc(x) = (1+delta_s)(1+delta_d)/(1+delta_x),
|delta_d| <= u_39 = 5E-39.
```

Thus the division adds less than `5E-39` relative error to the two existing operand errors. Evaluating that division at 75 digits only returns more digits of the
quotient of two already rounded 39-digit values. It does not reduce either operand error. Precision 39 is the narrowest established final division context with a
five-digit margin before decimal128 conversion.

A temporary 34-digit request and division failed the exact half-even case `x=0.3`. The correct decimal128 result is
`0.9850673555377985836844024856167579`; the 34-digit route differed by one output ulp. The file-driven subtraction scales any last-digit residue by `1E40`, so the
normal comparison tolerance cannot hide it.

### Tagged angle order

The former route first converted a tagged angle to radians at 39 digits and then reduced the rounded radian value. Near a sine zero, subtraction of a multiple of pi
amplified that conversion error without bound. For `179.9999999999999999999999999999999` degrees, the distance from 180 degrees is `1E-31` degrees. Converting the
full angle first left only five correct digits in `sinc`.

The revised route gives the original degree value to the trigonometric helper. Its quadrant steps reduce the angle to `1E-31` degrees before conversion to radians,
so the conversion has relative rather than cancellation-amplified error. The denominator is converted separately; near 180 degrees it is near pi and is
well-conditioned. The resulting value is

```text
5.555555555555555555555555555555559E-34.
```

Untagged real values retain the existing radian interpretation, independent of the current angular mode. Degree, gradian, DMS and multiple-of-pi tags retain their
existing meanings.

## Scalar sincpi

Let a non-integer decimal128 input be `x=n+d`, where `n` is an integer and `d` is the represented fractional part. The smallest possible relative separation from an
integer is of order `1E-33`. Multiplication by pi followed by quadrant reduction subtracts `n*pi`; a p-digit multiplication error can therefore be amplified by about
`1E33` in the reduced phase. Precision 39 or 51 cannot support a 34-digit result for every decimal128 value near an integer.

At 75 digits, the multiplication and the pi constant provide about 42 significant digits after the worst decimal128 phase cancellation. This leaves eight decimal
guard digits before conversion. The 75-digit trigonometric work and division preserve that margin subject to the shared-kernel audits. Among the established 39-,
51- and 75-digit contexts, 75 is the narrowest suitable choice.

The adversarial input

```text
x = 1.000000000000000000000000123456789
```

has

```text
sincpi(x) = -1.234567889999999999999999847584212...E-25.
```

The former 39-digit pi constant produced only 14 correct digits on the scalar route and 13 on the complex route with zero imaginary part. With the 75-digit pi
constant but a temporary 51-digit calculation, both routes retained only 25 correct digits. The settled 75-digit routes return the expected decimal128 value.

Exact integer inputs have zero numerator. `realIsAnInteger` determines this from the decimal value at bounded precision, while the former complex test formed a
remainder quotient. Returning zero before multiplication also avoids unnecessary 12,321-digit reduction for exponent-limit integers.

## Complex routes

For `z=a+ib`, the shared complex sine gives

```text
sin(z) = sin(a) cosh(b) + i cos(a) sinh(b),
```

followed by complex division by `z`. Either output component can be arbitrarily small through cancellation between two products in that division. A 39- or 51-digit
componentwise relative bound is therefore unavailable. Both `sinc` and `sincpi` use 75 digits for the trigonometric, hyperbolic, multiplication and complex-division
steps. The recent compensated complex-division analysis applies to direct decimal128 operands; here its numerator is a correlated transcendental intermediate, so no
narrower claim is inferred from that result.

For `sincpi`, multiplying both components by the 75-digit pi constant precedes the same calculation. The zero-imaginary adversary above proves the need for more than
51 digits on this route. General complex accuracy remains conditional on the sine and hyperbolic audits.

## Special values

Both functions return one at exact scalar or complex zero. Scalar infinity returns zero when special results are enabled and retains the existing domain error
otherwise. NaNs retain their existing classifications. Complex special values follow the existing sine, hyperbolic and division semantics.

## Tests

`sinc.txt` adds the tagged 180-degree cancellation case and an exact digit-34 scalar check. `sincpi.txt` adds scalar and complex near-integer cases plus maximum-exponent
integers. The former implementation succeeded in 65 of 68 focused cases after the three accuracy cases were added. The revised implementation succeeds in all 71
focused cases. A temporary 34-digit `sinc` route failed one case, and a temporary 51-digit `sincpi` route failed two cases.
