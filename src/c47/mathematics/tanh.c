// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file tanh.c
 ***********************************************/

#include "c47.h"

static void tanhReal(void) {
  real_t x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsInfinite(&x) && !getSystemFlag(FLAG_SPCRES)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function tanhReal:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input of tanh when flag SPCRES is not set", NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    return;
  }

  WP34S_Tanh(&x, &x, &ctxtReal39);
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



static void tanhCplx(void) {
  cplx_t x;
  cplx_t r;

  if(!getRegisterAsComplex(REGISTER_X, CPLX(x))) {
    return;
  }

  TanhComplex(&x, &r, &ctxtReal39);

  convertComplexToResultRegister(CPLX(r), REGISTER_X);
}


uint8_t TanhComplex(const cplx_t *x, cplx_t *r, realContext_t *realContext) {
  // tanh(a + i b) = (tanh(a) + i tan(b)) / (1 + i tanh(a) tan(b))

  real_t sina, cosa;
  cplx_t denom;

  if(realIsZero(&x->Imag)) {
    WP34S_Tanh(&x->Real, &r->Real, &ctxtReal39);
    realSetZero(&r->Imag);
  }
  else {
    WP34S_Tanh(&x->Real, &r->Real, &ctxtReal39);
    C47_WP34S_Cvt2RadSinCosTan(&x->Imag, amRadian, &sina, &cosa, &r->Imag, &ctxtReal39);

    realSetOne(&denom.Real);
    realMultiply(&r->Real, &r->Imag, &denom.Imag, &ctxtReal39);

    divComplexComplex(r, &denom, r, &ctxtReal39);
  }

  return ERROR_NONE;
}



/********************************************//**
 * \brief regX ==> regL and tanh(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnTanh(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&tanhReal, &tanhCplx);
}
