// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file ln.c
 ***********************************************/

#include "c47.h"




void lnComplex(const real_t *real, const real_t *imag, real_t *lnReal, real_t *lnImag, realContext_t *realContext) {
  if(realIsZero(real) && realIsZero(imag)) {
    realSetMinusInfinity(lnReal);
    realSetZero(lnImag);
  }
  else {
    realRectangularToPolar(real, imag, lnReal, lnImag, realContext);
    WP34S_Ln(lnReal, lnReal, realContext);
  }
}


void lnComplexDirect(const real_t *real, const real_t *imag, real_t *lnReal,
                     real_t *lnImag) {
  REAL_T_PTR(a, 75);
  REAL_T_PTR(b, 75);

  realCopy(real, a);
  realCopy(imag, b);
  realRectangularToPolar(a, b, lnReal, lnImag, &ctxtReal39);
  if(realCompareGreaterThan(lnReal, const_1on2) && realCompareLessThan(lnReal, const_2)) {
    realContext_t nearUnitContext = ctxtReal75;
    if(realCompareAbsLessThan(a, b)) {
      realSubtract(b, const_1, lnReal, &nearUnitContext);
      realAdd(b, const_1, b, &nearUnitContext);
      realMultiply(lnReal, b, lnReal, &nearUnitContext);
      realFMA(a, a, lnReal, lnReal, &nearUnitContext);
    }
    else {
      realSubtract(a, const_1, lnReal, &nearUnitContext);
      realAdd(a, const_1, a, &nearUnitContext);
      realMultiply(lnReal, a, lnReal, &nearUnitContext);
      realFMA(b, b, lnReal, lnReal, &nearUnitContext);
    }
    WP34S_Ln1P(lnReal, lnReal, &nearUnitContext);
    realMultiply(lnReal, const_1on2, lnReal, &nearUnitContext);
  }
  else {
    WP34S_Ln(lnReal, lnReal, &ctxtReal39);
  }
}



/**********************************************************************
 * In all the functions below:
 * if X is a number then X = a + ib
 * The variables a and b are used for intermediate calculations
 ***********************************************************************/

void lnReal(void) {
  real_t x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsZero(&x)) {
    if(getSystemFlag(FLAG_SPCRES)) {
      realSetMinusInfinity(&x);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function lnReal:", "cannot calculate Ln(0)", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else if(realIsInfinite(&x)) {
    if(!getSystemFlag(FLAG_SPCRES)) {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function lnReal:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input of ln when flag SPCRES is not set", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
    else if(realIsPositive(&x)) {
      realSetPlusInfinity(&x);
    }
    else if(getFlag(FLAG_CPXRES)) {
      convertComplexToResultRegister(const_plusInfinity, const39_pi, REGISTER_X);
      return;
    }
    else {
      realSetNaN(&x);
    }
  }
  else {
    if(realIsPositive(&x)) {
      WP34S_Ln(&x, &x, &ctxtReal39);
     }
    else if(getFlag(FLAG_CPXRES)) {
      realSetPositiveSign(&x);
      WP34S_Ln(&x, &x, &ctxtReal39);
      convertComplexToResultRegister(&x, const39_pi, REGISTER_X);
      return;
    }
    else if(getSystemFlag(FLAG_SPCRES)) {
      realSetNaN(&x);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function lnReal:", "cannot calculate Ln of a negative number when CPXRES is not set!", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}


void lnCplx(void) {
  real_t xReal, xImag;
  REAL_T_PTR(resultReal, 75);
  REAL_T_PTR(resultImag, 39);

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag)) {
    return;
  }

  if(realIsZero(&xReal) && realIsZero(&xImag) && !getSystemFlag(FLAG_SPCRES)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function lnCplx:", "cannot calculate Ln(0)", NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    return;
  }

  lnComplexDirect(&xReal, &xImag, resultReal, resultImag);
  convertComplexToResultRegister(resultReal, resultImag, REGISTER_X);
}


/********************************************//**
 * \brief regX ==> regL and ln(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnLn(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&lnReal, &lnCplx);
}
