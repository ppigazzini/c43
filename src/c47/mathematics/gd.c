// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file gd.c
 ***********************************************/

#include "c47.h"

static void gdError(bool_t gd, uint8_t errorCode) {
  displayCalcErrorMessage(errorCode, ERR_REGISTER_LINE, REGISTER_X);
  #if (EXTRA_INFO_ON_CALC_ERROR == 1)
    if(gd) {
      sprintf(errorMessage, "cannot calculate gd(%s)", getRegisterDataTypeName(REGISTER_X, false, false));
      moreInfoOnError("In function fnGd:", errorMessage, NULL, NULL);
    }
    else {
      sprintf(errorMessage, "cannot calculate invGd(%s)", getRegisterDataTypeName(REGISTER_X, false, false));
      moreInfoOnError("In function fnInvGd:", errorMessage, NULL, NULL);
    }
  #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
}

static void gdReal(bool_t gd) {
  real_t x;
  uint8_t errorCode;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  errorCode = gd ? GudermannianReal(&x, &x, &ctxtReal39) : InverseGudermannianReal(&x, &x, &ctxtReal39);

  if(errorCode != ERROR_NONE) {
    gdError(gd, errorCode);
  }
  else {
    convertRealToResultRegister(&x, REGISTER_X, amNone);
  }
}

static void gdCplx(bool_t gd) {
  real_t xReal, xImag;
  uint8_t errorCode;

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag)) {
    return;
  }

  errorCode = gd ? GudermannianComplex(&xReal, &xImag, &xReal, &xImag, &ctxtReal39)
                 : InverseGudermannianComplex(&xReal, &xImag, &xReal, &xImag, &ctxtReal39);

  if(errorCode != ERROR_NONE) {
    gdError(gd, errorCode);
  }
  else {
    convertComplexToResultRegister(&xReal, &xImag, REGISTER_X);
  }
}

uint8_t GudermannianReal(const real_t *x, real_t *res, realContext_t *realContext) {
  if(realIsZero(x)) {
    if(realIsNegative(x)) {
      realDivide(const__1, const_plusInfinity, res, realContext);
    }
    else {
      realSetZero(res);
    }
  }
  else if(realIsInfinite(x)) {
    if(realIsPositive(x)) {
      realCopy(const39_piOn2, res);
    }
    else {
      realCopy(const39_piOn2, res);
      realChangeSign(res);
    }
  }
  else {
    // Gd(x) = 2*atan(tanh(x/2)).
    realMultiply(x, const_1on2, res, realContext);
    WP34S_Tanh(res, res, realContext);
    C47_WP34S_Atan(res, res, realContext);
    realMultiply(res, const_2, res, realContext);
  }

  return ERROR_NONE;
}

uint8_t GudermannianComplex(const real_t *xReal, const real_t *xImag, real_t *resReal, real_t *resImag, realContext_t *realContext) {
  real_t tangentReal, tangentImag, magnitude;

  if(realCompareAbsLessThan(xReal, const_1on10)) {
    // gd(z)=2*atan(tanh(z/2)) on the local branches near every repeated zero at 2*pi*i*k; the transformed test also finds periodic zeros.
    realMultiply(xReal, const_1on2, &tangentReal, realContext);
    realMultiply(xImag, const_1on2, &tangentImag, realContext);
    TanhComplex(&tangentReal, &tangentImag, &tangentReal, &tangentImag, realContext);
    complexMagnitude(&tangentReal, &tangentImag, &magnitude, realContext);
    if(realCompareAbsLessThan(&magnitude, const_1on10)) {
      ArctanComplex(&tangentReal, &tangentImag, resReal, resImag, realContext);
      realMultiply(resReal, const_2, resReal, realContext);
      realMultiply(resImag, const_2, resImag, realContext);
      return ERROR_NONE;
    }
  }

  // The exponential form selects the established branches away from a zero.
  expComplex(xReal, xImag, resReal, resImag, realContext);
  ArctanComplex(resReal, resImag, resReal, resImag, realContext);
  realMultiply(resReal, const_2, resReal, realContext);
  realMultiply(resImag, const_2, resImag, realContext);
  realSubtract(resReal, const39_piOn2, resReal, realContext);

  return ERROR_NONE;
}

uint8_t InverseGudermannianReal(const real_t *x, real_t *res, realContext_t *realContext) {
  uint8_t result = ERROR_NONE;

  if(realIsNaN(x)) {
    realSetNaN(res);
    return result;
  }

  /*
   * InvGd(x) = Ln(Tan(x/2 + PI/4))
   */
  if(realCompareAbsLessThan(x, const39_piOn2)) {
    if(realIsZero(x)) {
      if(realIsNegative(x)) {
        realDivide(const__1, const_plusInfinity, res, realContext);
      }
      else {
        realSetZero(res);
      }
    }
    else {
      real_t sin, cos;

      // InvGd(x) = asinh(tan(x)), -pi/2 < x < pi/2.
      C47_WP34S_Cvt2RadSinCosTan(x, amRadian, &sin, &cos, res, realContext);
      ArcsinhReal(res, res, realContext);
    }
  }
  else {
    result = ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN;
  }

  return result;
}

uint8_t InverseGudermannianComplex(const real_t *xReal, const real_t *xImag, real_t *resReal, real_t *resImag, realContext_t *realContext) {
  real_t tangentReal, tangentImag, magnitude, cosine;

  if(realCompareAbsLessThan(xImag, const_1on10)) {
    TanComplex(xReal, xImag, &tangentReal, &tangentImag, realContext);
    complexMagnitude(&tangentReal, &tangentImag, &magnitude, realContext);
    if(realCompareAbsLessThan(&magnitude, const_1on10)) {
      C47_WP34S_Cvt2RadSinCosTan(xReal, amRadian, NULL, &cosine, NULL, realContext);
      ArcsinhComplex(&tangentReal, &tangentImag, resReal, resImag, realContext);
      if(realIsPositive(&cosine)) {
        // InvGd(z) = asinh(tan(z)) on the branches near 2*pi*k.
        return ERROR_NONE;
      }

      // The branches near (2*k+1)*pi differ by reflection and a signed i*pi.
      realChangeSign(resReal);
      realChangeSign(resImag);
      if(realIsNegative(xImag)) {
        realSubtract(resImag, const39_pi, resImag, realContext);
      }
      else {
        realAdd(resImag, const39_pi, resImag, realContext);
      }
      return ERROR_NONE;
    }
  }

  // This form preserves the established branches away from a zero.
  realMultiply(xReal, const_1on2, resReal, realContext);
  realMultiply(xImag, const_1on2, resImag, realContext);
  realAdd(resReal, const39_piOn4, resReal, realContext);
  TanComplex(resReal, resImag, resReal, resImag, realContext);
  lnComplex(resReal, resImag, resReal, resImag, realContext);

  return ERROR_NONE;
}

static void doGdReal(void) {
  gdReal(true);
}

static void doInvGdReal(void) {
  gdReal(false);
}

static void doGdCplx(void) {
  gdCplx(true);
}

static void doInvGdCplx(void) {
  gdCplx(false);
}

/********************************************//**
 * \brief regX ==> regL and gd(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnGd(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&doGdReal, &doGdCplx);
}

/********************************************//**
 * \brief regX ==> regL and invGd(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnInvGd(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&doInvGdReal, &doInvGdCplx);
}
