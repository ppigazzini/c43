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

  if(!realIsZero(&x) && !realIsSpecial(&x) && realGetExponent(&x) < -18) {   // tanh x = x - x³/3 to 72 digits, below |x| by less than half a unit at 34 digits
    WP34S_TinyOddSeries(&x, const_3, false, &x, &ctxtReal75);
  }
  else {
    WP34S_Tanh(&x, &x, &ctxtReal39);
  }
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



static void tanhCplx(void) {
  real_t xReal, xImag;
  real_t rReal, rImag;

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag)) {
    return;
  }

  TanhComplex(&xReal, &xImag, &rReal, &rImag, &ctxtReal39);

  convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
}


uint8_t TanhComplex(const real_t *xReal, const real_t *xImag, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  real_t negImag, tanReal, tanImag;

  if(realIsNaN(xReal) && realIsZero(xImag)) {
    realCopy(xImag, rImag);
    realSetNaN(rReal);
    return ERROR_NONE;
  }

  if(realIsInfinite(xReal) && realIsSpecial(xImag)) {
    const bool_t negative = realIsNegative(xReal);

    realCopy(const_1, rReal);
    if(negative) {
      realSetNegativeSign(rReal);
    }
    realSetZero(rImag);
    return ERROR_NONE;
  }

  // tanh(z) = -i tan(iz), with iz = -Im(z) + i Re(z).
  realCopy(xImag, &negImag);
  realChangeSign(&negImag);
  TanComplex(&negImag, xReal, &tanReal, &tanImag, realContext);

  realCopy(&tanImag, rReal);
  realCopy(&tanReal, rImag);
  realChangeSign(rImag);
  // TanComplex returns +0 as the real part of tan(-0 + iy), where tanh(x +- i0) is tanh(x) +- i0, so a zero Im(z) gives the sign of Im(tanh(z)) directly.
  if(realIsZero(&negImag)) {
    realCopy(&negImag, rImag);
    realChangeSign(rImag);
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
