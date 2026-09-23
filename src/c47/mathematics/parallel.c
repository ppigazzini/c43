// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file parallel.c
 ***********************************************/

#include "c47.h"


/******************************************************************************************************************************************************************************************/
/* real34 || ...                                                                                                                                                                          */
/******************************************************************************************************************************************************************************************/

/********************************************//**
 * \brief Y(real34) || X(real34) ==> X(real34)
 *
 * \param void
 * \return void
 ***********************************************/
static void doParallelReal(void) {
  real_t y, x, product;

  if(!getRegisterAsReal(REGISTER_X, &x) || !getRegisterAsReal(REGISTER_Y, &y)) {
    return;
  }

  // y || x = xy / (x+y)
  if(!realIsZero(&x)) {
    realMultiply(&y, &x, &product, &ctxtReal75);
    realAdd(&y, &x, &y, &ctxtReal75);
    realDivide(&product, &y, &x, &ctxtReal75);
  }
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



/******************************************************************************************************************************************************************************************/
/* complex34 || ...                                                                                                                                                                       */
/******************************************************************************************************************************************************************************************/

/********************************************//**
 * \brief Y(complex34) || X(complex34) ==> X(complex34)
 *
 * \param void
 * \return void
 ***********************************************/
static void doParallelComplex(void) {
  cplx_t y, x, product, sum;

  // y || x = xy / (x + y)
  if(!getRegisterAsComplex(REGISTER_X, CPLX(x)) || !getRegisterAsComplex(REGISTER_Y, CPLX(y))) {
    return;
  }

  if(!realIsZero(&x.Real) || !realIsZero(&x.Imag)) {
    mulComplexComplex(&y, &x, &product, &ctxtReal75);
    realAdd(&y.Real, &x.Real, &sum.Real, &ctxtReal75);
    realAdd(&y.Imag, &x.Imag, &sum.Imag, &ctxtReal75);
    divComplexComplex(&product, &sum, &x, &ctxtReal75);
  }
  convertComplexToResultRegister(CPLX(x), REGISTER_X);
}

/********************************************//**
 * \brief regX ==> regL and regY || regX ==> regX
 * Drops Y, enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter
 * \return void
 ***********************************************/
void fnParallel(uint16_t unusedButMandatoryParameter) {
  processRealComplexDyadicFunction(doParallelReal, doParallelComplex);
}

