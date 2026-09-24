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
  cplx_t x;
  cplx_t result;

  if(!getRegisterAsComplex(REGISTER_X, &x)) {
    return;
  }

  if(realIsZero(&x.Real) && realIsZero(&x.Imag)) {
    if(getSystemFlag(FLAG_SPCRES)) {
      realSetMinusInfinity(&result.Real);
      realSetZero(&result.Imag);
    }
    else {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function log2Cplx:", "cannot calculate log2(0)", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
  }
  else {
    realRectangularToPolar(&x, &result.Mag, &result.Arg, &ctxtReal39);
    if(realCompareGreaterThan(&result.Real, const_1on2) && realCompareLessThan(&result.Real, const_2)) {
      realContext_t nearUnitContext = ctxtReal75;
      // Factoring the component with greater magnitude keeps its offset from one in working precision, while the other component contributes its square directly.
      if(realCompareAbsLessThan(&x.Real, &x.Imag)) {
        realSubtract(&x.Imag, const_1, &result.Real, &nearUnitContext);
        realAdd(&x.Imag, const_1, &x.Imag, &nearUnitContext);
        realMultiply(&result.Real, &x.Imag, &result.Real, &nearUnitContext);
        realFMA(&x.Real, &x.Real, &result.Real, &result.Real, &nearUnitContext);
      }
      else {
        realSubtract(&x.Real, const_1, &result.Real, &nearUnitContext);
        realAdd(&x.Real, const_1, &x.Real, &nearUnitContext);
        realMultiply(&result.Real, &x.Real, &result.Real, &nearUnitContext);
        realFMA(&x.Imag, &x.Imag, &result.Real, &result.Real, &nearUnitContext);
      }
      WP34S_Ln1P(&result.Real, &result.Real, &nearUnitContext);
      realMultiply(&result.Real, const_1on2, &result.Real, &nearUnitContext);
      realDivide(&result.Real, const39_ln2, &result.Real, &nearUnitContext);
    }
    else {
      WP34S_Ln(&result.Real, &result.Real, &ctxtReal39);
      realDivide(&result.Real, const39_ln2, &result.Real, &ctxtReal39);
    }
    realDivide(&result.Imag, const39_ln2, &result.Imag, &ctxtReal39);
  }
  convertComplexToResultRegister(&result, REGISTER_X);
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
