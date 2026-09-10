// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file expMOne.c
 ***********************************************/
// Coded by JM, based on exp.c

#include "c47.h"

void expM1Complex(const real_t *real, const real_t *imag, real_t *resReal, real_t *resImag, realContext_t *realContext) {
  REAL_T_PTR(z2Real, 75);
  REAL_T_PTR(z2Imag, 75);
  REAL_T_PTR(eReal,  75);
  REAL_T_PTR(eImag,  75);

  if(realIsZero(imag)) {
    if(realIsInfinite(real) && realIsNegative(real)) {
      realSetNegativeOne(resReal);
      realSetZero(resImag);
      return;
    }
    realExpM1(real, resReal, realContext);
    realSetZero(resImag);
    return;
  }

  if(realIsNaN(real) || realIsSpecial(imag)) {
    realSetNaN(resReal);
    realSetNaN(resImag);
    return;
  }

  /* The split identity below has factors that approach zero and infinity for
   * a large negative real part. Direct subtraction is well-conditioned for
   * real <= -0.1 and avoids multiplying those factors.
   */
  if(realIsInfinite(real) || (realIsNegative(real) && !realCompareAbsLessThan(real, const_1on10))) {
    expComplex(real, imag, resReal, resImag, realContext);
    realSubtract(resReal, const_1, resReal, realContext);
    return;
  }

  /* Complex (e^z)-1.
   *
   * With a bit of algebra it can be shown that:
   *  e^z - 1 = -exp(z/2) * 2*i*sin(i*z/2)
   * which avoids direct subtraction near the zeros of e^z - 1.
   *
   * The negation and multiplication by i are simplified to negates and swaps.
   */
  realMultiply(real, const_1on2, z2Real, realContext);
  realMultiply(imag, const_1on2, z2Imag, realContext);
  expComplex(z2Real, z2Imag, eReal, eImag, realContext);
  realChangeSign(eReal);
  realAdd(eReal, eReal, eReal, realContext);
  realAdd(eImag, eImag, eImag, realContext);
  /* sin(i * z/2) */
  realChangeSign(z2Imag);
  sinComplex(z2Imag, z2Real, z2Real, z2Imag, realContext);
  mulComplexComplex(z2Real, z2Imag, eImag, eReal, resReal, resImag, realContext);
}

void realExpM1(const real_t *x, real_t *res, realContext_t *realContext)
{
  WP34S_ExpM1(x, res, realContext);
}

static void expM1Real(void) {
  real_t x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsInfinite(&x) && !getSystemFlag(FLAG_SPCRES)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function expM1Real:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input of exp when flag SPCRES is not set", NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    return;
  }

  realExpM1(&x, &x, &ctxtReal39);
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



static void expM1Cplx(void) {
  real_t zReal, zImag;
  realContext_t *realContext = &ctxtReal75;

  if(!getRegisterAsComplex(REGISTER_X, &zReal, &zImag)) {
    return;
  }

  if(realIsInfinite(&zReal) || (realIsNegative(&zReal) && !realCompareAbsLessThan(&zReal, const_1on10))) {
    realContext = &ctxtReal39;
  }
  expM1Complex(&zReal, &zImag, &zReal, &zImag, realContext);
  convertComplexToResultRegister(&zReal, &zImag, REGISTER_X);
}


/********************************************//**
 * \brief regX ==> regL and expM1(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnExpM1(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&expM1Real, &expM1Cplx);
}
