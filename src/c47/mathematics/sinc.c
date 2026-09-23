// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file sinc.c
 ***********************************************/
// Coded by JM, based on sin.c

#include "c47.h"

void sincComplex(const cplx_t *z, cplx_t *res, realContext_t *realContext) {
  // sin(a + ib) = sin(a)*cosh(b) + i*cos(a)*sinh(b)
  // sinc (a + ib) = sin(a + ib) / (a + ib), for the allowable conditions
  cplx_t x;

  //fnCvtFromCurrentAngularMode(amRadian);

  realCopy(&z->Real, &x.Real);
  realCopy(&z->Imag, &x.Imag);

  if(realIsZero(&x.Real) && realIsZero(&x.Imag)) {
    realSetOne(&res->Real);
    realSetZero(&res->Imag);
  }
  else {
    real_t sina, cosa, sinhb, coshb;
    cplx_t sinZ;

    C47_WP34S_Cvt2RadSinCosTan(&z->Real, amRadian, &sina, &cosa, NULL, realContext);
    WP34S_SinhCosh(&z->Imag, &sinhb, &coshb, realContext);

    realMultiply(&sina, &coshb, &res->Real, realContext);
    realMultiply(&cosa, &sinhb, &res->Imag, realContext);

    realCopy(&res->Real, &sinZ.Real);
    realCopy(&res->Imag, &sinZ.Imag);
    divComplexComplex(&sinZ, &x, res, realContext);
  }
}


static void sincReal(void) {
  real_t x, sine;
  const real_t *r = &x;
  angularMode_t xAngularMode;
  const uint32_t type = getRegisterDataType(REGISTER_X);

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsInfinite(&x)) {
    if(getSystemFlag(FLAG_SPCRES)) {
      r = const_0;
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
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
      if(type == dtReal34) {
        xAngularMode = getRegisterAngularMode(REGISTER_X);
        if(xAngularMode != amNone) {
          convertAngleFromTo(&x, xAngularMode, amRadian, &ctxtReal39);
        }
      }
      C47_WP34S_Cvt2RadSinCosTan(&x, amRadian, &sine, NULL, NULL, &ctxtReal39);
      realDivide(&sine, &x, &x, &ctxtReal75);
    }
  }
  convertRealToResultRegister(r, REGISTER_X, amNone);
}



static void sincCplx(void) {
  cplx_t z;

  if(!getRegisterAsComplex(REGISTER_X, CPLX(z))) {
    return;
  }

  sincComplex(&z, &z, &ctxtReal75);

  convertComplexToResultRegister(CPLX(z), REGISTER_X);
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
