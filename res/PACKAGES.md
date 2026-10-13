Which of the 5 files (PACKAGE 1 ... PACKAGE 4 or dmcp5) do I load?

## Short answer

- **DM42n**: load **dmcp5**
- **Original DM42 (non-n)**: Choose **PACKAGE 1** or **PACKAGE 2** or **PACKAGE 3** or **PACKAGE 4**

## Long answer

On the DM42n there is sufficient flash storage, so there is no package choice to make: all functions are always available.  
Some features are carried only by **dmcp5** and by the simulator, because they do not fit any of the four original-DM42 packages: the 1000 digit X.FN engine, the 2D/3D vector conversions, the 159 digit cubic, quadratic and eigenvalue paths, **x→POLY / V→Σ=0**, the algebraic number identification commands (3,896 bytes), and the matrix SHOW extension (5,408 bytes).  
**dmcp5** is the full C47 firmware and is the correct and only option. It does not fit on the original DM42.

On the original DM42, flash space is constrained. To make C47 fit, the firmware is built in four mutually exclusive variants:

- **PACKAGE 1** retains all distributions, Bessel and Orthogonal polynomial functions, fast financial functions, eigenvalues, SLVP, structured programming, ELEC functions and IR printing; omits Elliptic functions.
- **PACKAGE 2** retains the full X.FN menu (Elliptic, Bessel, Orthogonal), fast financial functions, eigenvalues, SLVP, structured programming, ELEC functions and IR printing; loses the F, Binomial, Negative Binomial, Hypergeometric, Poisson, Geometric, GEV, Pareto, Uniform and Discrete Uniform distributions.
- **PACKAGE 3** retains all distributions, the full X.FN menu, eigenvalues, SLVP, structured programming and ELEC functions; financial functions are slower and lower precision; omits IR printing.
- **PACKAGE 4** is the minimal build used for the GitLab pipeline. It has no distributions and omits Elliptic, Bessel and Orthogonal polynomial, eigenvalue, SLVP, structured programming and ELEC functions; financial functions are slower and lower precision; includes IR printing.


Apart from these exclusions, the packages are functionally identical. None is “better”; each simply trades one feature set for another to meet the memory limit.

If you have two original DM42 units converted to C47, installing different packages could make sense and effectively gives you access to the complete function set across the two machines.

The precise feature balance may vary slightly between releases as code size fluctuates, but this split is deliberate and should be expected on the original DM42.

## Feature matrix: 2026-10-12

```
       Pkg │ DIST    │ X.FN              │ FIN   │ EIGEN │ ELEC │ IR │ STRUCT
      ─────┼─────────┼──────────---------┼───────┼───────┼──────┼────┼────────
        1  │ all     │ no ellip & bessel │ ✅    │   ✅  │  ✅  │ ✅ │   ✅
        2  │ limit   │ full              │ ✅    │   ✅  │  ✅  │ ✅ │   ✅
        3  │ all     │ full              │ slow  │   ✅  │  ✅  │ ❌ │   ✅
        4  │ none    │ no e-B-O          │ slow  │   ❌  │  ✅  │ ✅ │   ✅


      DIST   all      every distribution
             limit    Normal, StdNormal, LogNormal
             none     no distributions
      X.FN   full     includes elliptic, Bessel, Orthogonal
             no ellip without elliptic
             no e-B-O none of elliptic, Bessel, Orthogonal
      FIN    fast     financial funcs at full precision/speed
             slow     financial funcs available, but lower precision and slower
      EIGEN  ✅       EIGVAL + EIGVEC (est. > 16 digits) + MSQRT + SLVP
             ❌       none of the above
      ELEC   ✅       Star/Delta, Impedance, phase-sequence, parallel funcs
             ❌       none of the above
      IR     ✅       IR printing
             ❌       no IR printing
      STRUCT ✅       structured programs: 10 nesting levels, 4 FOR loops, 10 IF, 10 DO, 10 REPEAT
      All C47 / DM42 packages (common to 1–4): no 2D/3D VECTOR conversions (matrix functions stay), no number editing, no 1000-digit XFN math.
  PACKAGE 4 is the minimal build for the GitLab pipeline, and its financial functions have neither the analytical formulas nor the Newton step.
  
  All C47 / DM42 packages (common to 1–4):
  2D/3D  ❌       VECTOR conversions (matrix functions stay)
  1000-d ❌       1000-digit XFN math
  cubic  ❌       no 159 digit cubic solver (only 75 d internal)
  quadr  ❌       no 159 digit quadratic solver (only 75 d internal)
  eigen  ❌       no 159 digit eigenvalue paths
  poly   ❌       no x→POLY and V→Σ=0
  mxShow ❌       no large matrix SHOW extension, which gives 9 matrix rows instead of 11, a vector on one line, 15-d instead of 34-d
  MxALL  ❌       no matrix own format, only ALL

---

The differences are detailed here:  
https://gitlab.com/h2x/c47-wiki/-/wikis/home#differences-between-models
