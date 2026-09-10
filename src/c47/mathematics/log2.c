// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

#include "c47.h"

static void log2LonI(void) {
  logxyLonI(const39_ln2);
}

static void log2ShoI(void) {
  *(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)) = WP34S_intLog2(*(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)));
}

static void log2Real(void) {
  logxyReal(const39_ln2);
}

static void log2Cplx(void) {
  REAL_T_PTR(a, 75);
  REAL_T_PTR(b, 75);
  REAL_T_PTR(resultReal, 75);
  REAL_T_PTR(resultImag, 39);

  if(!getRegisterAsComplex(REGISTER_X, a, b)) {
    return;
  }

  if(realIsZero(a) && realIsZero(b)) {
    if(getSystemFlag(FLAG_SPCRES)) {
      realSetMinusInfinity(resultReal);
      realSetZero(resultImag);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function log2Cplx:", "cannot calculate log2(0)", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else {
    realRectangularToPolar(a, b, resultReal, resultImag, &ctxtReal39);
    if(realCompareGreaterThan(resultReal, const_1on2) && realCompareLessThan(resultReal, const_2)) {
      realContext_t nearUnitContext = ctxtReal75;
      // Factoring the component with greater magnitude keeps its offset from one in working precision, while the other component contributes its square directly.
      if(realCompareAbsLessThan(a, b)) {
        realSubtract(b, const_1, resultReal, &nearUnitContext);
        realAdd(b, const_1, b, &nearUnitContext);
        realMultiply(resultReal, b, resultReal, &nearUnitContext);
        realFMA(a, a, resultReal, resultReal, &nearUnitContext);
      }
      else {
        realSubtract(a, const_1, resultReal, &nearUnitContext);
        realAdd(a, const_1, a, &nearUnitContext);
        realMultiply(resultReal, a, resultReal, &nearUnitContext);
        realFMA(b, b, resultReal, resultReal, &nearUnitContext);
      }
      WP34S_Ln1P(resultReal, resultReal, &nearUnitContext);
      realMultiply(resultReal, const_1on2, resultReal, &nearUnitContext);
      realDivide(resultReal, const39_ln2, resultReal, &nearUnitContext);
    }
    else {
      WP34S_Ln(resultReal, resultReal, &ctxtReal39);
      realDivide(resultReal, const39_ln2, resultReal, &ctxtReal39);
    }
    realDivide(resultImag, const39_ln2, resultImag, &ctxtReal39);
  }
  convertComplexToResultRegister(resultReal, resultImag, REGISTER_X);
}

/********************************************//**
 * \brief regX ==> regL and log2(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnLog2(uint16_t unusedButMandatoryParameter) {
  processIntRealComplexMonadicFunction(&log2Real, &log2Cplx, &log2ShoI, &log2LonI);
}
