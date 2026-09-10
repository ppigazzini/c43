# Decimal context analysis for scalar cross product

## Scope

This analysis covers `crossCplx`, which evaluates the two-dimensional determinant of two `real34_t` complex inputs and returns one `real34_t` value. The real route
returns zero without arithmetic. Matrix cross products use separate kernels and remain a lower-priority task.

## Recommendation

Use a compensated sum of two products entirely in `ctxtReal39`. This removes the 75-digit product from the finite scalar route while retaining five guard digits
before conversion to `real34_t`. The 34-digit context is too narrow for the compensated kernel's error bound and has inadequate exponent range for intermediate
products. Contexts of 51 and 75 digits reduce an already sufficient bound without improving the output format.

Inputs containing NaN or infinity use the same two-operation expression as the earlier code, now at 39 digits. The residual correction is finite-only because it
would otherwise form expressions such as `infinity - infinity`.

## Finite compensated calculation

For

```text
g = y_real * x_imag - x_real * y_imag,
```

the revised kernel evaluates

```text
q = RN_p(x_real * y_imag)
t = RN_p(y_real * x_imag - q)
e = RN_p(x_real * y_imag - q) = x_real * y_imag - q
r = RN_p(t - e).
```

The two expressions containing both multiplication and addition use fused multiply-add. Each product of two 34-digit inputs has at most 68 significant digits.
After rounding the first product to 39 digits, its residual has at most 29 significant digits, so `e` is exact in the 39-digit context.

This is Kahan's compensated sum-of-two-products calculation. For an even radix, half-even work rounding and no work-context range loss, its component bound is

```text
|r - g| <= 2 u_p |g|,       u_p = 0.5 * 10^(1-p).
```

The bound is given for this calculation in Jeannerod, Kornerup, Louvet and Muller's
[Error bounds on complex floating-point multiplication with an FMA](https://doi.org/10.1090/mcom/3123). Decimal radix 10 meets the even-radix condition.

At `p = 39`, `u_39 = 5E-39`, hence

```text
|r - g| <= 1E-38 |g|.
```

Cancellation between the two products does not introduce their magnitudes into this result. If the exact determinant is zero, the absolute bound forces the
computed result to be exactly zero.

The 39-digit context has exponent limits of `+/-999999`. Products of decimal128 inputs have adjusted exponents between roughly `-12352` and `+12289`, so neither
the first product nor the fused operations lose range before the final decimal128 conversion.

## Final conversion

The 39-digit work context uses half-even rounding. Conversion to `real34_t` then applies the selected user mode. The work error is at most `2E-5` of the normal
34-digit unit roundoff. The accepted 39-to-34 boundary differences are outside this analysis, as requested.

Near the decimal128 zero boundary, the conversion has an absolute rather than relative guarantee: at most `0.5E-6176` for nearest modes and less than `1E-6176`
for directed modes. At the upper boundary, the final context selects infinity or the maximum finite number according to the user mode.

## Why narrower alternatives fail

At 34 digits the compensated result can have relative error up to `2u_34 = 1E-33`, which is larger than one half ulp at the output precision. Its decimal128
exponent range can also underflow or overflow a product before cancellation or final conversion.

Changing only the original 75-digit product to 39 digits is not sufficient because that product's rounding error survives cancellation. For example, with

```text
y_real = 9999999999999999999999999999999998
y_imag = 9999999999999999999999999999999997
x_real = 9999999999999999999999999999999999
x_imag = 9999999999999999999999999999999998
```

integer arithmetic gives `g = 1`. The uncompensated 39-digit variant returns `4`; the compensated calculation returns the exact result.

The former 75-digit product was exact and its following fused multiply-add rounded the exact determinant to 39 digits, so it was accurate but unnecessarily wide.
The compensated route obtains the established five-guard-digit bound using only the 39-digit context.

## Tests

`cross.txt` checks a separately calculated 68-digit determinant under all seven user modes, exact cancellation to one, final underflow and overflow, and NaN and
infinity behavior. The expected value is subtracted and scaled where a last-digit error would otherwise evade the test program's usual comparison threshold.
With the new cases, the original 75/39 calculation and the revised compensated calculation both succeed. A temporary uncompensated 39-digit product fails the
exact-cancellation case, returning four instead of one.
