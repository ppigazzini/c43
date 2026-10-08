# C47/R47 Demonstration Programs

The `Makefile` produces `*.p47` from the `*.p47u` using a copy of
`rejig` somewhere in the `PATH`, then uses a build of `t47` at the repo
root or in the `PATH` to `READP` that P47 byte-coded program into the
simulator and `XPORTP` it out as the `*.rtf` form.

New examples should follow the style example set by `FactIt.p47u`.
The same three files are kept for a program in a subdirectory.
`tvm/` is Duncan's TVM set.
