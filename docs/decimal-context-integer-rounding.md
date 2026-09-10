# Decimal context analysis for integer-valued rounding

## Scope

This analysis covers the real34 and complex34 component routes shared by
`fnIp`, `fnCeil` and `fnFloor`.  Integer and matrix dispatch are separate.

## Error analysis

`realToIntegralValue` rounds one real34 input to an integral value under an
explicit mode: toward zero, toward positive infinity or toward negative
infinity.  Removing the fractional digits cannot create more significant
coefficient digits than the input already has.  The finite result therefore
fits in 34 digits exactly.

Using `ctxtReal34` applies the requested integral rounding in one operation.
There is no intermediate approximation and no later arithmetic needing guard
digits.  A context below 34 digits would round an already integral 34-digit
input, so p34 is minimal.

Each complex component is independent and has the same argument.  NaNs and
infinities are processed by the existing special-value branch before the
integral operation.

## Decision

Change the shared `doIP` helper from `ctxtReal39` to `ctxtReal34`.  This removes
five unused coefficient digits from all scalar and complex calls.  The
existing file-driven `integerPart.txt`, `ceil.txt` and `floor.txt` suites
exercise positive and negative fractions, exact integers, complex components,
NaNs and infinities.
