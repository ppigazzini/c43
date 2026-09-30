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
  else if(currentAngularMode == amRadian && !realIsZero(&x) && realGetExponent(&x) < -18) {   // arctan x = x - x³/3 to 72 digits, below |x| by less than half a unit at 34 digits
    WP34S_TinyOddSeries(&x, const_3, false, &x, &ctxtReal75);
  }
  else if(currentAngularMode != amRadian && realCompareAbsGreaterThan(&x, const_1)) {   // ±90° less arctan(1/x): the right angle is exact outside radians
    real_t rightAngle;

    realCopy(const_90, &rightAngle);
    if(realIsNegative(&x)) {
      realSetNegativeSign(&rightAngle);
    }
    convertAngleFromTo(&rightAngle, amDegree, currentAngularMode, &ctxtReal39);
    realDivide(const_1, &x, &x, &ctxtReal39);
    C47_WP34S_Atan(&x, &x, &ctxtReal39);
    convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
    realSubtract(&rightAngle, &x, &x, &ctxtReal39);
  }
  else {
    C47_WP34S_Atan(&x, &x, &ctxtReal39);
    convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
  }
  convertRealToResultRegister(&x, REGISTER_X, currentAngularMode);
}



static void arctanCplx(void) {
  real_t xReal, xImag, rReal, rImag;

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag)) {
    return;
  }

  ArctanComplex(&xReal, &xImag, &rReal, &rImag, &ctxtReal39);

  convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
}

uint8_t ArctanComplex(real_t *xReal, real_t *xImag, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  real_t a, aSquared, b, denominator, numerator;

  realCopy(xReal, &a);
  realCopy(xImag, &b);

  if(realIsNaN(&a) || realIsNaN(&b)) {
    realSetNaN(rReal);
    realSetNaN(rImag);
    return ERROR_NONE;
  }

  if(realIsInfinite(&a) || realIsInfinite(&b)) {
    C47_WP34S_Atan2(const_1, const_0, rReal, realContext);
    if(realIsNegative(&a)) {
      realSetNegativeSign(rReal);
    }
    realSetZero(rImag);
    if(realIsNegative(&b)) {
      realSetNegativeSign(rImag);
    }
    return ERROR_NONE;
  }

  // Re(atan(a+bi)) = atan2(2a, (1-b)(1+b)-a²)/2.
  realSubtract(const_1, &b, &denominator, realContext);
  realAdd(const_1, &b, &numerator, realContext);
  realMultiply(&denominator, &numerator, &denominator, realContext);
  realMinus(&a, &numerator, realContext);
  realFMA(&numerator, &a, &denominator, &denominator, realContext);
  realMultiply(&a, const_2, &numerator, realContext);
  C47_WP34S_Atan2(&numerator, &denominator, rReal, realContext);
  realMultiply(rReal, const_1on2, rReal, realContext);

  // Use a positive ln1p argument on either side of the real axis:
  // Im(atan(a+bi)) = sign(b)/4 * ln(1 + 4|b|/(a²+(|b|-1)²)).
  realMultiply(&a, &a, &aSquared, realContext);
  if(realIsNegative(&b)) {
    realAdd(&b, const_1, &denominator, realContext);
    realMultiply(&b, const__4, &numerator, realContext);
  } else {
    realSubtract(&b, const_1, &denominator, realContext);
    realMultiply(&b, const_4, &numerator, realContext);
  }
  realFMA(&denominator, &denominator, &aSquared, &denominator, realContext);
  realDivide(&numerator, &denominator, &numerator, realContext);
  WP34S_Ln1P(&numerator, rImag, realContext);
  realMultiply(rImag, const_1on2, rImag, realContext);
  realMultiply(rImag, const_1on2, rImag, realContext);
  if(realIsNegative(&b)) {
    realSetNegativeSign(rImag);
  }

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
