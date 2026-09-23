// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arctanh.c
 ***********************************************/

#include "c47.h"

static void arctanhCplx(void) {
  //                    1       1 + (a + ib)
  // arctanh(a + i b) = - * ln( ------------ )
  //                    2       1 - (a + ib)

  cplx_t numer, denom;

  if(!getRegisterAsComplex(REGISTER_X, &denom.Imag, &numer.Imag)) {
    return;
  }

  // numer = 1 + (a + ib)
  realAdd(&denom.Imag, const_1, &numer.Real, &ctxtReal39);

  // denom = 1 - (a + ib)
  realSubtract(const_1, &denom.Imag, &denom.Real, &ctxtReal39);
  realMinus(&numer.Imag, &denom.Imag, &ctxtReal39);

  // numer = (1 + (a + ib)) / (1 - (a + ib)
  divComplexComplex(&numer, &denom, &numer, &ctxtReal39);

  // numer = ln((1 + (a + ib)) / (1 - (a + ib))
  lnComplex(&numer, &numer, &ctxtReal39);

  // 1/2 * ln((1 + (a + ib)) / (1 - (a + ib))
  realMultiply(&numer.Real, const_1on2, &numer.Real, &ctxtReal39);
  realMultiply(&numer.Imag, const_1on2, &numer.Imag, &ctxtReal39);

  convertComplexToResultRegister(CPLX(numer), REGISTER_X);
}


static void arctanhReal(void) {
  real_t x;
  const real_t *r = &x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsZero(&x)) {
    r = const_0;
  }
  else {
    if(realCompareEqual(&x, const_1)) {
      if(getSystemFlag(FLAG_SPCRES)) {
        r = const_plusInfinity;
      }
      else {
        displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function arctanhReal:", "X = 1", "and DANGER flag is not set!", NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        return;
       }
    }
    else if(realCompareEqual(&x, const__1)) {
      if(getSystemFlag(FLAG_SPCRES)) {
        r = const_minusInfinity;
      }
      else {
        displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function arctanhReal:", "X = -1", "and DANGER flag is not set!", NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        return;
       }
    }
    else {
      if(realCompareAbsGreaterThan(&x, const_1)) {
        if(getFlag(FLAG_CPXRES)) {
          arctanhCplx();
          return;
        }
        else if(getSystemFlag(FLAG_SPCRES)) {
          r = const_NaN;
        }
        else {
          displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
          #if (EXTRA_INFO_ON_CALC_ERROR == 1)
            moreInfoOnError("In function arctanhReal:", "|X| > 1", "and CPXRES is not set!", NULL);
          #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
          return;
        }
      }
      else {
        WP34S_ArcTanh(&x, &x, &ctxtReal39);
      }
    }
  }
  convertRealToResultRegister(r, REGISTER_X, amNone);
}


/********************************************//**
 * \brief regX ==> regL and arctanh(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnArctanh(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&arctanhReal, &arctanhCplx);
}
