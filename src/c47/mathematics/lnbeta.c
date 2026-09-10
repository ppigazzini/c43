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


static void lanczosSumReal(const real_t *x, real_t *sum, realContext_t *realContext) {
  real_t denominator, twentyEight, term;
  int k;

  realSetZero(sum);
  int32ToReal(28, &twentyEight);
  realAdd(x, &twentyEight, &denominator, realContext);
  for(k = 28; k >= 0; k--) {
    realDivide((real_t *)(((uint8_t *)const75_gammaC01) + k * REAL_SIZE_IN_BYTES(75)), &denominator, &term, realContext);
    realAdd(sum, &term, sum, realContext);
    realSubtract(&denominator, const_1, &denominator, realContext);
  }
  realAdd(sum, const75_gammaC00, sum, realContext);
}


static void lanczosSumRatioReal(const real_t *a, const real_t *b, const real_t *sumAB, real_t *res, realContext_t *realContext) {
  real_t coefficientA, denominatorB, denominatorSum, product, sumLanczos, term, twentyEight;
  int k;

  lanczosSumReal(sumAB, &sumLanczos, realContext);
  realSetZero(res);
  int32ToReal(28, &twentyEight);
  realAdd(b, &twentyEight, &denominatorB, realContext);
  for(k = 28; k >= 0; k--) {
    realAdd(&denominatorB, a, &denominatorSum, realContext);
    realMultiply(&denominatorB, &denominatorSum, &product, realContext);
    realMultiply((real_t *)(((uint8_t *)const75_gammaC01) + k * REAL_SIZE_IN_BYTES(75)), a, &coefficientA, realContext);
    realDivide(&coefficientA, &product, &term, realContext);
    realAdd(res, &term, res, realContext);
    realSubtract(&denominatorB, const_1, &denominatorB, realContext);
  }
  realDivide(res, &sumLanczos, res, realContext);
  WP34S_Ln1P(res, res, realContext);
}


/*
 * Positive real log-Beta evaluated as one Lanczos expression. Labelling the
 * smaller argument a and the larger one b changes the three central logarithms
 * to terms containing log1p(a/(b+h)). The Lanczos-sum quotient is formed from
 * its termwise difference, so neither part depends on retaining a in a+b.
 */
void C47_LnBetaPositiveReal(const real_t *x, const real_t *y, real_t *res) {
  real_t a, b, logA, logRa, logRb, logRatio, ra, rb, sumAB, t, u;
  realContext_t *realContext = &ctxtReal75;

  if(realIsAnInteger(x) && realCompareLessEqual(x, const_205)) {
    bool_t error;
    int n = realToInt32C47(x, &error);

    WP34S_Gamma(x, &t, realContext);
    WP34S_Ln(&t, res, realContext);
    WP34S_Ln(y, &t, realContext);
    realMultiply(x, &t, &t, realContext);
    realSubtract(res, &t, res, realContext);
    for(int k = 1; k < n; k++) {
      int32ToReal(k, &t);
      realDivide(&t, y, &t, realContext);
      WP34S_Ln1P(&t, &t, realContext);
      realSubtract(res, &t, res, realContext);
    }
    return;
  }
  if(realIsAnInteger(y) && realCompareLessEqual(y, const_205)) {
    C47_LnBetaPositiveReal(y, x, res);
    return;
  }

  if(realCompareLessEqual(x, y)) {
    realCopy(x, &a);
    realCopy(y, &b);
  }
  else {
    realCopy(y, &a);
    realCopy(x, &b);
  }

  if(realCompareEqual(&a, const_1)) {
    WP34S_Ln(&b, res, realContext);
    realChangeSign(res);
    return;
  }

  realAdd(&a, &b, &sumAB, realContext);

  lanczosSumReal(&a, &logA, realContext);
  WP34S_Ln(&logA, &logA, realContext);
  lanczosSumRatioReal(&a, &b, &sumAB, &logRatio, realContext);

  realAdd(&a, const_gammaRm1, &ra, realContext);
  realAdd(&b, const_gammaRm1, &rb, realContext);
  WP34S_Ln(&ra, &logRa, realContext);
  WP34S_Ln(&rb, &logRb, realContext);

  realSubtract(&a, const_1on2, &t, realContext);
  realMultiply(&t, &logRa, &t, realContext);
  realAdd(&logA, &logRatio, res, realContext);
  realAdd(res, &t, res, realContext);

  realMultiply(&a, &logRb, &t, realContext);
  realSubtract(res, &t, res, realContext);

  realDivide(&a, &rb, &u, realContext);
  WP34S_Ln1P(&u, &u, realContext);
  realSubtract(&sumAB, const_1on2, &t, realContext);
  realMultiply(&t, &u, &t, realContext);
  realSubtract(res, &t, res, realContext);
  realSubtract(res, const_gammaRm1, res, realContext);
}


