// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arcsin.c
 ***********************************************/

#include "c47.h"

static void arcsinCplx(void) {
  cplx_t x, r;

  if(!getRegisterAsComplex(REGISTER_X, CPLX(x))) {
    return;
  }

  ArcsinComplex(&x, &r, &ctxtReal39);

  convertComplexToResultRegister(CPLX(r), REGISTER_X);
}

static void arcsinReal(void) {
  real_t x;
  const real_t *r = &x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realCompareAbsGreaterThan(&x, const_1)) {
    if(getFlag(FLAG_CPXRES)) {
      arcsinCplx();
      return;
    }
    else if(getSystemFlag(FLAG_SPCRES)) {
      r = const_NaN;
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function arcsinReal:", "|X| > 1", "and CPXRES is not set!", NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else {
    C47_WP34S_Asin(&x, &x, &ctxtReal39);
    convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
  }
  reallocateRegister(REGISTER_X, dtReal34, 0, currentAngularMode);
  convertRealToResultRegister(r, REGISTER_X, currentAngularMode);
}


uint8_t ArcsinComplex(const cplx_t *x, cplx_t *r, realContext_t *realContext) {
  cplx_t a;

  // arcsin(z) = -i.ln(iz + sqrt(1 - z²))
  // calculate sqrt(1 - z²)
  mulComplexi(x, &a);
  sqrt1Px2Complex(&a, r, realContext);

  // calculate iz + sqrt(1 - z²)
  addComplex(r, &a, r, realContext);

  // calculate ln(iz + sqrt(1 - z²))
  lnComplex(r, &a, realContext);

  // calculate = -i.ln(iz + sqrt(1 - z²))
  chsComplex(&a);
  mulComplexi(&a, r);

  return ERROR_NONE;
}


/********************************************//**
 * \brief regX ==> regL and arcsin(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnArcsin(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&arcsinReal, &arcsinCplx);

}
