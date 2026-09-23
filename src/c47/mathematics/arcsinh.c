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

  ArcsinhReal(&x, &x, &ctxtReal51);
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



static void arcsinhCplx(void) {
  cplx_t x, r;

  if(!getRegisterAsComplex(REGISTER_X, &x)) {
    return;
  }

  ArcsinhComplex(&x, &r, &ctxtReal39);

  convertComplexToResultRegister(&r, REGISTER_X);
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


uint8_t ArcsinhComplex(const cplx_t *x, cplx_t *r, realContext_t *realContext) {
  cplx_t z;

  realCopy(&x->Real, &z.Real);
  realCopy(&x->Imag, &z.Imag);

  // arcsinh(z) = ln(z + sqrt(z� + 1))
  // calculate z�   real part
  realMultiply(&z.Imag, &z.Imag, &r->Real, realContext);
  realChangeSign(&r->Real);
  realFMA(&z.Real, &z.Real, &r->Real, &r->Real, realContext);

  // calculate z�   imaginary part
  realMultiply(&z.Real, &z.Imag, &r->Imag, realContext);
  realMultiply(&r->Imag, const_2, &r->Imag, realContext);

  // calculate z� + 1
  realAdd(&r->Real, const_1, &r->Real, realContext);

  // calculate sqrt(z� + 1)
  realRectangularToPolar(r, &r->Mag, &r->Arg, realContext);
  realSquareRoot(&r->Mag, &r->Mag, realContext);
  realMultiply(&r->Arg, const_1on2, &r->Arg, realContext);
  realPolarToRectangular(&r->Mag, &r->Arg, r, realContext);

  // calculate z + sqrt(z� + 1)
  realAdd(&z.Real, &r->Real, &r->Real, realContext);
  realAdd(&z.Imag, &r->Imag, &r->Imag, realContext);

  // calculate ln(z + sqtr(z� + 1))
  realRectangularToPolar(r, &r->Mag, &r->Arg, realContext);
  WP34S_Ln(&r->Mag, &r->Real, realContext);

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
