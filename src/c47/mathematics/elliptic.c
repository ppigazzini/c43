// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file elliptic.c
 ***********************************************/

#include "c47.h"

#define ELLIPTIC_N 24
#define ELLIPTIC_PI(c)      ((c)->digits > 39 ? const75_pi : const39_pi)
#define ELLIPTIC_PI_ON_2(c) ((c)->digits > 39 ? const75_piOn2 : const39_piOn2)
#define ELLIPTIC_PI_ON_4(c) ((c)->digits > 39 ? const75_piOn4 : const39_piOn4)
#define ELLIPTIC_2_PI(c)    ((c)->digits > 39 ? const75_2pi : const39_2pi)

#if defined(OPTION_ELLIPTIC)


void _ellipseE(void) {
  real_t x, y;
  if(!getRegisterAsReal(REGISTER_Y, &y) || !getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }
  if(!saveLastX()) {
    return;
  }
  real_t reX, a, b, sum;
  realCopyAbs(&x, &x);
  realCopyAbs(&y, &y);
  // ensure a <= b: a is smaller, b is larger
  if(realCompareGreaterThan(&x, &y)) {
    realCopy(&y, &a);
    realCopy(&x, &b);
  }
  else {
    realCopy(&x, &a);
    realCopy(&y, &b);
  }
  realSubtract(&b, &a, &reX, &ctxtReal39);
  realDivide(&reX, &b, &reX, &ctxtReal39);
  realDivide(&a, &b, &sum, &ctxtReal39);
  realAdd(const_1, &sum, &sum, &ctxtReal39);
  realMultiply(&reX, &sum, &reX, &ctxtReal39);
  convertRealToResultRegister(&reX, REGISTER_X, amNone);
  adjustResult(REGISTER_X, false, false, -1, -1, -1);
  temporaryInformation = TI_ELLIPSE_M;
}

void fnEllipse(uint16_t unusedButMandatoryParameter) {
  processIntRealComplexDyadicFunction(&_ellipseE, NULL, &_ellipseE, &_ellipseE);
}

void fnKtoM(uint16_t unusedButMandatoryParameter) {
  fnSquare(NOPARAM);
  temporaryInformation = TI_ELLIPSE_M;
}

void fnMtoK(uint16_t unusedButMandatoryParameter) {
  fnSquareRoot(NOPARAM);
  temporaryInformation = TI_ELLIPSE_K;
}

void fnMtoTheta(uint16_t unusedButMandatoryParameter) {
  fnSquareRoot(NOPARAM);
  fnArcsin(NOPARAM);
  temporaryInformation = TI_ELLIPSE_Theta;
}

void fnThetatoM(uint16_t unusedButMandatoryParameter) {
  fnSin(NOPARAM);
  fnSquare(NOPARAM);
  temporaryInformation = TI_ELLIPSE_M;
}

