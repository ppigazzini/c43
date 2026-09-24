// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arcsin.c
 ***********************************************/

#include "c47.h"

static void arcsinCplx(void) {
  cplx_t x, r;

  if(!getRegisterAsComplex(REGISTER_X, &x)) {
    return;
  }

  ArcsinComplex(&x, &r, &ctxtReal39);

  convertComplexToResultRegister(&r, REGISTER_X);
}

static void arcsinReal(void) {
  real_t x;
  const real_t *r = &x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realCompareAbsGreaterThan(&x, const_1)) {
    if(getFlag(FLAG_CPXRES)) {
      cplx_t z;

      realCopy(&x, &z.Real);
      realSetZero(&z.Imag);
      if(!realIsNegative(&x)) {
        realSetNegativeSign(&z.Imag);
      }
      ArcsinComplex(&z, &z, &ctxtReal39);
      convertComplexToResultRegister(&z, REGISTER_X);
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


/********************************************//**
 * \brief calculate principal arcsin or arccos components
 *
 * \param[in] z argument
 * \param[out] r result
 * \param[in] calculateAcos select arccos instead of arcsin
 * \param[in] realContext working context
 * \return error code
 ***********************************************/
uint8_t ArcsinAcosComplex(const cplx_t *z, cplx_t *r, bool_t calculateAcos, realContext_t *realContext) {
  real_t x, xAbs, y, yAbs, ySquared, q, d, t;
  bool_t negativeImaginaryInput;
  const real_t *pi = realContext->digits > 39 ? const75_pi : const39_pi;
  const real_t *piOn2 = realContext->digits > 39 ? const75_piOn2 : const39_piOn2;
  const real_t *piOn4 = realContext->digits > 39 ? const75_piOn4 : const39_piOn4;
  const real_t *pi3On4 = realContext->digits > 39 ? const75_3piOn4 : const39_3piOn4;

  realCopy(&z->Real, &x);
  realCopy(&z->Imag, &y);

  if(realIsNaN(&x) || realIsNaN(&y)) {
    realSetNaN(&r->Real);
    realSetNaN(&r->Imag);
    return ERROR_NONE;
  }

  negativeImaginaryInput = realIsNegative(&y);
  // On either real-axis cut, an exact zero retains the established continuation selected by the real component rather than the imaginary zero sign.
  if(realIsZero(&y) && realCompareAbsGreaterThan(&x, const_1)) {
    negativeImaginaryInput = !realIsNegative(&x);
  }

  if(realIsInfinite(&x) || realIsInfinite(&y)) {
    if(realIsInfinite(&x) && realIsInfinite(&y)) {
      realCopy(realIsNegative(&x) && calculateAcos ? pi3On4 : piOn4, &r->Real);
      if(realIsNegative(&x) && !calculateAcos) {
        realSetNegativeSign(&r->Real);
      }
    } else if(realIsInfinite(&x)) {
      if(calculateAcos) {
        if(realIsNegative(&x)) {
          realCopy(pi, &r->Real);
        } else {
          realSetZero(&r->Real);
        }
      } else {
        realCopy(piOn2, &r->Real);
        if(realIsNegative(&x)) {
          realSetNegativeSign(&r->Real);
        }
      }
    } else if(calculateAcos) {
      realCopy(piOn2, &r->Real);
    } else {
      realSetZero(&r->Real);
      if(realIsNegative(&x)) {
        realSetNegativeSign(&r->Real);
      }
    }

    realCopy(const_plusInfinity, &r->Imag);
    if((calculateAcos && !negativeImaginaryInput) || (!calculateAcos && negativeImaginaryInput)) {
      realSetNegativeSign(&r->Imag);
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
    realSubtract(&d, &q, &r->Imag, realContext);
    realMultiply(&ySquared, const_2, &t, realContext);
    realDivide(&t, &r->Imag, &t, realContext);
  } else {
    realAdd(&q, &d, &t, realContext);
    realMultiply(&t, const_1on2, &t, realContext);
  }

  realSquareRoot(&t, &ySquared, realContext);
  WP34S_ArcSinh(&ySquared, &r->Imag, realContext);
  if((calculateAcos && !negativeImaginaryInput) || (!calculateAcos && negativeImaginaryInput)) {
    realSetNegativeSign(&r->Imag);
  }

  realAdd(&t, const_1, &r->Real, realContext);
  realSquareRoot(&r->Real, &r->Real, realContext);
  if(realIsZero(&t)) {
    realSubtract(const_1, &xAbs, &q, realContext);
    realAdd(const_1, &xAbs, &d, realContext);
    realMultiply(&q, &d, &q, realContext);
    realSquareRoot(&q, &q, realContext);
    C47_WP34S_Atan2(calculateAcos ? &q : &x, calculateAcos ? &x : &q, &r->Real, realContext);
  } else {
    realMultiply(&x, &ySquared, &q, realContext);
    realMultiply(&yAbs, &r->Real, &d, realContext);
    C47_WP34S_Atan2(calculateAcos ? &d : &q, calculateAcos ? &q : &d, &r->Real, realContext);
  }

  return ERROR_NONE;
}


uint8_t ArcsinComplex(const cplx_t *x, cplx_t *r, realContext_t *realContext) {
  return ArcsinAcosComplex(x, r, false, realContext);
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
