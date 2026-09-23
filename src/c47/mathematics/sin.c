// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file sin.c
 ***********************************************/

#include "c47.h"

void sinComplex(const cplx_t *z, cplx_t *res, realContext_t *realContext) {
  // sin(a + ib) = sin(a)*cosh(b) + i*cos(a)*sinh(b)
  real_t sina, cosa, sinhb, coshb;

  C47_WP34S_Cvt2RadSinCosTan(&z->Real, amRadian, &sina, &cosa, NULL, realContext);
  WP34S_SinhCosh(&z->Imag, &sinhb, &coshb, realContext);

  realMultiply(&sina, &coshb, &res->Real, realContext);
  realMultiply(&cosa, &sinhb, &res->Imag, realContext);
}


void sinCosReal(trigType_t trigType) {
  real_t x;
  const real_t *r = &x;
  angularMode_t xAngularMode;

  if(!getRegisterAsRealAngle(REGISTER_X, &x, &xAngularMode, ifLongIntegerDoAngleReduction)) {
    return;
  }

  if(realIsSpecial(&x)) {
    r = const_NaN;
  }
  else {
    if(trigType == trigSin) {
      C47_WP34S_Cvt2RadSinCosTan(r = &x, xAngularMode, &x,   NULL, NULL, &ctxtReal75);
    }
    else {
      C47_WP34S_Cvt2RadSinCosTan(r = &x, xAngularMode, NULL, &x,   NULL, &ctxtReal75);
    }
  }
  convertRealToResultRegister(r, REGISTER_X, amNone);
}


void sinCosCplx(trigType_t trigType) {
  cplx_t z;

  if(!getRegisterAsComplex(REGISTER_X, CPLX(z))) {
    return;
  }

  if(trigType == trigSin) {
    sinComplex(&z, &z, &ctxtReal75);
  }
  else {
    cosComplex(&z, &z, &ctxtReal75);
  }

  convertComplexToResultRegister(CPLX(z), REGISTER_X);
}


static void sinReal(void) {
  sinCosReal(trigSin);
}


static void sinCplx(void) {
  sinCosCplx(trigSin);
}


/********************************************//**
 * \brief regX ==> regL and sin(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnSin(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&sinReal, &sinCplx);
}
