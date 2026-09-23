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

  if(!getRegisterAsComplex(REGISTER_X, CPLX(x))) {
    return;
  }

  ArcsinhComplex(&x, &r, &ctxtReal39);

  convertComplexToResultRegister(CPLX(r), REGISTER_X);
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
  real_t a, b;

  realCopy(&x->Real, &a);
  realCopy(&x->Imag, &b);

  // arcsinh(z) = ln(z + sqrt(z� + 1))
  // calculate z�   real part
  realMultiply(&b, &b, &r->Real, realContext);
  realChangeSign(&r->Real);
  realFMA(&a, &a, &r->Real, &r->Real, realContext);

  // calculate z�   imaginary part
  realMultiply(&a, &b, &r->Imag, realContext);
  realMultiply(&r->Imag, const_2, &r->Imag, realContext);

  // calculate z� + 1
  realAdd(&r->Real, const_1, &r->Real, realContext);

  // calculate sqrt(z� + 1)
  realRectangularToPolar(CPLX(*r), CPLX(*r), realContext);
  realSquareRoot(&r->Real, &r->Real, realContext);
  realMultiply(&r->Imag, const_1on2, &r->Imag, realContext);
  realPolarToRectangular(CPLX(*r), CPLX(*r), realContext);

  // calculate z + sqrt(z� + 1)
  realAdd(&a, &r->Real, &r->Real, realContext);
  realAdd(&b, &r->Imag, &r->Imag, realContext);

  // calculate ln(z + sqtr(z� + 1))
  realRectangularToPolar(CPLX(*r), &a, &b, realContext);
  WP34S_Ln(&a, &a, realContext);

  realCopy(&a, &r->Real);
  realCopy(&b, &r->Imag);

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
