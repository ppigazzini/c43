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

  realRectangularToPolar(&xReal, &xImag, resultReal, resultImag, &ctxtReal39);
  if(realCompareGreaterThan(resultReal, const_1on2) && realCompareLessThan(resultReal, const_2)) {
    realContext_t nearUnitContext = ctxtReal75;
    // Factoring the component with greater magnitude keeps its offset from one in working precision, while the other component contributes its square directly.
    if(realCompareAbsLessThan(&xReal, &xImag)) {
      realSubtract(&xImag, const_1, resultReal, &nearUnitContext);
      realAdd(&xImag, const_1, &xImag, &nearUnitContext);
      realMultiply(resultReal, &xImag, resultReal, &nearUnitContext);
      realFMA(&xReal, &xReal, resultReal, resultReal, &nearUnitContext);
    }
    else {
      realSubtract(&xReal, const_1, resultReal, &nearUnitContext);
      realAdd(&xReal, const_1, &xReal, &nearUnitContext);
      realMultiply(resultReal, &xReal, resultReal, &nearUnitContext);
      realFMA(&xImag, &xImag, resultReal, resultReal, &nearUnitContext);
    }
    WP34S_Ln1P(resultReal, resultReal, &nearUnitContext);
    realMultiply(resultReal, const_1on2, resultReal, &nearUnitContext);
  }
  else {
    WP34S_Ln(resultReal, resultReal, &ctxtReal39);   // Ln(0) gives -inf + 0i in there
  }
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
