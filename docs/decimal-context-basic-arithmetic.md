# Decimal context analysis for basic arithmetic

## Scope

This analysis covers the user-visible Real34 routes for addition, subtraction,
multiplication and division, plus the component-wise complex routes which need
only one real operation per component.  The addition and subtraction audit also
covers real and complex matrices, mixed scalar/matrix dispatch, and the wide
`addComplex` and `subComplex` helpers.  It excludes angle conversion, complex
multiplication, complex division, integers, time, date and strings.

The accepted result model permits a 39-digit intermediate followed by a
34-digit conversion even when that sequence differs at the final digit from a
single 34-digit operation.  None of the routes below needs that allowance.

A single p34 operation has no conversion-cost penalty and is the appropriate
implementation when it directly selects a Real34 result.  Repeated p34 work in
one dependency chain can add unpacking and repacking work; such a chain can
benefit from a p39 intermediate.  Addition and subtraction have no such chain:
each scalar or matrix component needs one operation.  The two components of a
complex result are independent.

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

Cancellation in subtraction, or in addition of opposite signs, can make the
relative error arbitrarily large.  It does not weaken the result claim because
the p34 operation rounds the exact difference or sum directly to the result
lattice.  The absolute error retains the ulp bound, and an exactly
representable cancellation residue is returned exactly.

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

The wide `addComplex` and `subComplex` helpers keep the context supplied by the
caller.  Their consumers include solver and graph calculations whose values
can have more than 34 digits.  Replacing that context with a fixed p34 or p39
context would narrow those consumers.

## Matrix routes

The matrix/matrix helpers apply `real34Add` or `real34Subtract` once to each
result component.  Real-matrix conversion to a complex matrix adds an exact
zero imaginary component.  The direct scalar/matrix routes likewise perform
one p34 operation on each affected component; an unchanged component is copied
or has its sign changed exactly.  Thus every component has the scalar error
bound, and p34 is minimal for the same 34-digit identity example.

Repeated element visits are independent rather than one arithmetic dependency
chain.  The single-operation cost rule therefore supports p34 for these routes.
Matrix dimensions are checked before component arithmetic.  A mismatch reports
the matrix error and preserves the input registers.

An angle tag on a Real34 scalar is deliberately treated as metadata in matrix
addition and subtraction.  The stored numeric coefficient is applied to every
matrix element without angle conversion, and matrix results have no angle
tag.  Existing matrix fixtures establish the same behaviour for degree and
multiple-of-pi tags in both operand orders.

## Specials and exponent limits

NaNs, infinities, signed zero, overflow, underflow and subnormal values use the
project Real34 wrappers and the selected p34 rounding mode.  No wider
coefficient precision changes the required IEEE result.  With special results
enabled, signed zeros and non-finite values are retained component by component.
With special results disabled, result adjustment reports a positive or negative
infinity error and restores the inputs; ordinary zero results use the project's
positive-zero convention.  The same adjustment visits every real or complex
matrix element.

## Angle-tagged routes

The angle-tagged scalar paths combine arithmetic with
`convertAngleFromTo` and use `ctxtReal39`.  Their error includes the conversion
factor and any range reduction, so the single-operation argument above does
not establish a narrower context for those paths.  Keeping p39 also avoids a
chain of p34 conversions.  The accepted p39-to-p34 boundary rule applies when
the converted result is stored.

## Verification

The existing file-driven suites exercise the covered routes:

- `addition_real.txt` and `addition_complex.txt`;
- `subtraction_real.txt` and `subtraction_complex.txt`;
- `addition_realMatrix.txt` and `addition_complexMatrix.txt`;
- `subtraction_realMatrix.txt` and `subtraction_complexMatrix.txt`;
- `multiplication_real.txt` and the real-scalar cases in
  `multiplication_complex.txt`;
- `division_real.txt` and the real-scalar cases in `division_complex.txt`.

The addition/subtraction subset contains 324 successful function invocations.
The new cases use exact subtraction and scaling by `1e40` to expose result digit
34 despite the file tester's normal comparison tolerance.  They cover all
seven selected rounding modes, cancellation to `1e-33`, signed zero, NaN,
infinity, matrix overflow restoration, matrix dimension errors, mixed scalar
routes and both matrix types.

As a width discriminator, an isolated p33 mutation of `addRealReal` fails five
addition cases; the corresponding `subRealReal` mutation fails five subtraction
cases.  Residuals after scaling reach `9e7`.  Production p34 succeeds in every
case, and no source-width change is warranted.
