// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file sinc.c
 ***********************************************/
// Coded by JM, based on sin.c

#include "c47.h"

/********************************************//**
 * \brief Evaluate complex sinc with its power series.
 *
 * \param[in] real Real component
 * \param[in] imag Imaginary component
 * \param[out] resReal Result real component
 * \param[out] resImag Result imaginary component
 * \param[in] realContext Working context
 * \return void
 ***********************************************/
static void sincComplexSeries(const real_t *real, const real_t *imag, real_t *resReal, real_t *resImag, realContext_t *realContext) {
  REAL_T_PTR(z2Real, 75);
  REAL_T_PTR(z2Imag, 75);
  REAL_T_PTR(termReal, 75);
  REAL_T_PTR(termImag, 75);
  REAL_T_PTR(nextReal, 75);
  REAL_T_PTR(nextImag, 75);
  REAL_T_PTR(previousReal, 75);
  REAL_T_PTR(previousImag, 75);
  REAL_T_PTR(divisor, 75);

  mulComplexComplex(real, imag, real, imag, z2Real, z2Imag, realContext);
  realSetOne(termReal);
  realSetZero(termImag);
  realSetZero(resReal);
  realSetZero(resImag);

  for(int32_t n = 1; n < 1000; n++) {
    mulComplexComplex(termReal, termImag, z2Real, z2Imag, nextReal, nextImag, realContext);
    realChangeSign(nextReal);
    realChangeSign(nextImag);
    int32ToReal((2 * n) * (2 * n + 1), divisor);
    realDivide(nextReal, divisor, termReal, realContext);
    realDivide(nextImag, divisor, termImag, realContext);
    realCopy(resReal, previousReal);
    realCopy(resImag, previousImag);
    realAdd(resReal, termReal, resReal, realContext);
    realAdd(resImag, termImag, resImag, realContext);
    if(realCompareEqual(resReal, previousReal) && realCompareEqual(resImag, previousImag)) {
      break;
    }
  }

  realCopy(resReal, previousReal);
  realAdd(const_1, previousReal, resReal, realContext);
  if(!realIsZero(previousReal) && realCompareEqual(resReal, const_1)) {
    realNextToward(resReal, realIsNegative(previousReal) ? const_0 : const_2, resReal, realContext);
  }
}

void sincComplex(const real_t *real, const real_t *imag, real_t *resReal, real_t *resImag, realContext_t *realContext) {
  // sin(a + ib) = sin(a)*cosh(b) + i*cos(a)*sinh(b)
  // sinc (a + ib) = sin(a + ib) / (a + ib), for the allowable conditions
  real_t rr;
  real_t ii;

  //fnCvtFromCurrentAngularMode(amRadian);

  realCopy(real, &rr);
  realCopy(imag, &ii);

  if(realIsZero(&rr) && realIsZero(&ii)) {
    realSetOne(resReal);
    realSetZero(resImag);
  }
  else if(realCompareAbsLessThan(&rr, const_1on10) && realCompareAbsLessThan(&ii, const_1on10)) {
    sincComplexSeries(&rr, &ii, resReal, resImag, realContext);
  }
  else if(realIsZero(&rr) && !realIsSpecial(&ii)) {
    WP34S_SinhCosh(&ii, resReal, NULL, realContext);
    realDivide(resReal, &ii, resReal, realContext);
    realSetZero(resImag);
  }
  else {
    real_t sina, cosa, sinhb, coshb, sinR, sinImag;

    C47_WP34S_Cvt2RadSinCosTan(real, amRadian, &sina, &cosa, NULL, realContext);
    WP34S_SinhCosh(imag, &sinhb, &coshb, realContext);

    if(!realIsSpecial(&rr) && !realIsSpecial(&ii) && (realIsInfinite(&sinhb) || realIsInfinite(&coshb))) {
      realCopyAbs(&ii, &sinR);
      realMultiply(&rr, &sina, resReal, realContext);
      realFMA(&sinR, &cosa, resReal, resReal, realContext);
      realMultiply(&rr, &cosa, resImag, realContext);
      realChangeSign(&sina);
      realFMA(&sinR, &sina, resImag, resImag, realContext);
      if(realIsNegative(&ii)) {
        realChangeSign(resImag);
      }
      if(!realIsZero(resReal)) {
        bool_t negative = realIsNegative(resReal);
        realSetPlusInfinity(resReal);
        if(negative) {
          realSetNegativeSign(resReal);
        }
      }
      if(!realIsZero(resImag)) {
        bool_t negative = realIsNegative(resImag);
        realSetPlusInfinity(resImag);
        if(negative) {
          realSetNegativeSign(resImag);
        }
      }
    }
    else {
      multiplyTrigByHyperbolic(&sina, &coshb, resReal, realContext);
      multiplyTrigByHyperbolic(&cosa, &sinhb, resImag, realContext);

      realCopy(resReal, &sinR);
      realCopy(resImag, &sinImag);
      divComplexComplex(&sinR, &sinImag, &rr, &ii, resReal, resImag, realContext);
    }
  }
}


static void sincReal(void) {
  real_t x, sine, phase;
  const real_t *r = &x;
  angularMode_t xAngularMode;
  const uint32_t type = getRegisterDataType(REGISTER_X);

  if(type == dtLongInteger) {
    convertLongIntegerRegisterToReal(REGISTER_X, &x, &ctxtReal75);
    if(!reduceLongIntegerRegisterAngle(REGISTER_X, amRadian, &phase, true)) {
      return;
    }
  }
  else {
    if(!getRegisterAsReal(REGISTER_X, &x)) {
      return;
    }
    realCopy(&x, &phase);
  }

  if(realIsInfinite(&x)) {
    if(getSystemFlag(FLAG_SPCRES)) {
      r = const_0;
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function sincReal:", "cannot divide a real34 by " STD_PLUS_MINUS STD_INFINITY " when flag SPCRES is not set", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else {
    if(realIsZero(&x)) {
      r = const_1;
    }
    else {
      xAngularMode = amRadian;
      if(type == dtReal34) {
        xAngularMode = getRegisterAngularMode(REGISTER_X);
        if(xAngularMode == amNone) {
          xAngularMode = amRadian;
        }
      }
      C47_WP34S_Cvt2RadSinCosTan(&phase, xAngularMode, &sine, NULL, NULL, &ctxtReal39);
      if(xAngularMode != amRadian) {
        convertAngleFromTo(&x, xAngularMode, amRadian, &ctxtReal39);
      }
      realDivide(&sine, &x, &x, &ctxtReal39);
    }
  }
  convertRealToResultRegister(r, REGISTER_X, amNone);
}



static void sincCplx(void) {
  real_t zReal, zImag;

  if(!getRegisterAsComplex(REGISTER_X, &zReal, &zImag)) {
    return;
  }

  sincComplex(&zReal, &zImag, &zReal, &zImag, &ctxtReal75);

  convertComplexToResultRegister(&zReal, &zImag, REGISTER_X);
}



/********************************************//**
 * \brief regX ==> regL and sinc(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnSinc(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&sincReal, &sincCplx);
}
