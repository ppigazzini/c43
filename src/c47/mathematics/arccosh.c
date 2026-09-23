// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arccosh.c
 ***********************************************/

#include "c47.h"

static void arccoshCplx(void) {
  cplx_t w;
  cplx_t x;

  if(!getRegisterAsComplex(REGISTER_X, &x)) {
    return;
  }

  // arccosh(z) = ln(z + sqrt(z² - 1))
  // calculate z²   real part
  realMultiply(&x.Imag, &x.Imag, &w.Real, &ctxtReal39);
  realChangeSign(&w.Real);
  realFMA(&x.Real, &x.Real, &w.Real, &w.Real, &ctxtReal39);

  // calculate z²   imaginary part
  realMultiply(&x.Real, &x.Imag, &w.Imag, &ctxtReal39);
  realMultiply(&w.Imag, const_2, &w.Imag, &ctxtReal39);

  // calculate z² - 1
  realSubtract(&w.Real, const_1, &w.Real, &ctxtReal39);

  // calculate sqrt(z² - 1)
  realRectangularToPolar(&w, &w.Mag, &w.Arg, &ctxtReal39);
  realSquareRoot(&w.Mag, &w.Mag, &ctxtReal39);
  realMultiply(&w.Arg, const_1on2, &w.Arg, &ctxtReal39);
  realPolarToRectangular(&w.Mag, &w.Arg, &w, &ctxtReal39);

  // calculate z + sqrt(z² - 1)
  realAdd(&x.Real, &w.Real, &w.Real, &ctxtReal39);
  realAdd(&x.Imag, &w.Imag, &w.Imag, &ctxtReal39);

  // calculate ln(z + sqtr(z² - 1))
  realRectangularToPolar(&w, &x.Mag, &x.Arg, &ctxtReal39);
  WP34S_Ln(&x.Mag, &x.Real, &ctxtReal39);

  convertComplexToResultRegister(&x, REGISTER_X);
}


static void arccoshReal(void) {
  real_t x;
  const real_t *r = &x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realCompareLessThan(&x, const_1)) {
    if(getFlag(FLAG_CPXRES)) {
      arccoshCplx();
      return;
    }
    if(getSystemFlag(FLAG_SPCRES)) {
      r = const_NaN;
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function arccoshReal:", "X < 1", "and CPXRES is not set!", NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else {
    realArcosh(&x, &x, &ctxtReal75);
  }

  convertRealToResultRegister(r, REGISTER_X, amNone);
}



void realArcosh(const real_t *x, real_t *res, realContext_t *realContext) {
  real_t xSquared;

  // arccosh(x) = ln(x + sqrt(x² - 1))
  realMultiply(x, x, &xSquared, realContext);
  realSubtract(&xSquared, const_1, &xSquared, realContext);
  realSquareRoot(&xSquared, &xSquared, realContext);
  realAdd(&xSquared, x, res, realContext);
  WP34S_Ln(res, res, realContext);
}



/********************************************//**
 * \brief regX ==> regL and arccosh(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnArccosh(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&arccoshReal, &arccoshCplx);
}
