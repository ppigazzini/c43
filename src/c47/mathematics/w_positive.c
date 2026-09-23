// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file w_positive.c
 ***********************************************/

#include "c47.h"

static void wPosReal(void) {
  real_t x, res;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  realCopy(const39_1oneE, &res);
  realSetNegativeSign(&res);
  if(realCompareGreaterEqual(&x, &res)) {
    WP34S_LambertW(&x, &res, false, &ctxtReal39);
    convertRealToResultRegister(&res, REGISTER_X, amNone);
  }
  else if(getSystemFlag(FLAG_CPXRES)) {
    cplx_t z;

    realCopy(&x, &z.Real);
    realSetZero(&z.Imag);
    WP34S_ComplexLambertW(&z, &z, &ctxtReal39);
    convertComplexToResultRegister(CPLX(z), REGISTER_X);
  }
  else {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function wPosReal:", "X < -e^(-1)", "and CPXRES is not set!", NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
  }
}

static void wPosCplx(void) {
  cplx_t x, res;

  if(!getRegisterAsComplex(REGISTER_X, CPLX(x))) {
    return;
  }

  WP34S_ComplexLambertW(&x, &res, &ctxtReal39);
  convertComplexToResultRegister(CPLX(res), REGISTER_X);
}

/********************************************//**
 * \brief regX ==> regL and W(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnWpositive(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&wPosReal, &wPosCplx);
}