static void lanczosSumComplex(const real_t *zReal, const real_t *zImag, real_t *sumReal, real_t *sumImag, realContext_t *realContext) {
  real_t denominatorReal, denominatorImag, termReal, termImag, twentyEight;
  int k;

  realSetZero(sumReal);
  realSetZero(sumImag);
  int32ToReal(28, &twentyEight);
  realAdd(zReal, &twentyEight, &denominatorReal, realContext);
  realCopy(zImag, &denominatorImag);
  for(k = 28; k >= 0; k--) {
    divRealComplex((real_t *)(((uint8_t *)const75_gammaC01) + k * REAL_SIZE_IN_BYTES(75)), &denominatorReal, &denominatorImag, &termReal, &termImag, realContext);
    realAdd(sumReal, &termReal, sumReal, realContext);
    realAdd(sumImag, &termImag, sumImag, realContext);
    realSubtract(&denominatorReal, const_1, &denominatorReal, realContext);
  }
  realAdd(sumReal, const75_gammaC00, sumReal, realContext);
}


static void lanczosSumRatioComplex(const real_t *aReal, const real_t *aImag, const real_t *bReal, const real_t *bImag,
                                   const real_t *sumReal, const real_t *sumImag, real_t *resReal, real_t *resImag,
                                   realContext_t *realContext) {
  real_t coefficientAReal, coefficientAImag, denominatorBReal, denominatorBImag, denominatorSumReal, denominatorSumImag;
  real_t productReal, productImag, sumLanczosReal, sumLanczosImag, termReal, termImag, twentyEight;
  int k;

  lanczosSumComplex(sumReal, sumImag, &sumLanczosReal, &sumLanczosImag, realContext);
  realSetZero(resReal);
  realSetZero(resImag);
  int32ToReal(28, &twentyEight);
  realAdd(bReal, &twentyEight, &denominatorBReal, realContext);
  realCopy(bImag, &denominatorBImag);
  for(k = 28; k >= 0; k--) {
    realAdd(&denominatorBReal, aReal, &denominatorSumReal, realContext);
    realAdd(&denominatorBImag, aImag, &denominatorSumImag, realContext);
    mulComplexComplex(&denominatorBReal, &denominatorBImag, &denominatorSumReal, &denominatorSumImag, &productReal, &productImag, realContext);
    realMultiply((real_t *)(((uint8_t *)const75_gammaC01) + k * REAL_SIZE_IN_BYTES(75)), aReal, &coefficientAReal, realContext);
    realMultiply((real_t *)(((uint8_t *)const75_gammaC01) + k * REAL_SIZE_IN_BYTES(75)), aImag, &coefficientAImag, realContext);
    divComplexComplex(&coefficientAReal, &coefficientAImag, &productReal, &productImag, &termReal, &termImag, realContext);
    realAdd(resReal, &termReal, resReal, realContext);
    realAdd(resImag, &termImag, resImag, realContext);
    realSubtract(&denominatorBReal, const_1, &denominatorBReal, realContext);
  }
  divComplexComplex(resReal, resImag, &sumLanczosReal, &sumLanczosImag, resReal, resImag, realContext);
  lnP1Complex(resReal, resImag, resReal, resImag, realContext);
}


