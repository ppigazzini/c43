// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arcsinh.c
 ***********************************************/

#include "c47.h"

static void arcsinhReal(void) {
  real_t x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  ArcsinhReal(&x, &x, &ctxtReal39);
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



static void arcsinhCplx(void) {
  real_t xReal, xImag, rReal, rImag;

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag)) {
    return;
  }

  ArcsinhComplex(&xReal, &xImag, &rReal, &rImag, &ctxtReal39);

  convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
}


uint8_t ArcsinhReal(const real_t *x, real_t *res, realContext_t *realContext) {
  if(realIsInfinite(x)) {
    realCopy(x, res);
  }
  else {
    WP34S_ArcSinh(x, res, realContext);
  }

  return ERROR_NONE;
}


uint8_t ArcsinhComplex(const real_t *xReal, const real_t *xImag, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  real_t x, xAbs, xSquared, y, yAbs, q, d, t;

  realCopy(xReal, &x);
  realCopy(xImag, &y);

  if(realIsNaN(&x) || realIsNaN(&y)) {
    realSetNaN(rReal);
    realSetNaN(rImag);
    return ERROR_NONE;
  }

  if(realIsInfinite(&x)) {
    realCopy(realIsNegative(&x) ? const_minusInfinity : const_plusInfinity, rReal);
    if(realIsInfinite(&y)) {
      realCopy(const39_piOn4, rImag);
      if(realIsNegative(&y)) {
        realSetNegativeSign(rImag);
      }
    } else {
      realSetZero(rImag);
      if(realIsNegative(&y)) {
        realSetNegativeSign(rImag);
      }
    }
    return ERROR_NONE;
  }

  if(realIsInfinite(&y)) {
    realCopy(realIsNegative(&x) ? const_minusInfinity : const_plusInfinity, rReal);
    realCopy(const39_piOn2, rImag);
    if(realIsNegative(&y)) {
      realSetNegativeSign(rImag);
    }
    return ERROR_NONE;
  }

  // For asinh(x+iy)=u+iv, t=sinh(u)² is the nonnegative root of t²-(x²+y²-1)t-x²=0; this separates component signs from their magnitudes during evaluation.
  realCopyAbs(&x, &xAbs);
  realCopyAbs(&y, &yAbs);
  realMultiply(&xAbs, &xAbs, &xSquared, realContext);
  realSubtract(&yAbs, const_1, &q, realContext);
  realAdd(&yAbs, const_1, &d, realContext);
  realMultiply(&q, &d, &q, realContext);
  realFMA(&xAbs, &xAbs, &q, &q, realContext);

  // d=sqrt(q²+4x²); the q<0 expression uses d-q instead of q+d, avoiding subtraction of nearly equal operands near the finite imaginary-axis segment.
  realMultiply(&xSquared, const_4, &d, realContext);
  realFMA(&q, &q, &d, &d, realContext);
  realSquareRoot(&d, &d, realContext);
  if(realIsNegative(&q)) {
    realSubtract(&d, &q, rImag, realContext);
    realMultiply(&xSquared, const_2, &t, realContext);
    realDivide(&t, rImag, &t, realContext);
  } else {
    realAdd(&q, &d, &t, realContext);
    realMultiply(&t, const_1on2, &t, realContext);
  }

  realSquareRoot(&t, &xSquared, realContext);
  WP34S_ArcSinh(&xSquared, rReal, realContext);
  if(realIsNegative(&x)) {
    realSetNegativeSign(rReal);
  }

  realAdd(&t, const_1, rImag, realContext);
  realSquareRoot(rImag, rImag, realContext);
  if(realIsZero(&t)) {
    realSubtract(const_1, &yAbs, &q, realContext);
    realAdd(const_1, &yAbs, &d, realContext);
    realMultiply(&q, &d, &q, realContext);
    realSquareRoot(&q, &q, realContext);
    C47_WP34S_Atan2(&y, &q, rImag, realContext);
  } else {
    realMultiply(&y, &xSquared, &q, realContext);
    realMultiply(&xAbs, rImag, &d, realContext);
    C47_WP34S_Atan2(&q, &d, rImag, realContext);
  }

  return ERROR_NONE;
}



/********************************************//**
 * \brief regX ==> regL and arcsinh(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnArcsinh(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&arcsinhReal, &arcsinhCplx);
}
