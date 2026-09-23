// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file lnbeta.c
 ***********************************************/

#include "c47.h"


/*
 * This function checks argument for LnGamma function.
 * Returns true if function can be calculated, false otherwise. In case of error the function sets the appropriate value
 * into REGISTER_X and display the error message.
 */
#define RESULT_TYPE_UNKNOWN 0
#define RESULT_TYPE_REAL    1
#define RESULT_TYPE_COMPLEX 2

static bool_t _checkLnGammaArgs(int8_t *resultType, real_t *xReal, realContext_t *realContext) {
  bool_t result = true;
  *resultType = RESULT_TYPE_UNKNOWN;

  if(realIsInfinite(xReal)) {
    if(!getSystemFlag(FLAG_SPCRES)) {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
      EXTRA_INFO_MESSAGE("_checkLnGammaArgs", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input of lnbeta when flag SPCRES is not set");
    }
    else {
      realToReal34((realIsPositive(xReal) ? const_plusInfinity : const_NaN), REGISTER_REAL34_DATA(REGISTER_X));
    }

    result = false;
  }
  else if(realCompareLessEqual(xReal, const_0)) { // x <= 0
    if(realIsAnInteger(xReal)) {
      if(!getSystemFlag(FLAG_SPCRES)) {
        displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
        EXTRA_INFO_MESSAGE("_checkLnGammaArgs", "cannot use a negative integer as X input of lnbeta when flag SPCRES is not set");
      }
      else {
        reallocateRegister(REGISTER_X, dtReal34, 0, amNone);
        convertRealToReal34ResultRegister(const_NaN, REGISTER_X);
      }

      result = false;
    }
    else { // x is negative and not an integer
      real_t tmp;

      realMinus(xReal, &tmp, realContext); // tmp = -x
      WP34S_Mod(&tmp, const_2, &tmp, realContext); // tmp = ?

      if(realCompareGreaterThan(&tmp, const_1)) { // the result is a real
          *resultType = RESULT_TYPE_REAL;
      }
      else { // the result is a complex
        if(getFlag(FLAG_CPXRES)) {
          *resultType = RESULT_TYPE_COMPLEX;
        }
        else { // Domain error
          displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE);
          EXTRA_INFO_MESSAGE("_checkLnGammaArgs", "cannot use a as X input of lnbeta if gamma(X)<0 when flag I is not set");
          result = false;
        }
      }
    }
  }
  else {
      *resultType = RESULT_TYPE_REAL;
  }

  return result;
}



static void _lnGammaReal(real_t *xReal, real_t *rReal, realContext_t *realContext) {
  WP34S_LnGamma(xReal, rReal, realContext);
}



static void _lnGammaComplex(real_t *xReal, cplx_t *r, realContext_t *realContext) {
  realCopy(xReal, &r->Imag);
  WP34S_Gamma(xReal, xReal, realContext);
  realSetPositiveSign(xReal);
  WP34S_Ln(xReal, xReal, realContext);
  realCopy(xReal, &r->Real);
  realToIntegralValue(&r->Imag, &r->Imag, DEC_ROUND_FLOOR, realContext);
  realMultiply(&r->Imag, const39_pi, &r->Imag, realContext);
}



#if defined(OPTION_ZETA_BETA)
static void _lnBetaComplex(cplx_t *x, cplx_t *y, cplx_t *r, realContext_t *realContext) {
  // LnBeta(x, y) := LnGamma(x) + LnGamma(y) - LnGamma(x+y)
  cplx_t t;

  complexLnGamma(x, &t, realContext);                        // t = LnGamma(x)
  complexLnGamma(y, r, realContext);                         // r = LnGamma(y)

  realAdd(&r->Real, &t.Real, &r->Real, realContext); // r = LnGamma(x) + LnGamma(y)
  realAdd(&r->Imag, &t.Imag, &r->Imag, realContext);

  realAdd(&x->Real, &y->Real, &t.Real, realContext); // t = x + y
  realAdd(&x->Imag, &y->Imag, &t.Imag, realContext);

  complexLnGamma(&t, &t, realContext);                         // t = LnGamma(x + y);

  realSubtract(&r->Real, &t.Real, &r->Real, realContext); // r = LnGamma(x) + LnGamma(y) - LnGamma(x + y);
  realSubtract(&r->Imag, &t.Imag, &r->Imag, realContext);
}
#endif // OPTION_ZETA_BETA