void C47_LnBetaPositiveComplex(const real_t *xReal, const real_t *xImag, const real_t *yReal, const real_t *yImag,
                               real_t *resReal, real_t *resImag) {
  real_t aReal, aImag, bReal, bImag, logAReal, logAImag, logRatioReal, logRatioImag, magnitudeX, magnitudeY;
  real_t logRaReal, logRaImag, logRbReal, logRbImag, raReal, rbReal, sumReal, sumImag, tReal, tImag, uReal, uImag;
  realContext_t *realContext = &ctxtReal75;

  if(realIsZero(xImag) && realIsAnInteger(xReal) && realCompareLessEqual(xReal, const_205)) {
    bool_t error;
    int n = realToInt32C47(xReal, &error);

    WP34S_Gamma(xReal, &tReal, realContext);
    WP34S_Ln(&tReal, resReal, realContext);
    realSetZero(resImag);
    lnComplex(yReal, yImag, &tReal, &tImag, realContext);
    realMultiply(xReal, &tReal, &tReal, realContext);
    realMultiply(xReal, &tImag, &tImag, realContext);
    realSubtract(resReal, &tReal, resReal, realContext);
    realSubtract(resImag, &tImag, resImag, realContext);
    for(int k = 1; k < n; k++) {
      int32ToReal(k, &tReal);
      divRealComplex(&tReal, yReal, yImag, &uReal, &uImag, realContext);
      lnP1Complex(&uReal, &uImag, &uReal, &uImag, realContext);
      realSubtract(resReal, &uReal, resReal, realContext);
      realSubtract(resImag, &uImag, resImag, realContext);
    }
    return;
  }
  if(realIsZero(yImag) && realIsAnInteger(yReal) && realCompareLessEqual(yReal, const_205)) {
    C47_LnBetaPositiveComplex(yReal, yImag, xReal, xImag, resReal, resImag);
    return;
  }

  complexMagnitude(xReal, xImag, &magnitudeX, realContext);
  complexMagnitude(yReal, yImag, &magnitudeY, realContext);
  if(realCompareLessEqual(&magnitudeX, &magnitudeY)) {
    realCopy(xReal, &aReal);
    realCopy(xImag, &aImag);
    realCopy(yReal, &bReal);
    realCopy(yImag, &bImag);
  }
  else {
    realCopy(yReal, &aReal);
    realCopy(yImag, &aImag);
    realCopy(xReal, &bReal);
    realCopy(xImag, &bImag);
  }

  if(realCompareEqual(&aReal, const_1) && realIsZero(&aImag)) {
    lnComplex(&bReal, &bImag, resReal, resImag, realContext);
    realChangeSign(resReal);
    realChangeSign(resImag);
    return;
  }

  realAdd(&aReal, &bReal, &sumReal, realContext);
  realAdd(&aImag, &bImag, &sumImag, realContext);

  lanczosSumComplex(&aReal, &aImag, &logAReal, &logAImag, realContext);
  lnComplex(&logAReal, &logAImag, &logAReal, &logAImag, realContext);
  lanczosSumRatioComplex(&aReal, &aImag, &bReal, &bImag, &sumReal, &sumImag, &logRatioReal, &logRatioImag, realContext);

  realAdd(&aReal, const_gammaRm1, &raReal, realContext);
  realAdd(&bReal, const_gammaRm1, &rbReal, realContext);
  lnComplex(&raReal, &aImag, &logRaReal, &logRaImag, realContext);
  lnComplex(&rbReal, &bImag, &logRbReal, &logRbImag, realContext);

  realSubtract(&aReal, const_1on2, &tReal, realContext);
  mulComplexComplex(&tReal, &aImag, &logRaReal, &logRaImag, resReal, resImag, realContext);
  realAdd(resReal, &logAReal, resReal, realContext);
  realAdd(resImag, &logAImag, resImag, realContext);
  realAdd(resReal, &logRatioReal, resReal, realContext);
  realAdd(resImag, &logRatioImag, resImag, realContext);

  mulComplexComplex(&aReal, &aImag, &logRbReal, &logRbImag, &tReal, &tImag, realContext);
  realSubtract(resReal, &tReal, resReal, realContext);
  realSubtract(resImag, &tImag, resImag, realContext);

  divComplexComplex(&aReal, &aImag, &rbReal, &bImag, &uReal, &uImag, realContext);
  lnP1Complex(&uReal, &uImag, &uReal, &uImag, realContext);
  realSubtract(&sumReal, const_1on2, &tReal, realContext);
  realCopy(&sumImag, &tImag);
  mulComplexComplex(&tReal, &tImag, &uReal, &uImag, &tReal, &tImag, realContext);
  realSubtract(resReal, &tReal, resReal, realContext);
  realSubtract(resImag, &tImag, resImag, realContext);
  realSubtract(resReal, const_gammaRm1, resReal, realContext);
}

