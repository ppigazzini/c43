// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file sinh.c
 ***********************************************/

#include "c47.h"

static void multiplyHyperbolicByTrig(const real_t *hyperbolic, const real_t *trigonometric, real_t *res) {
  if(!realIsInfinite(hyperbolic)) {
    realMultiply(hyperbolic, trigonometric, res, &ctxtReal39);
  }
  else if(realIsNaN(trigonometric)) {
    realSetNaN(res);
  }
  else if(realIsZero(trigonometric)) {
    realCopy(trigonometric, res);
    if(realIsNegative(hyperbolic)) {
      realChangeSign(res);
    }
  }
  else {
    realSetPlusInfinity(res);
    if(realIsNegative(hyperbolic) != realIsNegative(trigonometric)) {
      realSetNegativeSign(res);
    }
  }
}

void sinhCoshReal(trigType_t trigType) {
  real_t x;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsInfinite(&x) && !getSystemFlag(FLAG_SPCRES)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function sinhCoshReal:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input of sinh when flag SPCRES is not set", NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    return;
  }

  if(trigType == trigSin && !realIsZero(&x) && !realIsSpecial(&x) && realGetExponent(&x) < -18) {   // sinh x = x + x³/6 to 72 digits, above |x| by less than half a unit at 34 digits
    WP34S_TinyOddSeries(&x, const_6, true, &x, &ctxtReal75);
  }
  else if(trigType == trigSin) {
    WP34S_SinhCosh(&x, &x,   NULL, &ctxtReal39);
  }
  else {
    WP34S_SinhCosh(&x, NULL, &x,   &ctxtReal39);
  }

  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



void sinhCoshCplx(trigType_t trigType) {
  real_t a, b, sinha, cosha, sinb, cosb;

  if(!getRegisterAsComplex(REGISTER_X, &a, &b)) {
    return;
  }

  if(realIsInfinite(&a) && realIsSpecial(&b)) {
    const bool_t negative = realIsNegative(&a);

    realSetPlusInfinity(&a);
    if(trigType == trigSin && negative) {
      realSetNegativeSign(&a);
    }
    realSetNaN(&b);
  }
  else if(realIsZero(&a) && realIsSpecial(&b)) {
    if(trigType == trigSin) {
      realSetNaN(&b);
    }
    else {
      realCopy(&a, &b);
      realSetNaN(&a);
    }
  }
  else if(!(realIsNaN(&a) && realIsZero(&b))) {
    WP34S_SinhCosh(&a, &sinha, &cosha, &ctxtReal39);
    C47_WP34S_Cvt2RadSinCosTan(&b, amRadian, &sinb, &cosb, NULL, &ctxtReal39);

    if(trigType == trigSin) {
      // sinh(a + i b) = sinh(a) cos(b) + i cosh(a) sin(b)
      multiplyHyperbolicByTrig(&sinha, &cosb, &a);
      multiplyHyperbolicByTrig(&cosha, &sinb, &b);
    }
    else {
      // cosh(a + i b) = cosh(a) cos(b) + i sinh(a) sin(b)
      multiplyHyperbolicByTrig(&cosha, &cosb, &a);
      multiplyHyperbolicByTrig(&sinha, &sinb, &b);
    }
  }

  convertComplexToResultRegister(&a, &b, REGISTER_X);
}



static void sinhReal(void) {
  sinhCoshReal(trigSin);
}



static void sinhCplx(void) {
  sinhCoshCplx(trigSin);
}



/********************************************//**
 * \brief regX ==> regL and sinh(regX) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnSinh(uint16_t unusedButMandatoryParameter) {
  processRealComplexMonadicFunction(&sinhReal, &sinhCplx);
}
