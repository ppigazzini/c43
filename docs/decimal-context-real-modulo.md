# Decimal context analysis for real modulo and remainder

## Scope

This analysis covers `modReal` and `rmdReal` when both operands are decimal128 values. Mixed integer and real operations retain the generic wide-remainder route.
Integer-only operations are outside scope. `WP34S_Mod` and `mod2Pi` perform angle reduction with wider operands and remain separate tasks.

## Recommendation

Use exact modular exponentiation in a local 68-digit context for two finite decimal128 operands. This replaces the 12,321-digit direct-division context on that route.
The sign correction in `modReal` is then exact in `ctxtReal34`. The generic route keeps `ctxtReal39` for its result and a 12,321-digit quotient context.

The 68-digit context is copied from `ctxtReal75`, which supplies the wide exponent limits needed for scaled decimal128 coefficients. No fixed context is modified.

## Decimal representation

Write the magnitudes as

```text
x = A * 10^e_x
y = B * 10^e_y
```

where `A` and `B` are positive integers with at most 34 digits. When `e_x >= e_y`, the required coefficient is

```text
(A * 10^(e_x-e_y)) mod B.
```

Binary modular exponentiation evaluates the power without forming the integer quotient. When `e_x < e_y`, comparison has already established `x >= y`, so
`B * 10^(e_y-e_x)` has no more digits than `A`; one 68-digit remainder operation is exact.

Every reduced coefficient is less than the 34-digit divisor coefficient. A multiplication of two such values has at most 68 digits and is exact at precision 68.
The quotient of that product by the divisor is less than the divisor, so it has at most 34 digits and the following remainder operation is also exact. Induction over
the exponent bits proves that the returned coefficient equals the mathematical remainder. Scaling by the smaller decimal exponent and applying the dividend sign are
exact field operations.

The exact remainder has at most 34 coefficient digits. For modulo with differing operand signs, adding the divisor subtracts two magnitudes with a common decimal
quantum and returns a value whose magnitude is below the divisor. `ctxtReal34` therefore computes this correction exactly and applies no intermediate rounding.

## Why 68 digits are required

Precision 67 can round a product of two reduced 34-digit coefficients before the remainder operation. The file-driven adversary uses

```text
A = 6356230764183709140204657531161905
B = 8090145177164485152132432950591555
e_x - e_y = 8900.
```

Exact integer arithmetic gives

```text
(A * 10^8900) mod B = 5141104425213890844293115132346920.
```

The 68-digit implementation returns this value. A temporary 67-digit context returned `6891263743902806309722964691928220`; the focused suite then reported two
failures, one for modulo and one for remainder. A 39- or 51-digit context has the same unbounded loss when a rounded product is reduced modulo `B`.

An alternative can multiply a residue by `1000` and reduce after each three decimal places. That approach is exact at 39 digits but needs as many as 4,107 remainder
operations for one decimal128 exponent gap. The 68-digit binary method needs at most 14 squarings and 14 selected multiplications.

## Direct-division context

The largest finite decimal128 magnitude is

```text
(10^34 - 1) * 10^6111,
```

and the smallest positive decimal128 value is `10^-6176`. Their quotient is less than `10^12321` and can contain 12,321 integer digits. The decNumber remainder
operation requires that integer quotient to fit its context, even though the returned remainder is short. Therefore 12,321 is the minimum universal precision for the
generic direct-division method. A context copied from `ctxtReal39` is also required for its wide exponent limits; copying `ctxtReal34` and changing only its precision
would retain decimal128 exponent limits and lose the quotient.

Reducing the direct method to 12,320 digits made every new maximum-gap case return `NaN`: eight focused failures across the two functions. The real34 modular route
avoids that allocation and also removes the DM42 real34 limitation caused by its 2,139-digit generic buffer. Wider angle and mixed-type inputs still use the generic
implementation and its platform-specific storage choice.

## Special values

Zero divisors retain the existing domain error in each command. NaN and infinity inputs use `WP34S_BigMod`, preserving the existing decNumber classifications. The
finite modular method changes neither classification nor sign handling for these values.

## Tests

`modulo.txt` and `remainder.txt` cover the maximum finite dividend against `7E-6176` for every sign combination. Integer congruence gives a coefficient remainder of
one, so the expected remainder values are `+/-1E-6176`; modulo adjusts the opposite-sign cases to `+/-6E-6176`. The 68-versus-67 adversary above checks the minimum
working precision. The settled implementation succeeds in all 514 focused file-driven cases.