static bool_t _checkLnGammaArgs(int8_t *resultType, real_t *xReal, realContext_t *realContext) {
  bool_t result = true;
  *resultType = RESULT_TYPE_UNKNOWN;

  if(realIsInfinite(xReal)) {
    if(!getSystemFlag(FLAG_SPCRES)) {
      displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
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
        displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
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
          displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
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



static void _lnGammaComplex(real_t *xReal, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  realCopy(xReal, rImag);
  WP34S_Gamma(xReal, xReal, realContext);
  realSetPositiveSign(xReal);
  WP34S_Ln(xReal, xReal, realContext);
  realCopy(xReal, rReal);
  realToIntegralValue(rImag, rImag, DEC_ROUND_FLOOR, realContext);
  realMultiply(rImag, const39_pi, rImag, realContext);
}



#if defined(OPTION_ZETA_BETA)
static void lnGammaComplexWide(const real_t *xReal, const real_t *xImag, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  if(realContext->digits <= 39 || realIsZero(xImag)) {
    complexLnGamma(xReal, xImag, rReal, rImag, realContext);
  }
  else {
    real_t referenceReal, referenceImag, turns;

    complexLnGamma(xReal, xImag, &referenceReal, &referenceImag, &ctxtReal39);
    WP34S_ComplexLnGamma(xReal, xImag, rReal, rImag, realContext);
    realSubtract(&referenceImag, rImag, &turns, realContext);
    realDivide(&turns, const75_2pi, &turns, realContext);
    realToIntegralValue(&turns, &turns, DEC_ROUND_HALF_EVEN, realContext);
    realFMA(const75_2pi, &turns, rImag, rImag, realContext);
  }
}


static void lnBetaComplexDirect(real_t *xReal, real_t *xImag, real_t *yReal, real_t *yImag, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  real_t tReal, tImag;

  lnGammaComplexWide(xReal, xImag, &tReal, &tImag, realContext); // t = LnGamma(x)
  lnGammaComplexWide(yReal, yImag, rReal, rImag, realContext);   // r = LnGamma(y)

  realAdd(rReal, &tReal, rReal, realContext); // r = LnGamma(x) + LnGamma(y)
  realAdd(rImag, &tImag, rImag, realContext);

  realAdd(xReal, yReal, &tReal, realContext); // t = x + y
  realAdd(xImag, yImag, &tImag, realContext);

  lnGammaComplexWide(&tReal, &tImag, &tReal, &tImag, realContext); // t = LnGamma(x + y);

  realSubtract(rReal, &tReal, rReal, realContext); // r = LnGamma(x) + LnGamma(y) - LnGamma(x + y);
  realSubtract(rImag, &tImag, rImag, realContext);
}


static void _lnBetaComplex(real_t *xReal, real_t *xImag, real_t *yReal, real_t *yImag, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  if(getSystemFlag(FLAG_SPCRES) && realIsZero(xImag) && realIsZero(yImag) &&
     ((realIsInfinite(xReal) && realIsPositive(xReal) && realCompareGreaterThan(yReal, const_0)) ||
      (realIsInfinite(yReal) && realIsPositive(yReal) && realCompareGreaterThan(xReal, const_0)))) {
    realSetMinusInfinity(rReal);
    realSetZero(rImag);
  }
  else if(realCompareGreaterThan(xReal, const_0) && realCompareGreaterThan(yReal, const_0) &&
     !realIsSpecial(xReal) && !realIsSpecial(xImag) && !realIsSpecial(yReal) && !realIsSpecial(yImag)) {
    real_t referenceReal, referenceImag, turns;

    C47_LnBetaPositiveComplex(xReal, xImag, yReal, yImag, rReal, rImag);
    lnBetaComplexDirect(xReal, xImag, yReal, yImag, &referenceReal, &referenceImag, &ctxtReal39);
    realSubtract(&referenceImag, rImag, &turns, realContext);
    realDivide(&turns, const75_2pi, &turns, realContext);
    realToIntegralValue(&turns, &turns, DEC_ROUND_HALF_EVEN, realContext);
    realFMA(const75_2pi, &turns, rImag, rImag, realContext);
  }
  else {
    lnBetaComplexDirect(xReal, xImag, yReal, yImag, rReal, rImag, realContext);
  }
}
#endif // OPTION_ZETA_BETA



static bool_t _lnBetaReal(real_t *xReal, real_t *yReal, real_t *rReal, real_t *rImag, realContext_t *realContext) {
  int8_t xflag, yflag, sflag;

  if((realIsInfinite(xReal) && realIsPositive(xReal) && realCompareGreaterThan(yReal, const_0)) ||
     (realIsInfinite(yReal) && realIsPositive(yReal) && realCompareGreaterThan(xReal, const_0))) {
    if(getSystemFlag(FLAG_SPCRES)) {
      realSetMinusInfinity(rReal);
      realSetZero(rImag);
      return true;
    }
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
    EXTRA_INFO_MESSAGE("_lnBetaReal", "cannot use positive infinity in lnbeta when flag SPCRES is not set");
    return false;
  }

  if(realCompareGreaterThan(xReal, const_0) && realCompareGreaterThan(yReal, const_0) && !realIsSpecial(xReal) && !realIsSpecial(yReal)) {
    C47_LnBetaPositiveReal(xReal, yReal, rReal);
    realSetZero(rImag);
    return true;
  }

  realAdd(xReal, yReal, rReal, realContext);  // r = x+y

  if(_checkLnGammaArgs(&xflag, xReal, realContext) && _checkLnGammaArgs(&yflag, yReal, realContext) && _checkLnGammaArgs(&sflag, rReal, realContext)) {
    real_t gxReal, gxImag;  // LnGamma(x)
    real_t gyReal, gyImag;  // LnGamma(y)
    real_t gsReal, gsImag;  // LnGamma(x+y)

    if(xflag==RESULT_TYPE_REAL) {
      _lnGammaReal(xReal, &gxReal, realContext);
      realSetZero(&gxImag);
    }
    else {
      _lnGammaComplex(xReal, &gxReal, &gxImag, realContext);
    }

    if(yflag==RESULT_TYPE_REAL) {
      _lnGammaReal(yReal, &gyReal, realContext);
      realSetZero(&gyImag);
    }
    else {
      _lnGammaComplex(yReal, &gyReal, &gyImag, realContext);
    }

    if(sflag==RESULT_TYPE_REAL) {
      _lnGammaReal(rReal, &gsReal, realContext);
      realSetZero(&gsImag);
    }
    else {
      _lnGammaComplex(rReal, &gsReal, &gsImag, realContext);
    }

    realAdd(&gxReal, &gyReal, rReal, realContext); // r = LnGamma(x) + LnGamma(y)
    realAdd(&gxImag, &gyImag, rImag, realContext);

    realSubtract(rReal, &gsReal, rReal, realContext); // r = LnGamma(x) + LnGamma(y) - LnGamma(x+y)
    realSubtract(rImag, &gsImag, rImag, realContext);

    return true;
  }

  return false;
}


// Deliberately outside OPTION_ZETA_BETA, which gates only the LN-beta key: the F distribution calls this from f.c, and WP34S_betai in wp34s.c calls it too.
// Gating it would leave both calling an empty function, the way erfc did before it went with OPTION_DIST_NORMAL. _lnBetaReal and the LnGamma helpers it
// reaches stay outside for the same reason. Only _lnBetaComplex, which nothing but the key uses, sits inside the option.
void LnBeta(const real_t *x, const real_t *y, real_t *res, realContext_t *realContext) {
  real_t rReal, rImag;
  real_t xx, yy;

  realCopy(x, &xx);
  realCopy(y, &yy);
  if(_lnBetaReal(&xx, &yy, &rReal, &rImag, realContext) && realIsZero(&rImag)) {
    realCopy(&rReal, res);
  }
  else {
    realSetNaN(res);
  }
}


#if defined(OPTION_ZETA_BETA)
static void lnbetaReal(void) {
  real_t x, y, rReal, rImag;

  if(getRegisterAsReal(REGISTER_X, &x) && getRegisterAsReal(REGISTER_Y, &y)) {
    if(_lnBetaReal(&x, &y, &rReal, &rImag, &ctxtReal75)) {
      if(realIsZero(&rImag)) {
        convertRealToResultRegister(&rReal, REGISTER_X, amNone);
      }
      else {
        convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
      }
    }
  }
}

static void lnbetaCplx(void)  {
  real_t xReal, xImag, yReal, yImag, rReal, rImag;

  if(getRegisterAsComplex(REGISTER_X, &xReal, &xImag) && getRegisterAsComplex(REGISTER_Y, &yReal, &yImag)) {
    _lnBetaComplex(&xReal, &xImag, &yReal, &yImag, &rReal, &rImag, &ctxtReal75);
    convertComplexToResultRegister(&rReal, &rImag, REGISTER_X);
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
