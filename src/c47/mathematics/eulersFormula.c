// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file eulersFormula.c
 ***********************************************/

#include "c47.h"

void eulersFormula(const cplx_t *in, cplx_t *out, realContext_t *ctxt) {
  cplx_t z;

  mulComplexi(in, &z);
  expComplex(&z, out, ctxt);
}

static void eulersFormulaCplx(void) {
  cplx_t z;

  if(!getRegisterAsComplex(REGISTER_X, CPLX(z))) {
    return;
  }

  if( (realIsInfinite(&z.Real) || (realIsInfinite(&z.Imag))) ) {
    if(!getSystemFlag(FLAG_SPCRES)) {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function eulersFormulaCplx:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as real or imag X input when flag SPCRES is not set", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return;
    }
    convertComplexToResultRegister(const_NaN, const_NaN, REGISTER_X);
    goto end;
  }

  eulersFormula(&z, &z, &ctxtReal39);
  convertComplexToResultRegister(CPLX(z), REGISTER_X);

end:
  fnSetFlag(FLAG_CPXRES);
  fnRefreshState();
}

static void eulersFormulaReal(void) {
  cplx_t c;
  angularMode_t xAngularMode;
  const uint32_t type = getRegisterDataType(REGISTER_X);

  if(!getRegisterAsReal(REGISTER_X, &c.Real)) {
    return;
  }

  if(realIsInfinite(&c.Real) && !getSystemFlag(FLAG_SPCRES)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function eulersFormulaReal:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input when flag SPCRES is not set", NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    return;
  }

  if(type == dtReal34) {
    xAngularMode = getRegisterAngularMode(REGISTER_X);
    if(xAngularMode != amNone) {
      convertAngleFromTo(&c.Real, xAngularMode, amRadian, &ctxtReal39);
    }
  }

  realSetZero(&c.Imag);
  eulersFormula(&c, &c, &ctxtReal39);

  convertComplexToResultRegister(CPLX(c), REGISTER_X);
  fnSetFlag(FLAG_CPXRES);
  fnRefreshState();
}

void fnEulersFormula(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&eulersFormulaReal, &eulersFormulaCplx);
}