static bool_t _lnBetaReal(real_t *xReal, real_t *yReal, cplx_t *r, realContext_t *realContext) {
  int8_t xflag, yflag, sflag;

  realAdd(xReal, yReal, &r->Real, realContext);  // r = x+y

  if(_checkLnGammaArgs(&xflag, xReal, realContext) && _checkLnGammaArgs(&yflag, yReal, realContext) && _checkLnGammaArgs(&sflag, &r->Real, realContext)) {
    cplx_t gx;              // LnGamma(x)
    cplx_t gy;              // LnGamma(y)
    cplx_t gs;              // LnGamma(x+y)

    if(xflag==RESULT_TYPE_REAL) {
      _lnGammaReal(xReal, &gx.Real, realContext);
      realSetZero(&gx.Imag);
    }
    else {
      _lnGammaComplex(xReal, &gx, realContext);
    }

    if(yflag==RESULT_TYPE_REAL) {
      _lnGammaReal(yReal, &gy.Real, realContext);
      realSetZero(&gy.Imag);
    }
    else {
      _lnGammaComplex(yReal, &gy, realContext);
    }

    if(sflag==RESULT_TYPE_REAL) {
      _lnGammaReal(&r->Real, &gs.Real, realContext);
      realSetZero(&gs.Imag);
    }
    else {
      _lnGammaComplex(&r->Real, &gs, realContext);
    }

    realAdd(&gx.Real, &gy.Real, &r->Real, realContext); // r = LnGamma(x) + LnGamma(y)
    realAdd(&gx.Imag, &gy.Imag, &r->Imag, realContext);

    realSubtract(&r->Real, &gs.Real, &r->Real, realContext); // r = LnGamma(x) + LnGamma(y) - LnGamma(x+y)
    realSubtract(&r->Imag, &gs.Imag, &r->Imag, realContext);

    return true;
  }

  return false;
}


// Deliberately outside OPTION_ZETA_BETA, which gates only the LN-beta key: the F distribution calls this from f.c, and WP34S_betai in wp34s.c calls it too.
// Gating it would leave both calling an empty function, the way erfc did before it went with OPTION_DIST_NORMAL. _lnBetaReal and the LnGamma helpers it
// reaches stay outside for the same reason. Only _lnBetaComplex, which nothing but the key uses, sits inside the option.
void LnBeta(const real_t *x, const real_t *y, real_t *res, realContext_t *realContext) {
  cplx_t r;
  real_t xx, yy;

  realCopy(x, &xx);
  realCopy(y, &yy);
  if(_lnBetaReal(&xx, &yy, &r, realContext) && realIsZero(&r.Imag)) {
    realCopy(&r.Real, res);
  }
  else {
    realSetNaN(res);
  }
}


#if defined(OPTION_ZETA_BETA)
static void lnbetaReal(void) {
  real_t x, y;
  cplx_t r;

  if(getRegisterAsReal(REGISTER_X, &x) && getRegisterAsReal(REGISTER_Y, &y)) {
    if(_lnBetaReal(&x, &y, &r, &ctxtReal39)) {
      if(realIsZero(&r.Imag)) {
        convertRealToResultRegister(&r.Real, REGISTER_X, amNone);
      }
      else {
        convertComplexToResultRegister(&r, REGISTER_X);
      }
    }
  }
}

static void lnbetaCplx(void)  {
  cplx_t x, y, r;

  if(getRegisterAsComplex(REGISTER_X, &x) && getRegisterAsComplex(REGISTER_Y, &y)) {
    _lnBetaComplex(&x, &y, &r, &ctxtReal39);
    convertComplexToResultRegister(&r, REGISTER_X);
  }
}
#endif // OPTION_ZETA_BETA

/********************************************//**
 * \brief regX ==> regL and lnBeta(regX, RegY) ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter uint16_t
 * \return void
 ***********************************************/
void fnLnBeta(uint16_t unusedButMandatoryParameter) {
#if defined(OPTION_ZETA_BETA)
    processRealComplexDyadicFunction(&lnbetaReal, &lnbetaCplx);
#endif // OPTION_ZETA_BETA
}