static void _calc_real_elliptic(real_t *sn, real_t *cn, real_t *dn, const real_t *u, const real_t *m, realContext_t *realContext) {
  real_t a, b, e, f, g;
  real_t *MU, *NU, *C, *D;
  real_t sin_umu, cos_umu, t, r;
  int n = 0;

  if((MU = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
    if((NU = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
      if((C = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
        if((D = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
          #define mu(n) (MU + (n))
          #define nu(n) (NU + (n))
          #define c(n)  (C + (n))
          #define d(n)  (D + (n))

          if(realIsNegative(m) || realCompareLessThan(const_1, m)) {
            realSetNaN(sn);
            realSetNaN(cn);
            realSetNaN(dn);
            freeC47Blocks(MU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(NU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(C, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(D, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            return;
          }
          if(realIsZero(m)) {
            C47_WP34S_Cvt2RadSinCosTan(u, amRadian, sn, cn, NULL, realContext);
            realSetOne(dn);
            freeC47Blocks(MU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(NU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(C, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(D, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            return;
          }
          realSubtract(m, const_1, &a, realContext);
          if(realIsZero(&a)) {
            WP34S_SinhCosh(u, &a, &b, realContext);
            realDivide(const_1, &b, cn, realContext);
            realMultiply(&a, cn, sn, realContext);
            realCopy(cn, dn);
            freeC47Blocks(MU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(NU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(C, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(D, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            return;
          }

          realSubtract(const_1, m, &a, realContext);
          realSquareRoot(&a, &a, realContext);
          n = realAgmStep(const_1, &a, &b, MU, NU, ELLIPTIC_N, realContext);
          if(n == 0) {
            realSetZero(&e);  // No AGM step for |m| below about 1e-71: e = 0 selects the branch below that gives sin u, cos u and 1, the m = 0 limit to 75 digits.
          }
          else {
            realSubtract(mu(n-1), nu(n-1), &e, realContext);
          }

          realMultiply(u, mu(n), &a, realContext);
          C47_WP34S_Cvt2RadSinCosTan(&a, amRadian, &sin_umu, &cos_umu, NULL, realContext);
          realCopyAbs(&cos_umu, &b);
          //if(realCompareAbsLessThan(&sin_umu, &b))
          //  realDivide(&sin_umu, &cos_umu, &t, realContext);
          //else
            realDivide(&cos_umu, &sin_umu, &t, realContext);
          if(realIsZero(&sin_umu)) {
            realSetZero(sn);
            realSetOne(cn);
            realSetOne(dn);
            freeC47Blocks(MU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(NU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(C, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            freeC47Blocks(D, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
            return;
          }

          realMultiply(mu(n), &t, c(n), realContext);
          realSetOne(d(n));

          while(n > 0) {
            n--;
            realMultiply(d(n+1), c(n+1), c(n), realContext);
            realMultiply(c(n+1), c(n+1), &a, realContext);
            realDivide(&a, mu(n+1), &r, realContext);
            realAdd(&r, nu(n), &a, realContext);
            realAdd(&r, mu(n), &b, realContext);
            realDivide(&a, &b, d(n), realContext);
          }
          complexMagnitude(const_1, c(0), &f, realContext);
          if(realIsNegative(&e)) {
            realSubtract(const_1, m, &a, realContext);
            realSquareRoot(&a, &g, realContext);
            realDivide(&g, d(0), dn, realContext);

            realDivide(dn, &f, cn, realContext);
            if(realIsNegative(&cos_umu)) {
              realChangeSign(cn);
            }

            realDivide(c(0), &g, &a, realContext);
            realMultiply(cn, &a, sn, realContext);
          }
          else {
            realCopy(d(0), dn);

            realDivide(const_1, &f, sn, realContext);
            if(realIsNegative(&sin_umu)) {
              realChangeSign(sn);
            }
            realMultiply(c(0), sn, cn, realContext);
          }

          #undef mu
          #undef nu
          #undef c
          #undef d

          freeC47Blocks(D, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
        }
        else {
          displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
          realSetNaN(sn);
          realSetNaN(cn);
          realSetNaN(dn);
        }
        freeC47Blocks(C, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
      }
      else {
        displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
        realSetNaN(sn);
        realSetNaN(cn);
        realSetNaN(dn);
      }
      freeC47Blocks(NU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
    }
    else {
      displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
      realSetNaN(sn);
      realSetNaN(cn);
      realSetNaN(dn);
    }
    freeC47Blocks(MU, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
  }
  else {
    displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
    realSetNaN(sn);
    realSetNaN(cn);
    realSetNaN(dn);
  }
}

static void calc_real_elliptic(real_t *sn, real_t *cn, real_t *dn, const real_t *u, const real_t *m, realContext_t *realContext) {
  real_t s_n, c_n, d_n;

  if(sn == NULL) {
    sn = &s_n;
  }
  if(cn == NULL) {
    cn = &c_n;
  }
  if(dn == NULL) {
    dn = &d_n;
  }

  if(realCompareLessThan(const_1, m)) {
    real_t k, uk, m_1;
    realSquareRoot(m, &k, realContext);
    realMultiply(&k, u, &uk, realContext);
    realDivide(const_1, m, &m_1, realContext);
    _calc_real_elliptic(sn, dn, cn, &uk, &m_1, realContext);
    realDivide(sn, &k, sn, realContext);
  }
  else if(realIsNegative(m)) {
    real_t mu, mu1, v, s, c, d;
    realSubtract(const_1, m, &mu1, realContext);
    realDivide(const_1, &mu1, &mu1, realContext);
    realMultiply(&mu1, m, &mu, realContext);
    realChangeSign(&mu);
    realSquareRoot(&mu1, &mu1, realContext);
    realDivide(u, &mu1, &v, realContext);
    _calc_real_elliptic(&s, &c, &d, &v, &mu, realContext);
    realDivide(&s, &d, sn, realContext);
    realDivide(&c, &d, cn, realContext);
    realDivide(const_1, &d, dn, realContext);
    realMultiply(sn, &mu1, sn, realContext);
  }
  else {
    _calc_real_elliptic(sn, cn, dn, u, m, realContext);
  }
}

static void elliptic_setup_cpx_real(real_t *r,
                                    real_t *snuk, real_t *cnuk, real_t *dnuk,
                                    real_t *snvki, real_t *cnvki, real_t *dnvki,
                                    const real_t *u, const real_t *v,
                                    const real_t *m, realContext_t *realContext) {
  real_t m_1;
  realSubtract(const_1, m, &m_1, realContext);

  calc_real_elliptic(snuk, cnuk, dnuk, u, m, realContext);
  calc_real_elliptic(snvki, cnvki, dnvki, v, &m_1, realContext);

  realMultiply(m, snuk, r, realContext);
  realMultiply(r, snuk, r, realContext);
  realMultiply(r, snvki, r, realContext);
  realMultiply(r, snvki, r, realContext);
  realFMA(cnvki, cnvki, r, r, realContext);
}

static int jacobi_check_inputs(real_t *m, real_t *uReal, real_t *uImag, bool_t *realInput) {
  bool_t cmplx = false;

  if(!getRegisterAsComplexOrReal(REGISTER_X, uReal, uImag, &cmplx) || !getRegisterAsReal(REGISTER_Y, m) || !saveLastX()) {
    return 0;
  }
  *realInput = !cmplx;
  return 1;
}



static int jacobi_check_inputs_phi(real_t *m, real_t *phiReal, real_t *phiImag, bool_t *realInput) {
  if(getRegisterDataType(REGISTER_X) == dtComplex34) {
    return jacobi_check_inputs(m, phiReal, phiImag, realInput);
  }
  angularMode_t xAngularMode;
  if(!getRegisterAsRealAngle(REGISTER_X, phiReal, &xAngularMode, !ifLongIntegerDoAngleReduction) || !getRegisterAsReal(REGISTER_Y, m) || !saveLastX()) {
    return 0;
  }

     // const real_t *angle45, *angle90, *angle180;
     // angle45  = const_0;
     // angle90  = const_0;
     // angle180 = const_0;
     // reduceAngleToRange(phiReal, &angle45, &angle90, &angle180, &xAngularMode, ctxtReal75.digits, &ctxtReal75);
     // Removed the angle reduction as the reduction is a lot more complcated than simplistic modulo 2𝝅

  convertAngleFromTo(phiReal, xAngularMode, amRadian, &ctxtReal75);
  realSetZero(phiImag);
  *realInput = true;
  return 1;
}

/**
 * Adds 2 pi n to am, the angle of cn + i sn in (-pi, pi], with n = round(u / (4K) - am / (2 pi)) the winding count. For m < 1 am rises by pi each 2K; subtracting the
 * wrapped angle before rounding keeps n exact at an odd multiple of 2K, where u / (4K) alone lands on a half-integer and the round tie disagrees with the atan2 branch.
 */
static void _jacobiAmUnfold(const real_t *u, const real_t *m, real_t *am, realContext_t *realContext) {
  real_t k, t;

  ellipticKE(m, &k, NULL, NULL, NULL, realContext);
  realDivide(u, &k, &k, realContext);
  realMultiply(&k, const_1on4, &k, realContext);
  realDivide(am, const75_2pi, &t, realContext);
  realSubtract(&k, &t, &k, realContext);
  realToIntegralValue(&k, &k, DEC_ROUND_HALF_EVEN, realContext);
  realFMA(&k, const75_2pi, am, am, realContext);
}

void jacobiElliptic(const real_t *u, const real_t *m, real_t *am, real_t *sn, real_t *cn, real_t *dn, realContext_t *realContext) {
  real_t _sn, _cn;

  if(sn == NULL) {
    sn = &_sn;
  }
  if(cn == NULL) {
    cn = &_cn;
  }
  calc_real_elliptic(sn, cn, dn, u, m, realContext);
  if(am) {
    // For m < 1 am is atan2(sn, cn) unfolded, which keeps its digits next to u = K where asin(sn) folds into [-pi/2, pi/2]. For m >= 1, am stays within
    // asin(1 / sqrt m) of 0 and is asin(sn).
    if(realCompareLessThan(m, const_1)) {
      C47_WP34S_Atan2(sn, cn, am, realContext);
      _jacobiAmUnfold(u, m, am, realContext);
    }
    else {
      C47_WP34S_Asin(sn, am, realContext);
    }
  }
}

void jacobiComplexAm(const real_t *ur, const real_t *ui, const real_t *m, real_t *rr, real_t *ri, realContext_t *realContext) {
  if(realCompareLessThan(m, const_1)) {
    // am = -i ln(cn + i sn), its real part unfolded as for a real u
    real_t sr, si, cr, ci;

    jacobiComplexSn(ur, ui, m, &sr, &si, realContext);
    jacobiComplexCn(ur, ui, m, &cr, &ci, realContext);
    realSubtract(&cr, &si, &cr, realContext);
    realAdd(&ci, &sr, &ci, realContext);
    lnComplex(&cr, &ci, ri, rr, realContext);
    realChangeSign(ri);
    _jacobiAmUnfold(ur, m, rr, realContext);
  }
  else {
    jacobiComplexSn(ur, ui, m, rr, ri, realContext);
    ArcsinComplex(rr, ri, rr, ri, realContext);
  }
}

void jacobiComplexSn(const real_t *ur, const real_t *ui, const real_t *m, real_t *rr, real_t *ri, realContext_t *realContext) {
  // SN(u + i v, m) = sn(u, m) . dn(v, 1-m) / denom
  //                  + i . cn(u, m) . dn(u, m) . sn(v, 1-m) . cn(v, 1-m) / denom
  // where
  //    denom = cn(v, 1-m)^2 + m * dn(u, m)^2 * sn(v, 1-m)^2

  real_t a, b, denom, snuk, cnuk, dnuk, snvki, cnvki, dnvki;
  elliptic_setup_cpx_real(&denom, &snuk, &cnuk, &dnuk, &snvki, &cnvki, &dnvki, ur, ui, m, realContext);

  realMultiply(&snuk, &dnvki, &a, realContext);
  realDivide(&a, &denom, rr, realContext);

  realMultiply(&cnuk, &dnuk, &a, realContext);
  realMultiply(&a, &snvki, &b, realContext);
  realMultiply(&b, &cnvki, &a, realContext);
  realDivide(&a, &denom, ri, realContext);
}

void jacobiComplexCn(const real_t *ur, const real_t *ui, const real_t *m, real_t *rr, real_t *ri, realContext_t *realContext) {
  // CN(u + i v, m) = cn(u, m) . cn(v, 1-m) / denom
  //                  - i . sn(u, m) . dn(u, m) . sn(v, 1-m) . dn(v, 1-m) / denom
  // where
  //    denom = cn(v, 1-m)^2 + m * dn(u, m)^2 * sn(v, 1-m)^2

  real_t a, b, denom, snuk, cnuk, dnuk, snvki, cnvki, dnvki;
  elliptic_setup_cpx_real(&denom, &snuk, &cnuk, &dnuk, &snvki, &cnvki, &dnvki, ur, ui, m, realContext);

  realMultiply(&cnuk, &cnvki, &a, realContext);
  realDivide(&a, &denom, rr, realContext);

  realMultiply(&snuk, &dnuk, &a, realContext);
  realMultiply(&a, &snvki, &b, realContext);
  realMultiply(&b, &dnvki, &a, realContext);
  realDivide(&a, &denom, &b, realContext);
  realMinus(&b, ri, realContext);
}

void jacobiComplexDn(const real_t *ur, const real_t *ui, const real_t *m, real_t *rr, real_t *ri, realContext_t *realContext) {
  // DN(u + i v, m) = dn(u, m) . cn(v, 1-m) . dn(v, 1-m) / denom
  //                  - i . m . sn(u, m) . cn(u, m) . sn(v, 1-m) / denom
  // where
  //    denom = cn(v, 1-m)^2 + m * dn(u, m)^2 * sn(v, 1-m)^2

  real_t a, b, denom, snuk, cnuk, dnuk, snvki, cnvki, dnvki;
  elliptic_setup_cpx_real(&denom, &snuk, &cnuk, &dnuk, &snvki, &cnvki, &dnvki, ur, ui, m, realContext);

  realMultiply(&dnuk, &cnvki, &a, realContext);
  realMultiply(&a, &dnvki, &b, realContext);
  realDivide(&b, &denom, rr, realContext);

  realMinus(m, &b, realContext);
  realMultiply(&b, &snuk, &a, realContext);
  realMultiply(&a, &cnuk, &b, realContext);
  realMultiply(&b, &snvki, &a, realContext);
  realDivide(&a, &denom, ri, realContext);
}

void ellipticKE(const real_t *m, real_t *k, real_t *ki, real_t *e, real_t *ei, realContext_t *realContext) {
  real_t a, b, cr, ci;

  if(k) {
    realSetNaN(k);
  }
  if(ki) {
    realSetZero(ki);
  }
  if(e) {
    realSetNaN(e);
  }
  if(ei) {
    realSetZero(ei);
  }

  if(realCompareLessEqual(m, const_1)) {
    if(realCompareEqual(m, const_1)) {
      if(k) {
        realSetPlusInfinity(k);
      }
      if(e) {
        realSetOne(e);
      }
    }
    else if(realCompareEqual(m, const_0)) {
      if(k) {
        realCopy(ELLIPTIC_PI_ON_2(realContext), k);
      }
      if(e) {
        realCopy(ELLIPTIC_PI_ON_2(realContext), e);
      }
    }
    else {
      realSubtract(const_1, m, &b, realContext);
      realSquareRoot(&b, &b, realContext);
      realCopy(m, &a);
      realAgmForE(const_1, &b, &a, &b, realContext);
      realDivide(ELLIPTIC_PI_ON_2(realContext), &b, &b, realContext);
      if(k) {
        realCopy(&b, k);
      }

      if(e) {
        realSubtract(&a, const_1, &a, realContext);
        realChangeSign(&a);
        realMultiply(&a, &b, &b, realContext);
        realCopy(&b, e);
      }
    }
  }
  else if(ki || ei) {
    if(k) {
      realSetNaN(k);
    }
    if(e) {
      realSetNaN(e);
    }

    if(k && ki && !e && !ei) {
      // K(m) = (K(1/m) - i K(1 - 1/m)) / sqrt(m) and K(x) = pi/2 / AGM(1, sqrt(1 - x)) give K(m) = pi/2 / AGM(sqrt(m), sqrt(m - 1)) - i pi/2 / AGM(sqrt(m), 1),
      // as the AGM scales with its arguments. No 1 - 1/m is rounded on the way, which at p39 keeps only 39 - log10(m) digits of 1/m. An infinite m gives the limit 0
      // and a NaN gives NaN, here without the AGM.
      if(realIsSpecial(m)) {
        realDivide(const_1, m, k, realContext);
        realDivide(const__1, m, ki, realContext);
      }
      else {
        realSquareRoot(m, &a, realContext);
        realSubtract(m, const_1, &b, realContext);
        realSquareRoot(&b, &b, realContext);
        realAgm(&a, &b, &b, realContext);
        realAgm(&a, const_1, &a, realContext);
        realDivide(ELLIPTIC_PI_ON_2(realContext), &b, k, realContext);
        realDivide(ELLIPTIC_PI_ON_2(realContext), &a, ki, realContext);
        realChangeSign(ki);
      }
    }
    else {
      realSubtract(m, const_1, &b, realContext);
      realSquareRoot(&b, &b, realContext);
      realCopy(m, &cr);
      realSetZero(&ci);
      complexAgmForE(const_1, const_0, const_0, &b, &cr, &ci, &a, &b, realContext);
      divRealComplex(ELLIPTIC_PI_ON_2(realContext), &a, &b, &a, &b, realContext);
      if(k && ki) {
        realCopy(&a, k);
        realCopy(&b, ki);
      }

      if(e && ei) {
        realSubtract(&cr, const_1, &cr, realContext);
        realChangeSign(&cr);
        realChangeSign(&ci);
        mulComplexComplex(&a, &b, &cr, &ci, &a, &b, realContext);
        realCopy(&a, e);
        realCopy(&b, ei);
      }
    }
  }
}

static void rcSqrt(const real_t *x, real_t *r, real_t *i, realContext_t *realContext) {
  real_t xx;

  realCopy(x, &xx);
  if(realIsNegative(&xx)) {
    realSetPositiveSign(&xx);
    realSquareRoot(&xx, i, realContext);
    realSetZero(r);
  }
  else {
    realSquareRoot(&xx, r, realContext);
    realSetZero(i);
  }
}

static void _ellipticFE_lambda_mu(const real_t *phi, const real_t *psi, const real_t *m, real_t *lambda, real_t *lambdaI, real_t *mu, real_t *muI, realContext_t *realContext) {
  // Abramowitz & Stegun §17.4.11
  real_t m1, b, c, csc2Phi, tan2Phi, cot2Phi, sinh2Psi, cot2Lambda, cot2LambdaI;

  realSubtract(const_1, m, &m1, realContext);

  C47_WP34S_Cvt2RadSinCosTan(phi, amRadian, &csc2Phi, &cot2Phi, &tan2Phi, realContext);
  realDivide(const_1, &csc2Phi, &csc2Phi, realContext);
  realMultiply(&csc2Phi, &csc2Phi, &csc2Phi, realContext);
  realDivide(const_1, &tan2Phi, &cot2Phi, realContext);
  realMultiply(&tan2Phi, &tan2Phi, &tan2Phi, realContext);
  realMultiply(&cot2Phi, &cot2Phi, &cot2Phi, realContext);
  WP34S_SinhCosh(psi, &sinh2Psi, NULL, realContext);
  realMultiply(&sinh2Psi, &sinh2Psi, &sinh2Psi, realContext);

  realMultiply(m, &sinh2Psi, &b, realContext);
  realFMA(&b, &csc2Phi, &cot2Phi, &b, realContext);
  realSubtract(&b, &m1, &b, realContext);
  realChangeSign(&b);
  realMultiply(&m1, &cot2Phi, &c, realContext);
  realChangeSign(&c);

  realMultiply(const__4, &c, &cot2Lambda, realContext);
  realFMA(&b, &b, &cot2Lambda, &cot2Lambda, realContext);
  rcSqrt(&cot2Lambda, &cot2Lambda, &cot2LambdaI, realContext);
  realSubtract(&cot2Lambda, &b, &cot2Lambda, realContext);
  realMultiply(&cot2Lambda, const_1on2, &cot2Lambda, realContext);
  realMultiply(&cot2LambdaI, const_1on2, &cot2LambdaI, realContext);

  if(realIsZero(&cot2LambdaI)) {
    realDivide(const_1, &cot2Lambda, lambda, realContext);
    rcSqrt(lambda, lambda, lambdaI, realContext);
    if(realIsZero(lambdaI)) {
      C47_WP34S_Atan(lambda, lambda, realContext);
    }
    else {
      ArctanComplex(lambda, lambdaI, lambda, lambdaI, realContext);
    }

    if(realIsZero(&cot2Lambda) && realIsZero(&cot2LambdaI)) {
      realSetNegativeOne(mu);
    }
    else {
      realFMA(&tan2Phi, &cot2Lambda, const__1, mu, realContext);
    }
    realDivide(mu, m, mu, realContext);
    rcSqrt(mu, mu, muI, realContext);
    if(realIsZero(muI)) {
      C47_WP34S_Atan(mu, mu, realContext);
    }
    else {
      ArctanComplex(mu, muI, mu, muI, realContext);
    }
  }
  else {
    divRealComplex(const_1, &cot2Lambda, &cot2LambdaI, lambda, lambdaI, realContext);
    sqrtComplex(lambda, lambdaI, lambda, lambdaI, realContext);
    ArctanComplex(lambda, lambdaI, lambda, lambdaI, realContext);

    if(realIsZero(&cot2Lambda) && realIsZero(&cot2LambdaI)) {
      realSetNegativeOne(mu);
      realSetZero(muI);
    }
    else {
      realFMA(&tan2Phi, &cot2Lambda, const__1, mu, realContext);
      realMultiply(&tan2Phi, &cot2LambdaI, muI, realContext);
    }
    realDivide(mu, m, mu, realContext);
    realDivide(muI, m, muI, realContext);
    sqrtComplex(mu, muI, mu, muI, realContext);
    ArctanComplex(mu, muI, mu, muI, realContext);
  }
}

static void carlsonRF(const real_t *x0, const real_t *y0, const real_t *z0, real_t *res, realContext_t *realContext) {
  // Carlson RF via duplication, DLMF 19.26.17: RF(x,y,z) = 1/sqrt(A) at convergence
  real_t x, y, z, sx, sy, sz, lam, lam4;
  const real_t *tol = (realContext->digits <= 39) ? const_1e_37 : const_1e_49;
  realCopy(x0, &x);
  realCopy(y0, &y);
  realCopy(z0, &z);
  do {
    realSquareRoot(&x, &sx, realContext);
    realSquareRoot(&y, &sy, realContext);
    realSquareRoot(&z, &sz, realContext);
    realMultiply(&sx, &sy, &lam, realContext);
    realFMA(&sy, &sz, &lam, &lam, realContext);             // lam = sqrt(xy)+sqrt(yz)+sqrt(zx)
    realFMA(&sz, &sx, &lam, &lam, realContext);
    realMultiply(&lam, const_1on4, &lam4, realContext);     // lam4 = lam/4
    realFMA(&x, const_1on4, &lam4, &x, realContext);        // x = x/4 + lam/4
    realFMA(&y, const_1on4, &lam4, &y, realContext);        // y = y/4 + lam/4
    realFMA(&z, const_1on4, &lam4, &z, realContext);        // z = z/4 + lam/4
  } while(!WP34S_RelativeError(&x, &y, tol, realContext) || !WP34S_RelativeError(&x, &z, tol, realContext));
  realSquareRoot(&x, res, realContext);
  realDivide(const_1, res, res, realContext);
}

static void carlsonRD(const real_t *x0, const real_t *y0, const real_t *z0, real_t *res, realContext_t *realContext) {
  // Carlson RD via duplication algorithm, Carlson 1995 eq. 2.7
  // RD(x,y,z) = 3*sum_{k} fac_k/(sz_k*(z_k+lam_k)) + fac_n/A^(3/2)
  real_t x, y, z, sx, sy, sz, lam, lam4, sum, fac, t;
  const real_t *tol = (realContext->digits <= 39) ? const_1e_37 : const_1e_49;
  realCopy(x0, &x);
  realCopy(y0, &y);
  realCopy(z0, &z);
  realSetZero(&sum);
  realSetOne(&fac);
  do {
    realSquareRoot(&x, &sx, realContext);
    realSquareRoot(&y, &sy, realContext);
    realSquareRoot(&z, &sz, realContext);
    realMultiply(&sx, &sy, &lam, realContext);
    realFMA(&sy, &sz, &lam, &lam, realContext);             // lam = sqrt(xy)+sqrt(yz)+sqrt(zx)
    realFMA(&sz, &sx, &lam, &lam, realContext);
    realAdd(&z, &lam, &t, realContext);                     // t = z + lam
    realMultiply(&t, &sz, &t, realContext);                 // t = sz*(z+lam)
    realDivide(&fac, &t, &t, realContext);                  // t = fac/(sz*(z+lam))
    realAdd(&sum, &t, &sum, realContext);                   // sum += fac/(sz*(z+lam))
    realMultiply(&lam, const_1on4, &lam4, realContext);     // lam4 = lam/4
    realFMA(&x, const_1on4, &lam4, &x, realContext);        // x = x/4 + lam/4
    realFMA(&y, const_1on4, &lam4, &y, realContext);        // y = y/4 + lam/4
    realFMA(&z, const_1on4, &lam4, &z, realContext);        // z = z/4 + lam/4
    realMultiply(&fac, const_1on4, &fac, realContext);      // fac /= 4
  } while(!WP34S_RelativeError(&x, &y, tol, realContext) || !WP34S_RelativeError(&x, &z, tol, realContext));
  realSquareRoot(&x, &sx, realContext);                     // sx = sqrt(A)
  realMultiply(&x, &sx, res, realContext);                  // res = A^(3/2)
  realDivide(&fac, res, res, realContext);                  // res = fac/A^(3/2)
  realFMA(const_3, &sum, res, res, realContext);            // RD = 3*sum + fac/A^(3/2)
}

/**
 * Calculates Carlson RC(1, 1+x) for x greater than -1.
 */
static void carlsonRC1p(const real_t *x, real_t *res, realContext_t *realContext) {
  real_t root;

  if(realIsZero(x)) {
    realSetOne(res);
  }
  else if(realIsPositive(x)) {
    realSquareRoot(x, &root, realContext);
    C47_WP34S_Atan(&root, res, realContext);
    realDivide(res, &root, res, realContext);
  }
  else {
    realCopyAbs(x, &root);
    realSquareRoot(&root, &root, realContext);
    WP34S_ArcTanh(&root, res, realContext);
    realDivide(res, &root, res, realContext);
  }
}

/**
 * Calculates Carlson RJ for nonnegative x, y, z and positive p.
 */
static void carlsonRJ(const real_t *x0, const real_t *y0, const real_t *z0, const real_t *p0, real_t *res, realContext_t *realContext) {
  real_t x, y, z, p, sx, sy, sz, sp, lam, dm, em, rc, sum, fac, a, b, delta;
  const real_t *tol = realContext->digits <= 39 ? const_1e_37 : const_1e_49;

  realCopy(x0, &x);
  realCopy(y0, &y);
  realCopy(z0, &z);
  realCopy(p0, &p);
  realSubtract(p0, x0, &delta, realContext);
  realSubtract(p0, y0, &a, realContext);
  realMultiply(&delta, &a, &delta, realContext);
  realSubtract(p0, z0, &a, realContext);
  realMultiply(&delta, &a, &delta, realContext);
  realSetZero(&sum);
  realSetOne(&fac);

  do {
    realSquareRoot(&x, &sx, realContext);
    realSquareRoot(&y, &sy, realContext);
    realSquareRoot(&z, &sz, realContext);
    realSquareRoot(&p, &sp, realContext);
    realMultiply(&sx, &sy, &lam, realContext);
    realFMA(&sx, &sz, &lam, &lam, realContext);
    realFMA(&sy, &sz, &lam, &lam, realContext);

    realAdd(&sp, &sx, &dm, realContext);
    realAdd(&sp, &sy, &a, realContext);
    realMultiply(&dm, &a, &dm, realContext);
    realAdd(&sp, &sz, &a, realContext);
    realMultiply(&dm, &a, &dm, realContext);
    realMultiply(&fac, &fac, &em, realContext);
    realMultiply(&em, &fac, &em, realContext);
    realMultiply(&em, &delta, &em, realContext);
    realMultiply(&dm, &dm, &a, realContext);
    realDivide(&em, &a, &em, realContext);
    carlsonRC1p(&em, &rc, realContext);
    realMultiply(&fac, &rc, &a, realContext);
    realDivide(&a, &dm, &a, realContext);
    realAdd(&sum, &a, &sum, realContext);

    realMultiply(&lam, const_1on4, &a, realContext);
    realFMA(&x, const_1on4, &a, &x, realContext);
    realFMA(&y, const_1on4, &a, &y, realContext);
    realFMA(&z, const_1on4, &a, &z, realContext);
    realFMA(&p, const_1on4, &a, &p, realContext);
    realMultiply(&fac, const_1on4, &fac, realContext);
  } while(!WP34S_RelativeError(&x, &y, tol, realContext) ||
          !WP34S_RelativeError(&x, &z, tol, realContext) ||
          !WP34S_RelativeError(&x, &p, tol, realContext));

  realAdd(&x, &y, &a, realContext);
  realAdd(&a, &z, &a, realContext);
  realFMA(&p, const_2, &a, &a, realContext);
  realDivide(&a, const_5, &a, realContext);
  realSquareRoot(&a, &b, realContext);
  realMultiply(&a, &b, &a, realContext);
  realDivide(&fac, &a, res, realContext);
  realFMA(const_6, &sum, res, res, realContext);
}

static void _ellipticF(const real_t *phi, const real_t *m, real_t *res, realContext_t *realContext) {
  // F(phi, m) = sin(phi) * RF(cos^2(phi), 1 - m*sin^2(phi), 1)
  real_t s, c, s2, y;
  C47_WP34S_Cvt2RadSinCosTan(phi, amRadian, &s, &c, NULL, realContext);
  realMultiply(&s, &s, &s2, realContext);                    // s2 = sin²phi
  realMultiply(&c, &c, &c, realContext);                     // c  = cos²phi
  realMultiply(m, &s2, &y, realContext);
  realSubtract(const_1, &y, &y, realContext);                // y = 1 - m*sin²phi
  carlsonRF(&c, &y, const_1, res, realContext);              // RF(cos²,1-m*sin²,1)
  realMultiply(&s, res, res, realContext);                   // F = sin*RF
}

/**
 * Calculates the real incomplete elliptic integral of the second kind on the reduced interval.
 */
static void _ellipticE(const real_t *phi, const real_t *m, real_t *res, realContext_t *realContext) {
  real_t s, c, s2, y, rf, rd, a;

  C47_WP34S_Cvt2RadSinCosTan(phi, amRadian, &s, &c, NULL, realContext);
  realMultiply(&s, &s, &s2, realContext);
  realMultiply(&c, &c, &c, realContext);
  realMultiply(m, &s2, &y, realContext);
  realSubtract(const_1, &y, &y, realContext);
  carlsonRF(&c, &y, const_1, &rf, realContext);
  carlsonRD(&c, &y, const_1, &rd, realContext);
  realMultiply(&s, &rf, res, realContext);
  realMultiply(&s2, &s, &a, realContext);
  realMultiply(&a, m, &a, realContext);
  realDivide(&a, const_3, &a, realContext);
  realChangeSign(&a);
  realFMA(&a, &rd, res, res, realContext);
}

/**
 * Returns true when m sin^2(phi) is at most 1, where the Carlson forms of F(phi|m) and E(phi|m) are real. The product is rounded as in _ellipticF and _ellipticE,
 * so their 1 - m sin^2(phi) is not negative when this returns true.
 */
static bool_t _ellipticCarlsonReal(const real_t *phi, const real_t *m, realContext_t *realContext) {
  REAL_T_PTR(s, 75);

  C47_WP34S_Cvt2RadSinCosTan(phi, amRadian, s, NULL, NULL, realContext);
  realMultiply(s, s, s, realContext);
  realMultiply(m, s, s, realContext);
  return !realCompareGreaterThan(s, const_1);
}

static void _ellipticF_1(const real_t *phi, const real_t *m, real_t *res, realContext_t *realContext) {
  // Carlson RF handles full [0,pi/2] range without cancellation; no transformation needed.
  _ellipticF(phi, m, res, realContext);
}

static void _ellipticF_2(const real_t *phi, const real_t *m, real_t *res, realContext_t *realContext) {
  // assumes phi is real and 0 ≤ m ≤ 1
  // Abramowitz & Stegun §17.4.1, §17.4.3
  real_t phi1, phiQuotient, phiRemainder;
  bool_t   remainderNegative = false;

  realCopyAbs(phi, &phi1);
  realDivide(&phi1, ELLIPTIC_PI(realContext), &phiQuotient, realContext);
  realToIntegralValue(&phiQuotient, &phiQuotient, DEC_ROUND_DOWN, realContext);
  realDivideRemainder(&phi1, ELLIPTIC_PI(realContext), &phiRemainder, realContext);
  if(realCompareGreaterThan(&phiRemainder, ELLIPTIC_PI_ON_2(realContext))) {
    realAdd(&phiQuotient, const_1, &phiQuotient, realContext);
    realSubtract(ELLIPTIC_PI(realContext), &phiRemainder, &phiRemainder, realContext);
    remainderNegative = true;
  }

  if(realIsZero(&phiQuotient)) {
    _ellipticF_1(&phiRemainder, m, res, realContext);
  }
  else {
    realAdd(&phiQuotient, &phiQuotient, &phiQuotient, realContext);
    ellipticKE(m, &phi1, NULL, NULL, NULL, realContext);
    _ellipticF_1(&phiRemainder, m, res, realContext);
    if(remainderNegative) {
      realChangeSign(res);
    }
    realFMA(&phiQuotient, &phi1, res, res, realContext);
  }

  if(realIsNegative(phi)) {
    realChangeSign(res);
  }
}

static void _ellipticF_3(const real_t *phi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  if(realIsZero(m)) {
    // Abramowitz & Stegun §17.4.19-20
    realCopy(phi, res);
    realSetZero(resi);
  }
else if(realCompareGreaterThan(m, const_1)) {
    // Abramowitz & Stegun §17.4.15
    // Use one precision level above caller to absorb cancellation in ArcsinComplex for |sqrt(m)*sin(phi)| > 1, which calculates complex theta with precision loss.
    real_t k, m_1, theta, thetai, a;
    realContext_t *hCtx = &ctxtReal75;
    mod2Pi(phi, &theta, hCtx);
    C47_WP34S_Cvt2RadSinCosTan(&theta, amRadian, &a, NULL, NULL, hCtx);
    realSquareRoot(m, &k, hCtx);
    realDivide(const_1, m, &m_1, hCtx);
    realMultiply(&k, &a, &a, hCtx);
    ArcsinComplex(&a, const_0, &theta, &thetai, hCtx);
    ellipticF(&theta, &thetai, &m_1, res, resi, hCtx);           // recurses with m_1=1/m
    divComplexComplex(res, resi, &k, const_0, res, resi, hCtx);
    realPlus(res, res, realContext);                             // round back to caller precision
    realPlus(resi, resi, realContext);
  }  else if(realIsPositive(m)) {
    _ellipticF_2(phi, m, res, realContext);
    realSetZero(resi);
  }
  else {
    _ellipticF(phi, m, res, realContext);
    realSetZero(resi);
  }
}

static void _ellipticF_4(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  if(realIsZero(psi)) {
    _ellipticF_3(phi, m, res, resi, realContext);
  }
  else if(realIsZero(phi)) {
    // Abramowitz & Stegun §17.4.8
    real_t m1, theta;

    realSubtract(const_1, m, &m1, realContext);
    GudermannianReal(psi, &theta, realContext);
    _ellipticF_3(&theta, &m1, resi, res, realContext);
    realChangeSign(res);
  }
  else {
    // Abramowitz & Stegun §17.4.11
    real_t m1, lambda, lambdaI, mu, muI, b, c;

    realSubtract(const_1, m, &m1, realContext);
    _ellipticFE_lambda_mu(phi, psi, m, &lambda, &lambdaI, &mu, &muI, realContext);

    if(realIsZero(&lambdaI)) {
      _ellipticF_3(&lambda, m, &b, &c, realContext);
    }
    else {
      ellipticF(&lambda, &lambdaI, m, &b, &c, realContext); // recurses here
    }
    realCopy(&b, res);
    realCopy(&c, resi);
    if(realIsZero(&muI)) {
      _ellipticF_3(&mu, &m1, &b, &c, realContext);
    }
    else {
      _ellipticF_4(&mu, &muI, &m1, &b, &c, realContext); // recurses here
    }
    realAdd(resi, &b, resi, realContext);
    realSubtract(res, &c, res, realContext);
  }
}

static void _ellipticF_5(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  if(realIsInfinite(psi) && !realIsZero(phi)) {
    // F(phi + i inf | m) = i K(1 - m) for 0 < phi <= pi/2, the limit of Abramowitz & Stegun §17.4.8 at phi = 0 from the right: far above the real axis the
    // integrand falls as e^-Im, so the limit does not depend on phi. phi = 0 takes §17.4.8 in _ellipticF_4, as for m < 0 the imaginary axis is a cut where F
    // is odd. ellipticF sets the sign of the imaginary part and adds the half turns as for a finite psi.
    real_t m1, k, ki;

    realSubtract(const_1, m, &m1, realContext);
    ellipticKE(&m1, &k, &ki, NULL, NULL, realContext);
    realMinus(&ki, res, realContext);
    realCopy(&k, resi);
    return;
  }
  // Abramowitz & Stegun §17.4.13
  if(realCompareAbsGreaterThan(phi, ELLIPTIC_PI_ON_4(realContext))) {
    real_t psir, psii, m1, k1, k1i, tanPhi, tanPhiI, k, ki;
    if(realIsZero(psi) && realCompareAbsLessThan(phi, ELLIPTIC_PI_ON_2(realContext)) && (!realCompareGreaterThan(m, const_1) || _ellipticCarlsonReal(phi, m, realContext))) {
      // Real phi in (pi/4, pi/2), m sin^2(phi) <= 1: Carlson RF avoids K-F cancellation.
      _ellipticF(phi, m, res, realContext);
      realSetZero(resi);
      return;
    }
    ellipticKE(m, &k, &ki, NULL, NULL, realContext);
    if(realIsNegative(psi)) {
      realChangeSign(&ki); // conjugate
    }
    TanComplex(phi, psi, &tanPhi, &tanPhiI, realContext);
    realSubtract(const_1, m, &m1, realContext);
    rcSqrt(&m1, &k1, &k1i, realContext);
    mulComplexComplex(&k1, &k1i, &tanPhi, &tanPhiI, &psir, &psii, realContext);
    divRealComplex(const_1, &psir, &psii, &psir, &psii, realContext);
    if(realIsZero(&psii)) {
      C47_WP34S_Atan(&psir, &psir, realContext);
    }
    else {
      ArctanComplex(&psir, &psii, &psir, &psii, realContext);
    }
    _ellipticF_4(&psir, &psii, m, res, resi, realContext);

    if(!realIsZero(&ki)) {
      if(realIsPositive(&ki)) {
        realSetPositiveSign(resi);
      }
      else {
        realSetNegativeSign(resi);
      }
    }
    realSubtract(&k, res, res, realContext);
    realSubtract(&ki, resi, resi, realContext);

    if(realIsPositive(psi)) {
      realSetPositiveSign(resi);
    }
    else {
      realSetNegativeSign(resi);
    }
    if(!realIsZero(&ki) && realIsNegative(&ki)) {
      realChangeSign(resi);
    }
  }
  else {
    _ellipticF_4(phi, psi, m, res, resi, realContext);
  }
}

/**
 * Sets F(phi|m), E(phi|m) or Z(phi|m) for a NaN or infinite amplitude or parameter: NaN, with a zero imaginary part when the amplitude is real. With grows set,
 * a real amplitude of +-inf and a finite m of at most 1 give +-inf, since F and E rise by 2K(m) or 2E(m) each half turn there.
 */
static void _ellipticSpecialArguments(const real_t *phi, const real_t *psi, const real_t *m, bool_t grows, real_t *res, real_t *resi) {
  if(grows && realIsInfinite(phi) && realIsZero(psi) && !realIsSpecial(m) && realCompareLessEqual(m, const_1)) {
    realCopy(phi, res);
  }
  else {
    realSetNaN(res);
  }
  if(realIsZero(psi)) {
    realSetZero(resi);
  }
  else {
    realSetNaN(resi);
  }
}

void ellipticF(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  // Abramowitz & Stegun §17.4.1, §17.4.3
  real_t phi1, phiQuotient, phiRemainder, psi1;
  bool_t   remainderNegative = false;

  // _ellipticF_5 and _ellipticF_4 hand a NaN amplitude back to ellipticF, which would repeat without end. An infinite psi with a finite phi and m takes the
  // route below, where _ellipticF_5 returns its limit.
  if(realIsSpecial(phi) || realIsNaN(psi) || realIsSpecial(m)) {
    _ellipticSpecialArguments(phi, psi, m, true, res, resi);
    return;
  }
  realCopy(phi, &phi1);
  realCopy(psi, &psi1);
  if(realIsNegative(phi)) {
    realChangeSign(&phi1);
    realChangeSign(&psi1);
  }
  realDivide(&phi1, ELLIPTIC_PI(realContext), &phiQuotient, realContext);
  realToIntegralValue(&phiQuotient, &phiQuotient, DEC_ROUND_DOWN, realContext);
  realDivideRemainder(&phi1, ELLIPTIC_PI(realContext), &phiRemainder, realContext);
  if(realCompareGreaterThan(&phiRemainder, ELLIPTIC_PI_ON_2(realContext))) {
    realAdd(&phiQuotient, const_1, &phiQuotient, realContext);
    realSubtract(ELLIPTIC_PI(realContext), &phiRemainder, &phiRemainder, realContext);
    remainderNegative = true;
  }

  if(realIsZero(phi) && realIsZero(psi)) {
    realSetZero(res);
    realSetZero(resi);
    return;
  }
  else if(realIsZero(m)) {
    realCopy(phi, res);
    realCopy(psi, resi);
    return;
  }
  else if(realCompareEqual(m, const_1)) {
    real_t p, q;
    realFMA(phi, const_1on2, ELLIPTIC_PI_ON_4(realContext), &p, realContext);
    realMultiply(psi, const_1on2, &q, realContext);
    if(realIsZero(&q)) {
      C47_WP34S_Cvt2RadSinCosTan(&p, amRadian, res, resi, &q, realContext);
      WP34S_Ln(&q, res, realContext);
      realSetZero(resi);
    }
    else {
      TanComplex(&p, &q, &p, &q, realContext);
      lnComplex(&p, &q, res, resi, realContext);
      if(realIsZero(&p)) {
        realSetZero(res);
      }
    }
    return;
  }
  else if(realIsZero(&phiQuotient)) {
    _ellipticF_5(&phiRemainder, &psi1, m, res, resi, realContext);
    if(remainderNegative) {
      realChangeSign(res);
      realChangeSign(resi);
    }
    if(realIsNegative(phi)) {
      realChangeSign(res);
      realChangeSign(resi);
    }
  }
  else {
    realAdd(&phiQuotient, &phiQuotient, &phiQuotient, realContext);
    _ellipticF_5(&phiRemainder, &psi1, m, res, resi, realContext);
    if(remainderNegative) {
      realChangeSign(res);
      realChangeSign(resi);
    }
    if(!realIsZero(psi)) {
      realSetSignFrom(&psi1, resi);
    }
    ellipticKE(m, &phi1, &psi1, NULL, NULL, realContext);
    realFMA(&phiQuotient, &phi1, res, res, realContext);
    realFMA(&phiQuotient, &psi1, resi, resi, realContext);
    if(realIsNegative(phi)) {
      realChangeSign(res);
      realChangeSign(resi);
    }
  }

  if(realCompareGreaterThan(m, const_1) && (realCompareAbsGreaterThan(phi, ELLIPTIC_PI_ON_2(realContext)) || realIsZero(psi))) {
    if(realIsPositive(phi)) {
      realSetNegativeSign(resi);
    }
    else {
      realSetPositiveSign(resi);
    }
  }
  else {
    if(realIsPositive(psi)) {
      realSetPositiveSign(resi);
    }
    else if(realIsNegative(psi)) {
      realSetNegativeSign(resi);
    }
    else if(realIsPositive(psi)) {
      realSetPositiveSign(resi);
    }
    else if(realIsNegative(psi)) {
      realSetNegativeSign(resi);
    }
  }
}

static void _ellipticE_fromZeta(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  // Compute from Jacobi Zeta
  real_t k, ki, e, ei, f, fi, z, zi;

  ellipticKE(m, &k, &ki, &e, &ei, realContext);
  ellipticF(phi, psi, m, &f, &fi, realContext);
  jacobiZeta(phi, psi, m, &z, &zi, realContext);
  divComplexComplex(&e, &ei, &k, &ki, res, resi, realContext);
  mulComplexComplex(res, resi, &f, &fi, res, resi, realContext);
  realAdd(res, &z, res, realContext);
  realAdd(resi, &zi, resi, realContext);
}

void ellipticE(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  real_t phi1, phiQuotient, phiRemainder, psi1;

  if(realIsSpecial(phi) || realIsSpecial(psi) || realIsSpecial(m)) {
    _ellipticSpecialArguments(phi, psi, m, true, res, resi);
    return;
  }
  realCopyAbs(phi, &phi1);
  realCopyAbs(psi, &psi1);
  realDivide(&phi1, ELLIPTIC_PI(realContext), &phiQuotient, realContext);
  realToIntegralValue(&phiQuotient, &phiQuotient, DEC_ROUND_DOWN, realContext);
  realDivideRemainder(&phi1, ELLIPTIC_PI(realContext), &phiRemainder, realContext);
  if(realCompareGreaterThan(&phiRemainder, ELLIPTIC_PI_ON_2(realContext))) {
    realAdd(&phiQuotient, const_1, &phiQuotient, realContext);
    realSubtract(&phiRemainder, ELLIPTIC_PI(realContext), &phiRemainder, realContext);
  }
  if(realIsNegative(phi)) {
    realChangeSign(&phi1);
    realChangeSign(&phiQuotient);
    realChangeSign(&phiRemainder);
    realChangeSign(&psi1);
  }

  if(realIsZero(m)) {
    realCopy(phi, res);
    realCopy(psi, resi);
  }
  else if(realCompareEqual(m, const_1)) {
    if(realIsZero(psi)) {
      C47_WP34S_Cvt2RadSinCosTan(&phiRemainder, amRadian, res, NULL, NULL, realContext);
      realSetZero(resi);
      realAdd(res, &phiQuotient, res, realContext);
      realAdd(res, &phiQuotient, res, realContext);
    }
    else {
      sinComplex(&phiRemainder, psi, res, resi, realContext);
      realAdd(res, &phiQuotient, res, realContext);
      realAdd(res, &phiQuotient, res, realContext);
    }
  }
  else if(realIsZero(psi) && realCompareGreaterThan(m, const_1) && (!realIsZero(&phiQuotient) || !_ellipticCarlsonReal(phi, m, realContext))) {
    // For |phi| <= pi/2 and m sin^2(phi) <= 1 E is real, and the Carlson form below returns it where E from Z leaves an imaginary part. Beyond that E is complex.
    _ellipticE_fromZeta(phi, const_0, m, res, resi, realContext);
  }
  else if(realIsZero(psi)) {
    real_t e;
    _ellipticE(&phiRemainder, m, res, realContext);
    if(!realIsZero(&phiQuotient)) {
      ellipticKE(m, NULL, NULL, &e, NULL, realContext);
      realAdd(&phiQuotient, &phiQuotient, &phiQuotient, realContext);
      realFMA(&phiQuotient, &e, res, res, realContext);
    }
    realSetZero(resi);
  }
  else if(realIsZero(phi)) {
    real_t theta, m1, a, b, c, d;

    GudermannianReal(psi, &theta, realContext);
    realSubtract(const_1, m, &m1, realContext);

    C47_WP34S_Cvt2RadSinCosTan(&theta, amRadian, &c, &d, &a, realContext);

    realMultiply(&c, &c, &c, realContext);
    realMultiply(&c, &m1, &c, realContext);
    realSubtract(const_1, &c, &c, realContext);
    rcSqrt(&c, &c, &d, realContext);
    mulComplexComplex(&a, const_0, &c, &d, &a, &b, realContext);

    ellipticF(&theta, const_0, &m1, &c, &d, realContext);
    realAdd(&a, &c, &a, realContext);
    realAdd(&b, &d, &b, realContext);
    ellipticE(&theta, const_0, &m1, &c, &d, realContext);
    realSubtract(&a, &c, &a, realContext);
    realSubtract(&b, &d, &b, realContext);

    realCopy(&a, resi);
    realCopy(&b, res);
    realChangeSign(res);
  }
  else {
    real_t *tmpVal;

    #define LAMBDA        (tmpVal)
    #define LAMBDA_I      (tmpVal + 1)
    #define MU            (tmpVal + 2)
    #define MU_I          (tmpVal + 3)
    #define B1            (tmpVal + 4)
    #define B1_I          (tmpVal + 5)
    #define B2            (tmpVal + 6)
    #define B2_I          (tmpVal + 7)
    #define B3            (tmpVal + 8)
    #define B3_I          (tmpVal + 9)
    #define SIN_LAMBDA    (tmpVal + 10)
    #define SIN_LAMBDA_I  (tmpVal + 11)
    #define SIN2_LAMBDA   (tmpVal + 12)
    #define SIN2_LAMBDA_I (tmpVal + 13)
    #define COS_LAMBDA    (tmpVal + 14)
    #define COS_LAMBDA_I  (tmpVal + 15)
    #define SIN_MU        (tmpVal + 16)
    #define SIN_MU_I      (tmpVal + 17)
    #define SIN2_MU       (tmpVal + 18)
    #define SIN2_MU_I     (tmpVal + 19)
    #define COS_MU        (tmpVal + 20)
    #define COS_MU_I      (tmpVal + 21)
    #define COS2_MU       (tmpVal + 22)
    #define COS2_MU_I     (tmpVal + 23)
    #define M1            (tmpVal + 24)

    if((tmpVal = allocC47Blocks(25 * REAL_SIZE_IN_BLOCKS(75)))) {
      bool_t           remainderNegative = realIsNegative(&phiRemainder);
      realContext_t *realContext2 = &ctxtReal75;
      realContext_t *realContext3 = &ctxtReal75;

      if(remainderNegative) {
        realChangeSign(&phiRemainder);
      }
      realSubtract(const_1, m, M1, realContext2);
      _ellipticFE_lambda_mu(&phiRemainder, &psi1, m, LAMBDA, LAMBDA_I, MU, MU_I, realContext2);
      sinComplex(LAMBDA, LAMBDA_I, SIN_LAMBDA, SIN_LAMBDA_I, realContext2);
      cosComplex(LAMBDA, LAMBDA_I, COS_LAMBDA, COS_LAMBDA_I, realContext2);
      sinComplex(MU, MU_I, SIN_MU, SIN_MU_I, realContext2);
      cosComplex(MU, MU_I, COS_MU, COS_MU_I, realContext2);
      mulComplexComplex(SIN_LAMBDA, SIN_LAMBDA_I, SIN_LAMBDA, SIN_LAMBDA_I, SIN2_LAMBDA, SIN2_LAMBDA_I, realContext2);
      mulComplexComplex(SIN_MU, SIN_MU_I, SIN_MU, SIN_MU_I, SIN2_MU, SIN2_MU_I, realContext2);
      mulComplexComplex(COS_MU, COS_MU_I, COS_MU, COS_MU_I, COS2_MU, COS2_MU_I, realContext2);

      realMultiply(m, SIN2_LAMBDA, B1, realContext2);
      realMultiply(m, SIN2_LAMBDA_I, B1_I, realContext2);
      realSubtract(const_1, B1, B2, realContext2);
      realSubtract(const_0, B1_I, B2_I, realContext2);
      sqrtComplex(B2, B2_I, B1, B1_I, realContext2);
      mulComplexComplex(SIN2_MU, SIN2_MU_I, B1, B1_I, B1, B1_I, realContext2);
      mulComplexComplex(COS_LAMBDA, COS_LAMBDA_I, B1, B1_I, B1, B1_I, realContext2);
      mulComplexComplex(SIN_LAMBDA, SIN_LAMBDA_I, B1, B1_I, B1, B1_I, realContext2);
      realMultiply(m, B1, B1, realContext2);
      realMultiply(m, B1_I, B1_I, realContext2);

      realMultiply(M1, SIN2_MU, B3, realContext2);
      realMultiply(M1, SIN2_MU_I, B3_I, realContext2);
      realSubtract(const_1, B3, B3, realContext2);
      realSubtract(const_0, B3_I, B3_I, realContext2);
      sqrtComplex(B3, B3_I, B3, B3_I, realContext2);
      mulComplexComplex(B2, B2_I, B3, B3_I, B2, B2_I, realContext2);
      mulComplexComplex(B2, B2_I, SIN_MU, SIN_MU_I, B2, B2_I, realContext2);
      mulComplexComplex(B2, B2_I, COS_MU, COS_MU_I, B2, B2_I, realContext2);

      realMultiply(m, SIN2_LAMBDA, B3, realContext2);
      realMultiply(m, SIN2_LAMBDA_I, B3_I, realContext2);
      mulComplexComplex(B3, B3_I, SIN2_MU, SIN2_MU_I, B3, B3_I, realContext2);
      realAdd(COS2_MU, B3, B3, realContext2);
      realAdd(COS2_MU_I, B3_I, B3_I, realContext2);

      realSubtract(B1, B2_I, res, realContext2);
      realAdd(B1_I, B2, resi, realContext2);
      divComplexComplex(res, resi, B3, B3_I, res, resi, realContext2);

      ellipticE(LAMBDA, LAMBDA_I, m, B1, B1_I, realContext3);
      ellipticE(MU, MU_I, M1, B2, B2_I, realContext3);
      ellipticF(MU, MU_I, M1, B3, B3_I, realContext3);

      realSubtract(res, B3_I, res, realContext);
      realAdd(resi, B3, resi, realContext);
      realAdd(res, B2_I, res, realContext);
      realSubtract(resi, B2, resi, realContext);
      realAdd(res, B1, res, realContext);
      realAdd(resi, B1_I, resi, realContext);

      if(remainderNegative) {
        realChangeSign(res);
      }

      if(realIsNegative(psi)) {
        realChangeSign(resi);
      }

      if(!realIsZero(&phiQuotient)) {
        ellipticKE(m, NULL, NULL, B1, B1_I, realContext);
        realAdd(&phiQuotient, &phiQuotient, &phiQuotient, realContext);
        realMultiply(&phiQuotient, B1, B1, realContext);
        realMultiply(&phiQuotient, B1_I, B1_I, realContext);
        realAdd(res, B1, res, realContext);
        realAdd(resi, B1_I, resi, realContext);
      }

      freeC47Blocks(tmpVal, 25 * REAL_SIZE_IN_BLOCKS(75));
    }
    else {
      displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
      realSetNaN(res);
      realSetNaN(resi);
    }

    #undef LAMBDA
    #undef LAMBDA_I
    #undef MU
    #undef MU_I
    #undef B1
    #undef B1_I
    #undef B2
    #undef B2_I
    #undef B3
    #undef B3_I
    #undef SIN_LAMBDA
    #undef SIN_LAMBDA_I
    #undef SIN2_LAMBDA
    #undef SIN2_LAMBDA_I
    #undef COS_LAMBDA
    #undef COS_LAMBDA_I
    #undef SIN_MU
    #undef SIN_MU_I
    #undef SIN2_MU
    #undef SIN2_MU_I
    #undef COS_MU
    #undef COS_MU_I
    #undef COS2_MU
    #undef COS2_MU_I
    #undef M1
  }
}

static void _jacobiZeta_Agm(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  real_t *a, *ai, *b, *bi;
  int n;

  if(realIsZero(m)) {
    realSetZero(res);
    realSetZero(resi);
    return;
  }
  if(realCompareEqual(m, const_1)) {
    real_t k, ki;
    ellipticF(phi, psi, m, &k, &ki, realContext);
    TanhComplex(&k, &ki, res, resi, realContext);
    return;
  }
  if((a = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
    if((ai = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
      if((b = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
        if((bi = allocC47Blocks(ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75)))) {
          real_t k, ki, c, ci, s, si, q;

          realSetZero(res);
          realSetZero(resi);
          realSubtract(const_1, m, &k, realContext);
          rcSqrt(&k, &k, &ki, realContext);
          n = complexAgmStep(const_1, const_0, &k, &ki, &c, &ci, a, ai, b, bi, ELLIPTIC_N, realContext);
          ellipticF(phi, psi, m, &k, &ki, realContext);
          mulComplexComplex(&k, &ki, a + n, ai + n, &k, &ki, realContext);
          for(int i = 0; i < n; ++i) {
            realAdd(&k, &k, &k, realContext);
            realAdd(&ki, &ki, &ki, realContext);
          }
          for(int i = n; i > 0; --i) {
            realCopy(&k, &q);
            mod2Pi(&q, &k, realContext);
            if(realCompareGreaterThan(&k, ELLIPTIC_PI(realContext))) {
              realSubtract(&k, ELLIPTIC_2_PI(realContext), &k, realContext); // shift k to (-pi, pi]
            }
            realSubtract(&q, &k, &q, realContext);
            realSubtract(a + i - 1, b + i - 1, &c, realContext);
            realSubtract(ai + i - 1, bi + i - 1, &ci, realContext);
            realMultiply(&c, const_1on2, &c, realContext);
            realMultiply(&ci, const_1on2, &ci, realContext);
            sinComplex(&k, &ki, &s, &si, realContext);
            mulComplexComplex(&s, &si, &c, &ci, &s, &si, realContext);
            realAdd(&s, res, res, realContext);
            realAdd(&si, resi, resi, realContext);
            divComplexComplex(&s, &si, a + i, ai + i, &s, &si, realContext);
            if(realIsZero(&si) && !realCompareAbsLessThan(const_1, &s)) {
              C47_WP34S_Asin(&s, &s, realContext);
            }
            else {
              ArcsinComplex(&s, &si, &s, &si, realContext);
            }
            realAdd(&s, &k, &s, realContext);
            realAdd(&si, &ki, &si, realContext);
            realAdd(&s, &q, &s, realContext);
            realMultiply(&s, const_1on2, &k, realContext);
            realMultiply(&si, const_1on2, &ki, realContext);
          }
          freeC47Blocks(bi, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
        }
        else {
          displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
          realSetNaN(res);
          realSetNaN(resi);
        }
        freeC47Blocks(b, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
      }
      else {
        displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
        realSetNaN(res);
        realSetNaN(resi);
      }
      freeC47Blocks(ai, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
    }
    else {
      displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
      realSetNaN(res);
      realSetNaN(resi);
    }
    freeC47Blocks(a, ELLIPTIC_N * REAL_SIZE_IN_BLOCKS(75));
  }
  else {
    displayCalcErrorMessage(ERROR_RAM_FULL, ERR_REGISTER_LINE);
    realSetNaN(res);
    realSetNaN(resi);
  }
}

static void _jacobiZeta_carlson(const real_t *phi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  // Z(phi|m) = E(phi|m) - (E(m)/K(m))*F(phi|m), for real phi, 0<=m<=1 only.
  // Uses Carlson RF/RD to avoid mutual recursion with ellipticE.
  // E(phi|m) = sin(phi)*RF(cos²phi, 1-m*sin²phi, 1) - (m/3)*sin³(phi)*RD(cos²phi, 1-m*sin²phi, 1)
  // F(phi|m) = sin(phi)*RF(cos²phi, 1-m*sin²phi, 1)
  real_t s, c, s2, c2, y, rf, rd, e_phi, f_phi, ek, em, delta, delta2, limit, root;
  if(realIsZero(m)) {
    realSetZero(res);
    realSetZero(resi);
    return;
  }
  if(realCompareEqual(m, const_1)) {
    real_t k, ki;
    ellipticF(phi, const_0, m, &k, &ki, realContext);
    TanhComplex(&k, &ki, res, resi, realContext);
    return;
  }
  if(realCompareLessThan(m, const_1e_37)) {
    C47_WP34S_Cvt2RadSinCosTan(phi, amRadian, &s, &c, NULL, realContext);
    realMultiply(m, &s, res, realContext);
    realMultiply(res, &c, res, realContext);
    realMultiply(res, const_1on2, res, realContext);
    realSetZero(resi);
    return;
  }
  realSubtract(phi, ELLIPTIC_PI_ON_2(realContext), &delta, realContext);
  realMultiply(&delta, &delta, &delta2, realContext);
  realSubtract(const_1, m, &y, realContext);
  realMultiply(&y, const_1e_37, &limit, realContext);
  if(realCompareLessThan(&delta2, &limit)) {
    ellipticKE(m, &ek, NULL, &em, NULL, realContext);
    realDivide(&em, &ek, &em, realContext);
    realSubtract(&y, &em, &em, realContext);
    realSquareRoot(&y, &root, realContext);
    realDivide(&em, &root, &em, realContext);
    realMultiply(&delta, &em, res, realContext);
    realSetZero(resi);
    return;
  }
  C47_WP34S_Cvt2RadSinCosTan(phi, amRadian, &s, &c, NULL, realContext);
  realMultiply(&s, &s, &s2, realContext);            // s2 = sin²phi
  realMultiply(&c, &c, &c2, realContext);            // c2 = cos²phi
  realFMA(m, &s2, const__1, &y, realContext);
  realChangeSign(&y);                                // y = 1 - m*sin²phi
  carlsonRF(&c2, &y, const_1, &rf, realContext);     // RF(cos²,1-m*sin²,1)
  carlsonRD(&c2, &y, const_1, &rd, realContext);     // RD(cos²,1-m*sin²,1)
  realMultiply(&s, &rf, &f_phi, realContext);        // F(phi|m) = sin*RF
  realMultiply(&s2, &s, &s2, realContext);           // sin³
  realMultiply(m, &s2, &s2, realContext);
  realDivide(&s2, const_3, &s2, realContext);         // (m/3)*sin³
  realChangeSign(&s2);                               // -(m/3)*sin³
  realFMA(&s2, &rd, &f_phi, &e_phi, realContext);    // E(phi|m) = f_phi - (m/3)*sin³*RD
  ellipticKE(m, &ek, NULL, &em, NULL, realContext);  // ek=K(m), em=E(m), real for 0<=m<=1
  realDivide(&em, &ek, &em, realContext);            // E(m)/K(m)
  realChangeSign(&em);                               // -E(m)/K(m)
  realFMA(&em, &f_phi, &e_phi, res, realContext);    // Z = e_phi - E(m)/K(m)*F(phi|m)
  realSetZero(resi);
}

static void _jacobiZeta(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  if(realCompareLessEqual(m, const_1)) {
    if(realIsZero(psi) && !realIsNegative(m)) {
      // Real phi, 0<=m<=1: use Carlson RF/RD; _jacobiZeta_Agm gives wrong results here.
      _jacobiZeta_carlson(phi, m, res, resi, realContext);
    }
    else {
      // Complex phi or negative m: AGM back-substitution handles these correctly.
      _jacobiZeta_Agm(phi, psi, m, res, resi, realContext);
    }
  }
  else {
    int n = 0;
    real_t phir, phii, ur, ui, pp;
    realCopy(phi, &phir);
    realCopy(psi, &phii);
    ellipticF(&phir, &phii, m, &ur, &ui, realContext);

    if(realCompareLessEqual(m, const_2)) {
      realCopy(const_1on4, &pp);
    }
    else {
      realDivide(const_1on2, m, &pp, realContext);
    }

    while(realCompareGreaterThan(&phir, &pp)) {
      ++n;
      realMultiply(&ur, const_1on2, &ur, realContext);
      realMultiply(&ui, const_1on2, &ui, realContext);
      jacobiComplexAm(&ur, &ui, m, &phir, &phii, realContext);
    }

    _jacobiZeta_Agm(&phir, &phii, m, res, resi, realContext);
    while(n-- > 0) {
      real_t a, b, c, d;
      realAdd(res, res, res, realContext);
      realAdd(resi, resi, resi, realContext);
      jacobiComplexSn(&ur, &ui, m, &a, &b, realContext);
      mulComplexComplex(&a, &b, &a, &b, &a, &b, realContext);
      realMultiply(&a, m, &a, realContext);
      realMultiply(&b, m, &b, realContext);
      realAdd(&ur, &ur, &ur, realContext);
      realAdd(&ui, &ui, &ui, realContext);
      jacobiComplexSn(&ur, &ui, m, &c, &d, realContext);
      mulComplexComplex(&a, &b, &c, &d, &a, &b, realContext);
      realSubtract(res, &a, res, realContext);
      realSubtract(resi, &b, resi, realContext);
    }
  }
}

void jacobiZeta(const real_t *phi, const real_t *psi, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  real_t v, vi;
  bool_t   negative = realIsNegative(phi);

  if(realIsSpecial(phi) || realIsSpecial(psi) || realIsSpecial(m)) {  // Z repeats with period pi in phi
    _ellipticSpecialArguments(phi, psi, m, false, res, resi);
    return;
  }
  if(realIsZero(m)) {
    realSetZero(res);
    realSetZero(resi);
    return;
  }

  realCopy(phi, &v);
  realCopy(psi, &vi);
  if(negative) {
    realChangeSign(&v);
    realChangeSign(&vi);
  }
  realSetNaN(res);
  realSetNaN(resi);

  WP34S_Mod(&v, ELLIPTIC_PI(realContext), &v, realContext);
  if(realCompareGreaterThan(&v, ELLIPTIC_PI_ON_2(realContext))) {
    realSubtract(ELLIPTIC_PI(realContext), &v, &v, realContext);
    realChangeSign(&vi);
    negative = !negative;
  }
  if(realIsZero(&vi)) {
    _jacobiZeta(&v, &vi, m, res, resi, realContext);
  }
  else {
    real_t a, b, c, d;
    ellipticKE(m, &a, &b, &c, &d, realContext);
    divComplexComplex(&c, &d, &a, &b, &a, &b, realContext);
    ellipticF(&v, &vi, m, &c, &d, realContext);
    mulComplexComplex(&a, &b, &c, &d, &a, &b, realContext);
    ellipticE(&v, &vi, m, &c, &d, realContext);
    realSubtract(&c, &a, res, realContext);
    realSubtract(&d, &b, resi, realContext);
  }

  if(negative) {
    realChangeSign(res);
    realChangeSign(resi);
  }
}

/**
 * Calculates the Cauchy principal value of complete Pi(n,m) for n greater than one.
 */
static void ellipticPiPrincipalValue(const real_t *n, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  real_t nn, m1, p, rj;

  realDivide(m, n, &nn, realContext);
  realSubtract(const_1, m, &m1, realContext);
  realSubtract(const_1, &nn, &p, realContext);
  carlsonRJ(const_0, &m1, const_1, &p, &rj, realContext);
  realMultiply(&nn, &rj, res, realContext);
  realDivide(res, const_3, res, realContext);
  realChangeSign(res);
  realSetZero(resi);
}

/**
 * Calculates complete Pi(n,m) directly from Carlson RF and RJ for n less than one.
 */
static void ellipticPiCarlson(const real_t *n, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  real_t m1, p, rf, rj, a;

  realSubtract(const_1, m, &m1, realContext);
  realSubtract(const_1, n, &p, realContext);
  carlsonRF(const_0, &m1, const_1, &rf, realContext);
  carlsonRJ(const_0, &m1, const_1, &p, &rj, realContext);
  realMultiply(n, &rj, &a, realContext);
  realDivide(&a, const_3, &a, realContext);
  realAdd(&rf, &a, res, realContext);
  realSetZero(resi);
}

/**
 * Calculates complete Pi(n,m) after mapping n less than -1 into the bounded interval (-1,0).
 */
static void ellipticPiNegative(const real_t *n, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  real_t q, m1, p, rj, h, a, b;

  realDivide(m, n, &q, realContext);
  realSubtract(const_1, m, &m1, realContext);
  realSubtract(const_1, &q, &p, realContext);
  carlsonRJ(const_0, &m1, const_1, &p, &rj, realContext);
  realMultiply(&q, &rj, res, realContext);
  realDivide(res, const_3, res, realContext);
  realChangeSign(res);

  realSubtract(const_1, n, &a, realContext);
  realSubtract(n, m, &b, realContext);
  realMultiply(n, &b, &h, realContext);
  realMultiply(&h, &a, &h, realContext);
  realSquareRoot(&h, &h, realContext);
  realMultiply(n, ELLIPTIC_PI_ON_2(realContext), &a, realContext);
  realDivide(&a, &h, &a, realContext);
  realSubtract(res, &a, res, realContext);
  realSetZero(resi);
}

void ellipticPi(const real_t *n, const real_t *m, real_t *res, real_t *resi, realContext_t *realContext) {
  if(realIsNaN(n) || realIsNaN(m)) {
    realSetNaN(res);
    realSetZero(resi);
  }
  else if(realIsZero(n)) {
    ellipticKE(m, res, resi, NULL, NULL, realContext);
  }
  else if(realIsZero(m)) {
    // Abramowitz & Stegun §17.7.20
    if(realCompareLessThan(n, const_1)) {
      //      lim       (Arctan(sqrt(1-n) tan(phi)) / sqrt(1-n))
      //  phi->(pi/2)-0
      // fixed correct formula  correct formula (A&S §17.7.20) is: π / (2√(1−n))
      realSubtract(const_1, n, res, realContext);
      rcSqrt(res, res, resi, realContext);
      divComplexComplex(ELLIPTIC_PI_ON_2(realContext), const_0, res, resi, res, resi, realContext);
    }
    else if(realCompareGreaterThan(n, const_1)) {
      //      lim       (Arctanh(sqrt(n-1) tan(phi)) / sqrt(n-1))
      //  phi->(pi/2)-0                                          = -(pi/2) i / sqrt(n-1)
      realSubtract(n, const_1, res, realContext);
      rcSqrt(res, res, resi, realContext);
      divComplexComplex(const_0, const_1, res, resi, res, resi, realContext);
      realMultiply(ELLIPTIC_PI_ON_2(realContext), res, res, realContext);
      realMultiply(ELLIPTIC_PI_ON_2(realContext), resi, resi, realContext);
      realChangeSign(res);
      realChangeSign(resi);
    }
    else { // n = 1
      realSetNaN(res);
      realSetZero(resi); // unsigned infinity
    }
  }
  else if(realCompareEqual(m, const_1)) {
    if(realCompareLessThan(n, const_1)) {
      realSetPlusInfinity(res);
      realSetZero(resi);
    }
    else if(realCompareGreaterThan(n, const_1)) {
      realSetMinusInfinity(res);
      realSetZero(resi);
    }
    else { // n = 1
      realSetNaN(res);
      realSetZero(resi); // unsigned infinity
    }
  }
  else if(realCompareGreaterThan(n, const_1)) {
    ellipticPiPrincipalValue(n, m, res, resi, realContext);
  }
  else if(realIsInfinite(n)) {
    realSetZero(res);
    realSetZero(resi);
  }
  else if(realCompareLessThan(n, const__1)) {
    ellipticPiNegative(n, m, res, resi, realContext);
  }
  else {
    ellipticPiCarlson(n, m, res, resi, realContext);
  }
}

void fnJacobiSn(uint16_t unusedButMandatoryParameter) {
  bool_t realInput;
  real_t m, uReal, uImag;
  real_t rReal, rImag;

  if(!jacobi_check_inputs(&m, &uReal, &uImag, &realInput)) {
    return;
  }

  if(realInput) {
    jacobiElliptic(&uReal, &m, NULL, &rReal, NULL, NULL, &ctxtReal75);
    convertRealToResultRegister(&rReal, REGISTER_X, amNone);
  }
  else {
    jacobiComplexSn(&uReal, &uImag, &m, &rReal, &rImag, &ctxtReal75);
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

void fnJacobiCn(uint16_t unusedButMandatoryParameter) {
  bool_t realInput;
  real_t m, uReal, uImag;
  real_t rReal, rImag;

  if(!jacobi_check_inputs(&m, &uReal, &uImag, &realInput)) {
    return;
  }

  if(realInput) {
    jacobiElliptic(&uReal, &m, NULL, NULL, &rReal, NULL, &ctxtReal75);
    convertRealToResultRegister(&rReal, REGISTER_X, amNone);
  }
  else {
    jacobiComplexCn(&uReal, &uImag, &m, &rReal, &rImag, &ctxtReal75);
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

void fnJacobiDn(uint16_t unusedButMandatoryParameter) {
  bool_t realInput;
  real_t m, uReal, uImag;
  real_t rReal, rImag;

  if(!jacobi_check_inputs(&m, &uReal, &uImag, &realInput)) {
    return;
  }

  if(realInput) {
    jacobiElliptic(&uReal, &m, NULL, NULL, NULL, &rReal, &ctxtReal75);
    convertRealToResultRegister(&rReal, REGISTER_X, amNone);
  }
  else {
    jacobiComplexDn(&uReal, &uImag, &m, &rReal, &rImag, &ctxtReal75);
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

void fnJacobiAmplitude(uint16_t unusedButMandatoryParameter) {
  bool_t realInput;
  real_t m, uReal, uImag;
  real_t rReal, rImag;

  if(!jacobi_check_inputs(&m, &uReal, &uImag, &realInput)) {
    return;
  }

  if(realInput) {
    jacobiElliptic(&uReal, &m, &rReal, NULL, NULL, NULL, &ctxtReal75);
    convertAngleFromTo(&rReal, amRadian, currentAngularMode, &ctxtReal39);
    convertRealToResultRegister(&rReal, REGISTER_X, currentAngularMode);
  }
  else {
    jacobiComplexAm(&uReal, &uImag, &m, &rReal, &rImag, &ctxtReal75);
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

void fnEllipticK(uint16_t unusedButMandatoryParameter) {
  real_t m, a, b;

  if(!saveLastX()) {
    return;
  }

  if(!getRegisterAsReal(REGISTER_X, &m)) {
    return;
  }

  if(realCompareLessEqual(&m, const_1)) {
    ellipticKE(&m, &b, NULL, NULL, NULL, &ctxtReal39);
    convertRealToResultRegister(&b, REGISTER_X, amNone);
  }
  else if(getFlag(FLAG_CPXRES)) {
    ellipticKE(&m, &a, &b, NULL, NULL, &ctxtReal39);
    convertComplexToResultRegister(&a, &b, REGISTER_X);
  }
  else {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      sprintf(errorMessage, "Cannot calculate K(m) for m > 1 if CPXRES is not set");
      moreInfoOnError("In function fnEllipticK:", errorMessage, NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
  }

  adjustResult(REGISTER_X, false, true, REGISTER_X, -1, -1);
}

void fnEllipticE(uint16_t unusedButMandatoryParameter) {
  real_t m, a, b;

  if(!saveLastX()) {
    return;
  }

  if(!getRegisterAsReal(REGISTER_X, &m)) {
    return;
  }

  if(realCompareLessEqual(&m, const_1)) {
    ellipticKE(&m, NULL, NULL, &b, NULL, &ctxtReal39);
    convertRealToResultRegister(&b, REGISTER_X, amNone);
  }
  else if(getFlag(FLAG_CPXRES)) {
    ellipticKE(&m, NULL, NULL, &a, &b, &ctxtReal75);
    convertComplexToResultRegister(&a, &b, REGISTER_X);
  }
  else {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      sprintf(errorMessage, "Cannot calculate K(m) for m > 1 if CPXRES is not set");
      moreInfoOnError("In function fnEllipticE:", errorMessage, NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
  }

  adjustResult(REGISTER_X, false, true, REGISTER_X, -1, -1);
}

void fnEllipticPi(uint16_t unusedButMandatoryParameter) {
  real_t m, ur, ui, rr, ri;
  bool_t realInput;

  if(!jacobi_check_inputs(&m, &ur, &ui, &realInput)) {
    return;
  }

  if(realIsNegative(&m) || realCompareGreaterEqual(&m, const_1)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      sprintf(errorMessage, "m is out of range (must in 0 ≤ m < 1)");
      moreInfoOnError("In function fnEllipticPi:", errorMessage, NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
  }
  else if(realInput) {
    ellipticPi(&ur, &m, &rr, &ri, &ctxtReal39);
    if(realIsZero(&ri)) {
      convertRealToResultRegister(&rr, REGISTER_X, amNone);
    }
    else if(getFlag(FLAG_CPXRES)) {
      convertComplexToResultRegister(&rr, &ri, REGISTER_X);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        sprintf(errorMessage, "Π(n|m) cannot return complex result without CPXRES set");
        moreInfoOnError("In function fnEllipticPi:", errorMessage, NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    }
  }
  else {
    displayCalcErrorMessage(ERROR_INVALID_DATA_TYPE_FOR_OP, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      sprintf(errorMessage, "cannot calculate elliptic integral with %s in X", getRegisterDataTypeName(REGISTER_X, true, false));
      moreInfoOnError("In function fnEllipticPi:", errorMessage, NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

void fnEllipticFphi(uint16_t unusedButMandatoryParameter) {
  bool_t realInput;
  real_t m, uReal, uImag;
  real_t rReal, rImag;

  if(!jacobi_check_inputs_phi(&m, &uReal, &uImag, &realInput)) {
    return;
  }

  realContext_t *realContext = realInput && realCompareLessEqual(&m, const_1) ? &ctxtReal39 : &ctxtReal75;
  ellipticF(&uReal, &uImag, &m, &rReal, &rImag, realContext);
  if(realInput) {
    if(realIsZero(&rImag)) {
      convertRealToResultRegister(&rReal, REGISTER_X, amNone);
    }
    else if(getFlag(FLAG_CPXRES)) {
      convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        sprintf(errorMessage, "F(φ|m) cannot return complex result without CPXRES set");
        moreInfoOnError("In function fnEllipticFphi:", errorMessage, NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    }
  }
  else {
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

void fnEllipticEphi(uint16_t unusedButMandatoryParameter) {
  bool_t realInput;
  real_t m, uReal, uImag;
  real_t rReal, rImag;

  if(!jacobi_check_inputs_phi(&m, &uReal, &uImag, &realInput)) {
    return;
  }

  realContext_t *realContext = realInput && realCompareLessEqual(&m, const_1) ? &ctxtReal39 : &ctxtReal75;
  ellipticE(&uReal, &uImag, &m, &rReal, &rImag, realContext);
  if(realInput) {
    if(realIsZero(&rImag)) {
      convertRealToResultRegister(&rReal, REGISTER_X, amNone);
    }
    else if(getFlag(FLAG_CPXRES)) {
      convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        sprintf(errorMessage, "E(φ|m) cannot return complex result without CPXRES set");
        moreInfoOnError("In function fnEllipticEphi:", errorMessage, NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    }
  }
  else {
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

void fnJacobiZeta(uint16_t unusedButMandatoryParameter) {
  bool_t realInput;
  real_t m, uReal, uImag;
  real_t rReal, rImag;

  if(!jacobi_check_inputs_phi(&m, &uReal, &uImag, &realInput)) {
    return;
  }

  jacobiZeta(&uReal, &uImag, &m, &rReal, &rImag, &ctxtReal75);
  if(realInput) {
    if(realIsZero(&rImag)) {
      convertRealToResultRegister(&rReal, REGISTER_X, amNone);
    }
    else if(getFlag(FLAG_CPXRES)) {
      convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        sprintf(errorMessage, "Ζ(φ|m) cannot return complex result without CPXRES set");
        moreInfoOnError("In function fnJacobiZeta:", errorMessage, NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    }
  }
  else {
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
  }

  adjustResult(REGISTER_X, true, true, REGISTER_X, -1, -1);
}

#else //OPTION_ELLIPTIC
  void fnEllipse(uint16_t unusedButMandatoryParameter) {;}
  void fnKtoM(uint16_t unusedButMandatoryParameter) {;}
  void fnMtoK(uint16_t unusedButMandatoryParameter) {;}
  void fnMtoTheta(uint16_t unusedButMandatoryParameter) {;}
  void fnThetatoM(uint16_t unusedButMandatoryParameter) {;}
  void fnJacobiSn(uint16_t unusedButMandatoryParameter) {;}
  void fnJacobiCn(uint16_t unusedButMandatoryParameter) {;}
  void fnJacobiDn(uint16_t unusedButMandatoryParameter) {;}
  void fnJacobiAmplitude(uint16_t unusedButMandatoryParameter) {;}
  void fnEllipticK(uint16_t unusedButMandatoryParameter) {;}
  void fnEllipticE(uint16_t unusedButMandatoryParameter) {;}
  void fnEllipticPi(uint16_t unusedButMandatoryParameter) {;}
  void fnEllipticFphi(uint16_t unusedButMandatoryParameter) {;}
  void fnEllipticEphi(uint16_t unusedButMandatoryParameter) {;}
  void fnJacobiZeta(uint16_t unusedButMandatoryParameter) {;}
#endif //OPTION_ELLIPTIC
