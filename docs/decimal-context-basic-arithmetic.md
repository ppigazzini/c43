# Decimal context analysis for basic arithmetic

## Scope

This analysis covers the user-visible real34 routes for addition, subtraction,
multiplication and division, plus the component-wise complex routes which need
only one real operation per component.  It excludes angle conversion, complex
multiplication, complex division, integers and matrices.

The accepted result model permits a 39-digit intermediate followed by a
34-digit conversion even when that sequence differs at the final digit from a
single 34-digit operation.  None of the routes below needs that allowance.

## Error model

Let `RN34` denote one correctly rounded operation in `ctxtReal34`, using the
selected rounding mode.  Each finite real34 operand is represented exactly
when supplied to that operation.  The requested assumptions therefore give

```
fl34(x + y) = RN34(x + y)
fl34(x - y) = RN34(x - y)
fl34(x * y) = RN34(x * y)
fl34(x / y) = RN34(x / y)
```

for division by a non-zero value.  The error is at most one half ulp for the
nearest modes and less than one ulp for directed modes.  The result is already
the required 34-digit value, so a wider intermediate cannot improve it.

A context narrower than 34 digits cannot return every real34 result.  For
example, an exact 34-digit input plus zero requires all 34 digits, as do an
exact product by one and an exact quotient by one.  `ctxtReal34` is therefore
both sufficient and minimal.

## Public routes

The following routes already use the 34-digit wrappers and need no source
change:

- `addRealReal` and `subRealReal` when neither operand has an angle tag;
- `mulRealReal` when both operands have no angle tag, or both have angle tags;
- `divRealReal` for an untagged numerator;
- `addRealCplx`, `addCplxReal` and `addCplxCplx`;
- `subRealCplx`, `subCplxReal` and `subCplxCplx`;
- `mulRealCplx` and `mulCplxReal`;
- `divCplxReal`.

Complex addition and subtraction apply one correctly rounded real operation to
each component.  Multiplication or division by a real scalar does the same.
The component bounds are therefore identical to the scalar bounds.  A tiny or
zero component does not depend on the size of the other component.

NaNs, infinities, signed zero, overflow and underflow use the existing wrapper
semantics and the global 34-digit context.  These cases require no wider
coefficient precision.

## Angle-tagged routes

The remaining branches in the four files combine arithmetic with
`convertAngleFromTo` and use `ctxtReal39`.  Their error includes the conversion
factor and any range reduction, so the single-operation argument above does
not establish a narrower context for those branches.  Their width will be
decided with the angle-conversion functions.

## Verification

The existing file-driven suites exercise the covered routes:

- `addition_real.txt` and `addition_complex.txt`;
- `subtraction_real.txt` and `subtraction_complex.txt`;
- `multiplication_real.txt` and the real-scalar cases in
  `multiplication_complex.txt`;
- `division_real.txt` and the real-scalar cases in `division_complex.txt`.

No new numerical corner case results from retaining the direct 34-digit
operations, so this analysis adds no duplicate fixture.
