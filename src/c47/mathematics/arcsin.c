// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arcsin.c
 ***********************************************/

#include "c47.h"

static void arcsinCplx(void) {
  real_t xReal, xImag, rReal, rImag;

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag)) {
    return;
  }

  ArcsinComplex(&xReal, &xImag, &rReal, &rImag, &ctxtReal39);

  convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
}

static void arcsinReal(void) {
  real_t x, y, rImag;
  const real_t *r = &x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realCompareAbsGreaterThan(&x, const_1)) {
    if(getFlag(FLAG_CPXRES)) {
      realSetZero(&y);
      if(!realIsNegative(&x)) {
        realSetNegativeSign(&y);
      }
      ArcsinComplex(&x, &y, &x, &rImag, &ctxtReal39);
      convertComplexToResultRegister(&x, &rImag, REGISTER_X);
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
  else if(currentAngularMode == amRadian && !realIsZero(&x) && realGetExponent(&x) < -18) {   // arcsin x = x + x³/6 to 72 digits, above |x| by less than half a unit at 34 digits
    WP34S_TinyOddSeries(&x, const_6, true, &x, &ctxtReal75);
  }
  else {
    C47_WP34S_Asin(&x, &x, &ctxtReal39);
    convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
  }
  reallocateRegister(REGISTER_X, dtReal34, 0, currentAngularMode);
  convertRealToResultRegister(r, REGISTER_X, currentAngularMode);
}


/********************************************//**
 * \brief calculate principal arcsin or arccos components
 *
 * \param[in] xReal real component
 * \param[in] xImag imaginary component
 * \param[out] rReal real result component
 * \param[out] rImag imaginary result component
 * \param[in] calculateAcos select arccos instead of arcsin
 * \param[in] realContext working context
 * \return error code
 ***********************************************/
uint8_t ArcsinAcosComplex(const real_t *xReal, const real_t *xImag, real_t *rReal, real_t *rImag, bool_t calculateAcos, realContext_t *realContext) {
  real_t x, xAbs, y, yAbs, ySquared, q, d, t;
  bool_t negativeImaginaryInput;
  const real_t *pi = realContext->digits > 39 ? const75_pi : const39_pi;
  const real_t *piOn2 = realContext->digits > 39 ? const75_piOn2 : const39_piOn2;
  const real_t *piOn4 = realContext->digits > 39 ? const75_piOn4 : const39_piOn4;
  const real_t *pi3On4 = realContext->digits > 39 ? const75_3piOn4 : const39_3piOn4;

  realCopy(xReal, &x);
  realCopy(xImag, &y);

  if(realIsNaN(&x) || realIsNaN(&y)) {
    realSetNaN(rReal);
    realSetNaN(rImag);
    return ERROR_NONE;
  }

  negativeImaginaryInput = realIsNegative(&y);
  // On either real-axis cut, an exact zero retains the established continuation selected by the real component rather than the imaginary zero sign.
  if(realIsZero(&y) && realCompareAbsGreaterThan(&x, const_1)) {
    negativeImaginaryInput = !realIsNegative(&x);
  }

  if(realIsInfinite(&x) || realIsInfinite(&y)) {
    if(realIsInfinite(&x) && realIsInfinite(&y)) {
      realCopy(realIsNegative(&x) && calculateAcos ? pi3On4 : piOn4, rReal);
      if(realIsNegative(&x) && !calculateAcos) {
        realSetNegativeSign(rReal);
      }
    } else if(realIsInfinite(&x)) {
      if(calculateAcos) {
        if(realIsNegative(&x)) {
          realCopy(pi, rReal);
        } else {
          realSetZero(rReal);
        }
      } else {
        realCopy(piOn2, rReal);
        if(realIsNegative(&x)) {
          realSetNegativeSign(rReal);
        }
      }
    } else if(calculateAcos) {
      realCopy(piOn2, rReal);
    } else {
      realSetZero(rReal);
      if(realIsNegative(&x)) {
        realSetNegativeSign(rReal);
      }
    }

    realCopy(const_plusInfinity, rImag);
    if((calculateAcos && !negativeImaginaryInput) || (!calculateAcos && negativeImaginaryInput)) {
      realSetNegativeSign(rImag);
    }
    return ERROR_NONE;
  }

  // For asin(x+iy)=a+ib, t=sinh(b)² is the nonnegative root of t²-(x²+y²-1)t-y²=0; acos uses pi/2-a and -b from the same magnitudes.
  realCopyAbs(&x, &xAbs);
  realCopyAbs(&y, &yAbs);
  realMultiply(&yAbs, &yAbs, &ySquared, realContext);
  realSubtract(&xAbs, const_1, &q, realContext);
  realAdd(&xAbs, const_1, &d, realContext);
  realMultiply(&q, &d, &q, realContext);
  realFMA(&yAbs, &yAbs, &q, &q, realContext);

  // d=sqrt(q²+4y²); the q<0 expression uses d-q instead of q+d, avoiding subtraction of nearly equal operands near the finite real-axis segment.
  realMultiply(&ySquared, const_4, &d, realContext);
  realFMA(&q, &q, &d, &d, realContext);
  realSquareRoot(&d, &d, realContext);
  if(realIsNegative(&q)) {
    realSubtract(&d, &q, rImag, realContext);
    realMultiply(&ySquared, const_2, &t, realContext);
    realDivide(&t, rImag, &t, realContext);
  } else {
    realAdd(&q, &d, &t, realContext);
    realMultiply(&t, const_1on2, &t, realContext);
  }

  realSquareRoot(&t, &ySquared, realContext);
  WP34S_ArcSinh(&ySquared, rImag, realContext);
  if((calculateAcos && !negativeImaginaryInput) || (!calculateAcos && negativeImaginaryInput)) {
    realSetNegativeSign(rImag);
  }

  realAdd(&t, const_1, rReal, realContext);
  realSquareRoot(rReal, rReal, realContext);
  if(realIsZero(&t)) {
    realSubtract(const_1, &xAbs, &q, realContext);
    realAdd(const_1, &xAbs, &d, realContext);
    realMultiply(&q, &d, &q, realContext);
    realSquareRoot(&q, &q, realContext);
    C47_WP34S_Atan2(calculateAcos ? &q : &x, calculateAcos ? &x : &q, rReal, realContext);
  } else {
    realMultiply(&x, &ySquared, &q, realContext);
    realMultiply(&yAbs, rReal, &d, realContext);
    C47_WP34S_Atan2(calculateAcos ? &d : &q, calculateAcos ? &q : &d, rReal, realContext);
  }

  return ERROR_NONE;
}


uint8_t ArcsinComplex(const real_t *xReal, const real_t *xImag, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  return ArcsinAcosComplex(xReal, xImag, rReal, rImag, false, realContext);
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
