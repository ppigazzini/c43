// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file sinh.c
 ***********************************************/

#include "c47.h"

void sinhCoshReal(trigType_t trigType) {
  real_t x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsInfinite(&x) && !getSystemFlag(FLAG_SPCRES)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function sinhCoshReal:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input of sinh when flag SPCRES is not set", NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    return;
  }

  if(trigType == trigSin) {
    WP34S_SinhCosh(&x, &x,   NULL, &ctxtReal39);
  }
  else {
    WP34S_SinhCosh(&x, NULL, &x,   &ctxtReal39);
  }

  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



void sinhCoshCplx(trigType_t trigType) {
  real_t sinha, cosha, sinb, cosb;
  cplx_t x;

  if(!getRegisterAsComplex(REGISTER_X, &x)) {
    return;
  }

  WP34S_SinhCosh(&x.Real, &sinha, &cosha, &ctxtReal39);
  C47_WP34S_Cvt2RadSinCosTan(&x.Imag, amRadian, &sinb, &cosb, NULL, &ctxtReal39);

  if(trigType == trigSin) {
    // sinh(a + i b) = sinh(a) cos(b) + i cosh(a) sin(b)
    realMultiply(&sinha, &cosb, &x.Real, &ctxtReal39);
    realMultiply(&cosha, &sinb, &x.Imag, &ctxtReal39);
  }
  else {
    // cosh(a + i b) = cosh(a) cos(b) + i sinh(a) sin(b)
    realMultiply(&cosha, &cosb, &x.Real, &ctxtReal39);
    realMultiply(&sinha, &sinb, &x.Imag, &ctxtReal39);
  }

  convertComplexToResultRegister(&x, REGISTER_X);
}



static void sinhReal(void) {
  sinhCoshReal(trigSin);
}



static void sinhCplx(void) {
  sinhCoshCplx(trigSin);
}



/********************************************//**
 * \brief regX ==> regL and sinh(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnSinh(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&sinhReal, &sinhCplx);
}
