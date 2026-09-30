// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arccos.c
 ***********************************************/

#include "c47.h"

static void arccosCplx(void) {
  real_t xReal, xImag, rReal, rImag;

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag)) {
    return;
  }

  ArcsinAcosComplex(&xReal, &xImag, &rReal, &rImag, true, &ctxtReal39);

  convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
}



static void arccosReal(void) {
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
      ArcsinAcosComplex(&x, &y, &x, &rImag, true, &ctxtReal39);
      convertComplexToResultRegister(&x, &rImag, REGISTER_X);
      return;
    }
    else if(getSystemFlag(FLAG_SPCRES)) {
      r = const_NaN;
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function arccosReal:", "|X| > 1", "and CPXRES is not set!", NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else if(!exactArcSinCosAngle(&x, true, &x)) {
    if(currentAngularMode != amRadian && realCompareAbsLessThan(&x, const_1on2)) {   // 90° less arcsin x: the right angle is exact outside radians
      real_t rightAngle;

      realCopy(const_90, &rightAngle);
      convertAngleFromTo(&rightAngle, amDegree, currentAngularMode, &ctxtReal39);
      C47_WP34S_Asin(&x, &x, &ctxtReal39);
      convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
      realSubtract(&rightAngle, &x, &x, &ctxtReal39);
    }
    else {
      C47_WP34S_Acos(&x, &x, &ctxtReal39);
      convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
    }
  }
  convertRealToResultRegister(r, REGISTER_X, currentAngularMode);
}



/********************************************//**
 * \brief regX ==> regL and arccos(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnArccos(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&arccosReal, &arccosCplx);
}
