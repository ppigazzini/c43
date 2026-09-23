// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arccos.c
 ***********************************************/

#include "c47.h"

static void arccosCplx(void) {
  cplx_t z, s;

  if(!getRegisterAsComplex(REGISTER_X, CPLX(z))) {
    return;
  }

  // arccos(z) = -i.ln(z + i.sqrt(1 - z²))
  // calculate i.sqrt(1 - z²)
  realMinus(&z.Imag, &s.Real, &ctxtReal39);
  realCopy(&z.Real, &s.Imag);
  sqrt1Px2Complex(&s, &s, &ctxtReal39);
  mulComplexi(&s, &s);

  // calculate z + i.sqrt(1 - z²)
  addComplex(&z, &s, &s, &ctxtReal39);

  // calculate ln(z + i.sqrt(1 - z²))
  lnComplex(&s, &s, &ctxtReal39);

  // calculate = -i.ln(z + i.sqrt(1 - z²))
  realMinus(&s.Real, &z.Imag, &ctxtReal39);
  realCopy(&s.Imag, &z.Real);

  convertComplexToResultRegister(CPLX(z), REGISTER_X);
}



static void arccosReal(void) {
  real_t x;
  const real_t *r = &x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realCompareAbsGreaterThan(&x, const_1)) {
    if(getFlag(FLAG_CPXRES)) {
      arccosCplx();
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
  else {
    C47_WP34S_Acos(&x, &x, &ctxtReal39);
    convertAngleFromTo(&x, amRadian, currentAngularMode, &ctxtReal39);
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
