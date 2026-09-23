// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arctan.c
 ***********************************************/

#include "c47.h"

static void arctanReal(void) {
  real_t x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsInfinite(&x)) {
    if(getSystemFlag(FLAG_SPCRES)) {
      if(realIsNegative(&x)) {
        realMinus(const_90, &x, &ctxtReal39);
      }
      else {
        realCopy(const_90, &x);
      }
      convertAngleFromTo(&x, amDegree, currentAngularMode, &ctxtReal39);
  }
  else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function arctanReal:", "X = " STD_PLUS_MINUS STD_INFINITY, NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else {
    C47_WP34S_Atan(&x, &x, &ctxtReal39);
    convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
  }
  convertRealToResultRegister(&x, REGISTER_X, currentAngularMode);
}



static void arctanCplx(void) {
  cplx_t x, r;

  if(!getRegisterAsComplex(REGISTER_X, &x)) {
    return;
  }

  ArctanComplex(&x, &r, &ctxtReal39);

  convertComplexToResultRegister(&r, REGISTER_X);
}

uint8_t ArctanComplex(cplx_t *x, cplx_t *r, realContext_t *realContext) {
  real_t numer, denom;
  cplx_t w;

  realCopy(&x->Real, &w.Real);
  realCopy(&x->Imag, &w.Imag);

  // arctan(z) = i/2 . ln((1 - iz) / (1 + iz))

  // calculate (1 - iz) / (1 + iz)  with z = a + bi

  // 1 - (a + bi)i      1 - (a² + b²)             - 2a
  // -------------  =  ----------------  +  ---------------- i
  // 1 + (a + bi)i     a² + b² - 2b + 1     a² + b² - 2b + 1

  realMultiply(&w.Real, &w.Real, &denom, realContext);         // denom = a²
  realFMA(&w.Imag, &w.Imag, &denom, &denom, realContext);   // denom = a² + b²
  realSubtract(const_1, &denom, &numer, realContext);         // numer = 1 - (a² + b²)
  realChangeSign(&w.Imag);                                              // b = -b
  realFMA(&w.Imag, const_2, &denom, &denom, realContext);     // denom = a² + b² - 2b
  realAdd(&denom, const_1, &denom, realContext);             // denom = a² + b² - 2b + 1
  realMultiply(&w.Real, const_2, &w.Imag, realContext);      // imag part = 2a
  realChangeSign(&w.Imag);                                             // imag part = -2a
  realDivide(&numer, &denom, &w.Real, realContext);  // real part = numer / denom
  realDivide(&w.Imag, &denom, &w.Imag, realContext);  // imag part = -2a / denom

  // calculate ln((1 - iz) / (1 + iz))
  realRectangularToPolar(&w, &w.Mag, &w.Arg, realContext);
  WP34S_Ln(&w.Mag, &w.Real, realContext);

  // arctan(z) = i/2 . ln((1 - iz) / (1 + iz))
  realMultiply(&w.Real, const_1on2, &w.Real, realContext);
  realMultiply(&w.Imag, const_1on2, &w.Imag, realContext);
  realChangeSign(&w.Imag);

  realCopy(&w.Imag, &r->Real);
  realCopy(&w.Real, &r->Imag);

  return ERROR_NONE;
}



/********************************************//**
 * \brief regX ==> regL and arctan(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnArctan(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&arctanReal, &arctanCplx);
}
