// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file logistic.c
 ***********************************************/

#include "c47.h"

#if !defined(OPTION_DIST_B)
  void fnLogisticP     (uint16_t unusedButMandatoryParameter){}
  void fnLogisticL     (uint16_t unusedButMandatoryParameter){}
  void fnLogisticR     (uint16_t unusedButMandatoryParameter){}
  void fnLogisticI     (uint16_t unusedButMandatoryParameter){}

#else
  static bool_t logisticCheckDomain(bool_t registersValid, real_t *x, real_t *i, real_t *j, real_t *unusedThird, uint16_t unusedParameter) {
    if(!registersValid) {
      return false;
    }

    if(realIsSpecial(i) || realIsSpecial(j) || realIsZero(j) || realIsNegative(j)) {
      displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function logisticCheckDomain:", "parameters must be finite and " STD_sigma " > 0", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return false;
    }
    return true;
  }


  void fnLogisticP(uint16_t unusedButMandatoryParameter) {
    real_t val, mu, s, ans;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_M, &mu, REGISTER_S, &s, 0, NULL, 0, logisticCheckDomain)) {
      WP34S_Pdf_Logit(&val, &mu, &s, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }

  void fnLogisticL(uint16_t unusedButMandatoryParameter) {
    real_t val, mu, s, ans;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_M, &mu, REGISTER_S, &s, 0, NULL, 0, logisticCheckDomain)) {
      WP34S_Cdf_Logit(&val, &mu, &s, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }

  void fnLogisticR(uint16_t unusedButMandatoryParameter) {
    real_t val, mu, s, ans;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_M, &mu, REGISTER_S, &s, 0, NULL, 0, logisticCheckDomain)) {
      WP34S_Cdfu_Logit(&val, &mu, &s, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }

  void fnLogisticI(uint16_t unusedButMandatoryParameter) {
    real_t val, mu, s, ans;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_M, &mu, REGISTER_S, &s, 0, NULL, 0, logisticCheckDomain)) {
      if(realIsNaN(&val) || realCompareLessEqual(&val, const_0) || realCompareGreaterEqual(&val, const_1)) {
        if(getSystemFlag(FLAG_SPCRES)) {
          convertRealToResultRegister(const_NaN, REGISTER_X, amNone);
        }
        else {
          displayDomainErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
          #if (EXTRA_INFO_ON_CALC_ERROR == 1)
            moreInfoOnError("In function fnLogisticI:", "the argument must be 0 < x < 1", NULL, NULL);
          #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        }
        return;
      }
      WP34S_Qf_Logit(&val, &mu, &s, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }



  /********************************************//**
   * \brief Tests whether the location and scale define a logistic distribution.
   ***********************************************/
  static bool_t logisticParametersAreValid(const real_t *mu, const real_t *s) {
    return !realIsSpecial(mu) && !realIsSpecial(s) && !realIsZero(s) && !realIsNegative(s);
  }

  /********************************************//**
   * \brief Selects a forward calculation context from the exponential sensitivity.
   ***********************************************/
  static realContext_t *logisticForwardContext(const real_t *x, const real_t *mu, const real_t *s, real_t *standard, realContext_t *resultContext) {
    realContext_t *calculationContext = resultContext;

    realSubtract(x, mu, standard, calculationContext);
    realDivide(standard, s, standard, calculationContext);
    if(calculationContext->digits <= 39 && realCompareAbsGreaterThan(standard, const_100)) {
      calculationContext = &ctxtReal51;
      realSubtract(x, mu, standard, calculationContext);
      realDivide(standard, s, standard, calculationContext);
    }
    return calculationContext;
  }

  /********************************************//**
   * \brief Detects cancellation beyond a selected number of decimal places.
   ***********************************************/
  static bool_t logisticHasCancellation(const real_t *left, const real_t *right, const real_t *result, int32_t places) {
    int32_t inputExponent;

    if(realIsZero(left) || realIsZero(right) || realIsSpecial(result)) {
      return false;
    }
    if(realIsZero(result)) {
      return true;
    }
    inputExponent = max(realGetExponent(left), realGetExponent(right));
    return inputExponent - realGetExponent(result) > places;
  }

  /********************************************//**
   * \brief Computes a reduced natural logarithm at an extended precision.
   ***********************************************/
  static void logisticLnReduced(const real_t *x, real_t *res, realContext_t *realContext) {
    REAL_T_PTR(divisor, realContext->digits);
    REAL_T_PTR(factor, realContext->digits);
    REAL_T_PTR(previous, realContext->digits);
    REAL_T_PTR(square, realContext->digits);
    REAL_T_PTR(sum, realContext->digits);
    REAL_T_PTR(term, realContext->digits);
    REAL_T_PTR(z, realContext->digits);

    realCopy(x, z);
    realSetOne(factor);
    while(realCompareLessEqual(z, const39_root2on2) || realCompareGreaterEqual(z, const39_root2)) {
      realSquareRoot(z, z, realContext);
      realMultiply(factor, const_2, factor, realContext);
    }
    realSubtract(z, const_1, term, realContext);
    realAdd(z, const_1, sum, realContext);
    realDivide(term, sum, term, realContext);
    realMultiply(term, term, square, realContext);
    realCopy(term, sum);
    int32ToReal(3, divisor);
    for(int32_t n = 0; n < 1000; n++) {
      realMultiply(term, square, term, realContext);
      realDivide(term, divisor, z, realContext);
      realCopy(sum, previous);
      realAdd(sum, z, sum, realContext);
      if(realCompareEqual(sum, previous)) {
        break;
      }
      realAdd(divisor, const_2, divisor, realContext);
    }
    realMultiply(sum, factor, res, realContext);
    realMultiply(res, const_2, res, realContext);
  }

  /********************************************//**
   * \brief Computes a natural logarithm at an extended precision.
   ***********************************************/
  static void logisticLnExtended(const real_t *x, real_t *res, realContext_t *realContext) {
    REAL_T_PTR(exponent, realContext->digits);
    REAL_T_PTR(logarithm, realContext->digits);
    REAL_T_PTR(logTen, realContext->digits);
    REAL_T_PTR(mantissa, realContext->digits);
    int32_t decimalExponent;

    if(realCompareGreaterEqual(x, const_1on2) && realCompareLessEqual(x, const_3on2)) {
      logisticLnReduced(x, res, realContext);
      return;
    }
    realCopy(x, mantissa);
    decimalExponent = realGetUnadjustedExponent(mantissa) + realStoredDigits(mantissa);
    realSetUnadjustedExponent(mantissa, -realStoredDigits(mantissa));
    logisticLnReduced(mantissa, logarithm, realContext);
    logisticLnReduced(const_10, logTen, realContext);
    int32ToReal(decimalExponent, exponent);
    realFMA(exponent, logTen, logarithm, res, realContext);
  }

  /********************************************//**
   * \brief Computes log(p/(1-p)) with a central series at a standard working precision.
   ***********************************************/
  static void logisticLogit(const real_t *probability, real_t *res, realContext_t *realContext) {
    real_t addend, divisor, previous, square, sum, tail, term;

    if(realCompareLessEqual(probability, const_1on4) || realCompareGreaterEqual(probability, const_3on4)) {
      if(realCompareLessThan(probability, const_1on2)) {
        realCopy(probability, &tail);
      }
      else {
        realSubtract(const_1, probability, &tail, realContext);
      }
      realMinus(&tail, &term, realContext);
      WP34S_Ln1P(&term, &sum, realContext);
      WP34S_Ln(&tail, &term, realContext);
      realSubtract(&sum, &term, res, realContext);
      if(realCompareLessThan(probability, const_1on2)) {
        realChangeSign(res);
      }
      return;
    }

    realAdd(probability, probability, &term, realContext);
    realSubtract(&term, const_1, &term, realContext);
    realMultiply(&term, &term, &square, realContext);
    realCopy(&term, &sum);
    int32ToReal(3, &divisor);
    for(int32_t n = 0; n < 1000; n++) {
      realMultiply(&term, &square, &term, realContext);
      realDivide(&term, &divisor, &addend, realContext);
      realCopy(&sum, &previous);
      realAdd(&sum, &addend, &sum, realContext);
      if(realCompareEqual(&sum, &previous)) {
        break;
      }
      realAdd(&divisor, const_2, &divisor, realContext);
    }
    realMultiply(&sum, const_2, res, realContext);
  }

  /********************************************//**
   * \brief Computes log(p/(1-p)) at an extended precision.
   ***********************************************/
  static void logisticLogitExtended(const real_t *probability, real_t *res, realContext_t *realContext) {
    REAL_T_PTR(addend, realContext->digits);
    REAL_T_PTR(divisor, realContext->digits);
    REAL_T_PTR(logOneMinusTail, realContext->digits);
    REAL_T_PTR(logTail, realContext->digits);
    REAL_T_PTR(oneMinusTail, realContext->digits);
    REAL_T_PTR(previous, realContext->digits);
    REAL_T_PTR(square, realContext->digits);
    REAL_T_PTR(sum, realContext->digits);
    REAL_T_PTR(tail, realContext->digits);
    REAL_T_PTR(term, realContext->digits);
    if(realCompareLessEqual(probability, const_1on4) || realCompareGreaterEqual(probability, const_3on4)) {
      if(realCompareLessThan(probability, const_1on2)) {
        realCopy(probability, tail);
      }
      else {
        realSubtract(const_1, probability, tail, realContext);
      }
      realSubtract(const_1, tail, oneMinusTail, realContext);
      logisticLnExtended(oneMinusTail, logOneMinusTail, realContext);
      logisticLnExtended(tail, logTail, realContext);
      realSubtract(logOneMinusTail, logTail, res, realContext);
      if(realCompareLessThan(probability, const_1on2)) {
        realChangeSign(res);
      }
      return;
    }

    realAdd(probability, probability, term, realContext);
    realSubtract(term, const_1, term, realContext);
    realMultiply(term, term, square, realContext);
    realCopy(term, sum);
    int32ToReal(3, divisor);
    for(int32_t n = 0; n < 1000; n++) {
      realMultiply(term, square, term, realContext);
      realDivide(term, divisor, addend, realContext);
      realCopy(sum, previous);
      realAdd(sum, addend, sum, realContext);
      if(realCompareEqual(sum, previous)) {
        break;
      }
      realAdd(divisor, const_2, divisor, realContext);
    }
    realMultiply(sum, const_2, res, realContext);
  }

  /********************************************//**
   * \brief Computes a logistic quantile and the terms of its closing sum.
   ***********************************************/
  static void logisticQuantileAtContext(const real_t *probability, const real_t *mu, const real_t *s, real_t *logit, real_t *scaled, real_t *value,
                                        realContext_t *realContext) {
    logisticLogit(probability, logit, realContext);
    realMultiply(logit, s, scaled, realContext);
    realFMA(logit, s, mu, value, realContext);
  }

  /********************************************//**
   * \brief Recomputes a logistic quantile after deep location-scale cancellation.
   ***********************************************/
  static void logisticQuantileExtended(const real_t *probability, const real_t *mu, const real_t *s, real_t *res, realContext_t *resultContext) {
    REAL_T_PTR(logit, 159);
    REAL_T_PTR(value, 159);
    realContext_t realContext = ctxtReal75;

    realContext.digits = 159;
    realContext.status = 0;
    logisticLogitExtended(probability, logit, &realContext);
    realFMA(logit, s, mu, value, &realContext);
    realPlus(value, res, resultContext);
  }


  /******************************************************
   * This functions are borrowed from the WP34S project
   ******************************************************/

  void WP34S_Pdf_Logit(const real_t *x, const real_t *mu, const real_t *s, real_t *res, realContext_t *realContext) {
    real_t denominator, exponential, onePlusExponential, standard, value;
    realContext_t *calculationContext;

    if(realIsNaN(x) || !logisticParametersAreValid(mu, s)) {
      realSetNaN(res);
      return;
    }
    if(realIsInfinite(x)) {
      realSetZero(res);
      return;
    }
    calculationContext = logisticForwardContext(x, mu, s, &standard, realContext);
    realSetPositiveSign(&standard);
    realChangeSign(&standard);
    realExp(&standard, &exponential, calculationContext);
    if(realIsZero(&exponential)) {
      realNextToward(&exponential, const_1, &exponential, calculationContext);
    }
    realAdd(const_1, &exponential, &onePlusExponential, calculationContext);
    realMultiply(&onePlusExponential, &onePlusExponential, &denominator, calculationContext);
    realMultiply(&denominator, s, &denominator, calculationContext);
    realDivide(&exponential, &denominator, &value, calculationContext);
    if(realIsZero(&value)) {
      realNextToward(&value, const_1, &value, calculationContext);
    }
    realPlus(&value, res, realContext);
    if(realIsZero(res) && !realIsZero(&value)) {
      realNextToward(res, const_1, res, realContext);
    }
  }

  /********************************************//**
   * \brief Computes either logistic probability from the smaller tail.
   ***********************************************/
  static void logisticCdfCommon(const real_t *x, const real_t *mu, const real_t *s, bool_t upper, real_t *res, realContext_t *realContext) {
    real_t exponential, small, standard, value;
    realContext_t *calculationContext;
    bool_t smallResult;

    if(realIsNaN(x) || !logisticParametersAreValid(mu, s)) {
      realSetNaN(res);
      return;
    }
    if(realIsInfinite(x)) {
      realCopy(realIsNegative(x) != upper ? const_0 : const_1, res);
      return;
    }
    calculationContext = logisticForwardContext(x, mu, s, &standard, realContext);
    smallResult = realIsNegative(&standard) != upper;
    realCopy(&standard, &exponential);
    realSetPositiveSign(&exponential);
    realChangeSign(&exponential);
    realExp(&exponential, &exponential, calculationContext);
    if(realIsZero(&exponential)) {
      realNextToward(&exponential, const_1, &exponential, calculationContext);
    }
    realAdd(const_1, &exponential, &standard, calculationContext);
    realDivide(&exponential, &standard, &small, calculationContext);
    if(smallResult) {
      realCopy(&small, &value);
    }
    else {
      realSubtract(const_1, &small, &value, calculationContext);
      if(realCompareEqual(&value, const_1) && !realIsZero(&small)) {
        realNextToward(&value, const_0, &value, calculationContext);
      }
    }
    realPlus(&value, res, realContext);
    if(smallResult && realIsZero(res) && !realIsZero(&value)) {
      realNextToward(res, const_1, res, realContext);
    }
    else if(!smallResult && realCompareEqual(res, const_1) && !realCompareEqual(&value, const_1)) {
      realNextToward(res, const_0, res, realContext);
    }
  }

  void WP34S_Cdfu_Logit(const real_t *x, const real_t *mu, const real_t *s, real_t *res, realContext_t *realContext) {
    logisticCdfCommon(x, mu, s, true, res, realContext);
  }

  void WP34S_Cdf_Logit(const real_t *x, const real_t *mu, const real_t *s, real_t *res, realContext_t *realContext) {
    logisticCdfCommon(x, mu, s, false, res, realContext);
  }

  void WP34S_Qf_Logit(const real_t *x, const real_t *mu, const real_t *s, real_t *res, realContext_t *realContext) {
    real_t logit, scaled, value;

    if(realIsNaN(x) || !logisticParametersAreValid(mu, s) || realCompareLessThan(x, const_0) || realCompareGreaterThan(x, const_1)) {
      realSetNaN(res);
      return;
    }
    if(realIsZero(x) || realCompareEqual(x, const_1)) {
      realSetPlusInfinity(res);
      if(realIsZero(x)) {
        realSetNegativeSign(res);
      }
      return;
    }
    if(realCompareEqual(x, const_1on2)) {
      realCopy(mu, res);
      return;
    }

    logisticQuantileAtContext(x, mu, s, &logit, &scaled, &value, &ctxtReal39);
    if(logisticHasCancellation(mu, &scaled, &value, 1)) {
      logisticQuantileAtContext(x, mu, s, &logit, &scaled, &value, &ctxtReal51);
      if(logisticHasCancellation(mu, &scaled, &value, 13)) {
        logisticQuantileAtContext(x, mu, s, &logit, &scaled, &value, &ctxtReal75);
        if(logisticHasCancellation(mu, &scaled, &value, 37)) {
          logisticQuantileExtended(x, mu, s, res, realContext);
        }
        else {
          realPlus(&value, res, realContext);
        }
      }
      else {
        realPlus(&value, res, realContext);
      }
    }
    else {
      realPlus(&value, res, realContext);
    }
  }

#endif // !OPTION_DIST_B
