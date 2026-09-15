// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file binomial.c
 ***********************************************/

#include "c47.h"

#if !defined(OPTION_DIST_C)
  void fnBinomialP           (uint16_t unusedButMandatoryParameter){}
  void fnBinomialL           (uint16_t unusedButMandatoryParameter){}
  void fnBinomialR           (uint16_t unusedButMandatoryParameter){}
  void fnBinomialI           (uint16_t unusedButMandatoryParameter){}
  //void WP34S_Pdf_Binomial (const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext){}
  //void WP34S_Cdfu_Binomial(const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext){}
  //void WP34S_Cdf_Binomial (const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext){}
  //void WP34S_Cdf_Binomial2(const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext){}
  //void WP34S_Qf_Binomial  (const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext){}

#else
  static bool_t binomialCheckDomain(bool_t registersValid, real_t *x, real_t *i, real_t *j, real_t *unusedThird, uint16_t unusedParameter) {
    if(!registersValid) {
      return false;
    }

    if(!checkRegisterNoFP(j) || realIsSpecial(j)) {
      displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function binomialCheckDomain:", "n is not a finite integer", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return false;
    }
    else if(realIsNaN(x)) {
      if(!getSystemFlag(FLAG_SPCRES)) {
        displayDomainErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function binomialCheckDomain:", "x is NaN", NULL, NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      }
      return false;
    }
    else if(realIsSpecial(i) || realCompareLessThan(i, const_0) || realCompareGreaterThan(i, const_1) || realCompareLessThan(j, const_0)) {
      displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function binomialCheckDomain:", "the parameters must be 0 " STD_LESS_EQUAL " p " STD_LESS_EQUAL " 1 and n " STD_GREATER_EQUAL " 0", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return false;
    }
    return true;
  }


  void fnBinomialP(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob, num;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, REGISTER_N, &num, 0, NULL, 0, binomialCheckDomain)) {
      if(realIsAnInteger(&val)) {
        WP34S_Pdf_Binomial(&val, &prob, &num, &ans, &ctxtReal39);
      }
      else {
        realSetZero(&ans);
      }
      if(realIsNaN(&ans)) {
        displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function fnBinomialP:", "a parameter is invalid", NULL, NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      }
      else {
        convertRealToResultRegister(&ans, REGISTER_X, amNone);
      }
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnBinomialL(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob, num;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, REGISTER_N, &num, 0, NULL, 0, binomialCheckDomain)) {
      WP34S_Cdf_Binomial(&val, &prob, &num, &ans, &ctxtReal39);
      if(realIsNaN(&ans)) {
        displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function fnBinomialL:", "a parameter is invalid", NULL, NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      }
      else {
        convertRealToResultRegister(&ans, REGISTER_X, amNone);
      }
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnBinomialR(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob, num;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, REGISTER_N, &num, 0, NULL, 0, binomialCheckDomain)) {
      WP34S_Cdfu_Binomial(&val, &prob, &num, &ans, &ctxtReal39);
      if(realIsNaN(&ans)) {
        displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function fnBinomialR:", "a parameter is invalid", NULL, NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      }
      else {
        convertRealToResultRegister(&ans, REGISTER_X, amNone);
      }
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnBinomialI(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob, num;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, REGISTER_N, &num, 0, NULL, 0, binomialCheckDomain)) {
      if(realCompareLessEqual(&val, const_0) || realCompareGreaterEqual(&val, const_1)) {
        if(getSystemFlag(FLAG_SPCRES)) {
          convertRealToResultRegister(const_NaN, REGISTER_X, amNone);
        }
        else {
          displayDomainErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
          #if (EXTRA_INFO_ON_CALC_ERROR == 1)
            moreInfoOnError("In function fnBinomialI:", "the argument must be 0 < x < 1", NULL, NULL);
          #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        }
        return;
      }
      WP34S_Qf_Binomial(&val, &prob, &num, &ans, &ctxtReal39);
      if(realIsNaN(&ans)) {
        if(getSystemFlag(FLAG_SPCRES)) {
          convertRealToResultRegister(const_NaN, REGISTER_X, amNone);
        }
        else {
          displayDomainErrorMessage(ERROR_NO_ROOT_FOUND, ERR_REGISTER_LINE, REGISTER_X);
          #if (EXTRA_INFO_ON_CALC_ERROR == 1)
            moreInfoOnError("In function fnBinomialI:", "WP34S_Qf_Binomial did not converge", NULL, NULL);
          #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        }
        return;
      }
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }



  /******************************************************
   * This functions are borrowed from the WP34S project
   ******************************************************/

  /********************************************//**
   * \brief Checks the complete binomial parameter pair.
   ***********************************************/
  static bool_t binomialParametersAreValid(const real_t *p, const real_t *n) {
    return !realIsSpecial(p) && !realIsSpecial(n) && realCompareGreaterEqual(p, const_0) &&
           realCompareLessEqual(p, const_1) && realCompareGreaterEqual(n, const_0) && realIsAnInteger(n);
  }


  /********************************************//**
   * \brief Selects p75 when both beta shapes enter the concentrated range.
   ***********************************************/
  static realContext_t *binomialCalculationContext(const real_t *a, const real_t *b) {
    real_t threshold;

    realSetOne(&threshold);
    threshold.exponent = 5;
    return realCompareGreaterEqual(a, &threshold) && realCompareGreaterEqual(b, &threshold) ? &ctxtReal75 : &ctxtReal51;
  }


  /********************************************//**
   * \brief Forms p, 1-p, their logarithms, and their logit without endpoint cancellation.
   ***********************************************/
  static void binomialProbabilityData(const real_t *p0, real_t *q0, real_t *logP, real_t *logQ, real_t *logit,
                                      realContext_t *realContext) {
    real_t negative;

    realSubtract(const_1, p0, q0, realContext);
    if(realCompareLessEqual(p0, q0)) {
      WP34S_Ln(p0, logP, realContext);
      realMinus(p0, &negative, realContext);
      WP34S_Ln1P(&negative, logQ, realContext);
    }
    else {
      WP34S_Ln(q0, logQ, realContext);
      realMinus(q0, &negative, realContext);
      WP34S_Ln1P(&negative, logP, realContext);
    }
    realSubtract(logP, logQ, logit, realContext);
  }


  /********************************************//**
   * \brief Records a finite probability's strict interior side for directed conversion.
   ***********************************************/
  static void binomialMarkProbability(real_t *value, realContext_t *realContext) {
    if(realIsZero(value)) {
      realNextToward(value, const_1, value, realContext);
    }
    else if(realCompareEqual(value, const_1)) {
      realNextToward(value, const_0, value, realContext);
    }
  }

  void WP34S_Pdf_Binomial(const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext) {
    real_t a, b, logP, logQ, logit, logMass, nPlusOne, q0, value;
    realContext_t *calculationContext = &ctxtReal51;

    if(realIsNaN(x) || !binomialParametersAreValid(p0, n)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessThan(x, const_0) || realCompareGreaterThan(x, n)) {
      realSetZero(res);
      return;
    }
    if(realIsZero(n)) {
      realCopy(realIsZero(x) ? const_1 : const_0, res);
      return;
    }
    if(realIsZero(p0)) {
      realCopy(realIsZero(x) ? const_1 : const_0, res);
      return;
    }
    if(realCompareEqual(p0, const_1)) {
      realCopy(realCompareEqual(x, n) ? const_1 : const_0, res);
      return;
    }

    realAdd(x, const_1, &a, calculationContext);
    realSubtract(n, x, &b, calculationContext);
    realAdd(&b, const_1, &b, calculationContext);
    binomialProbabilityData(p0, &q0, &logP, &logQ, &logit, calculationContext);
    if(realIsZero(x)) {
      realMultiply(n, &logQ, &logMass, calculationContext);
    }
    else if(realCompareEqual(x, n)) {
      realMultiply(n, &logP, &logMass, calculationContext);
    }
    else {
      distributionLogBetaPrefix(&a, &b, p0, &q0, &logit, &logMass, calculationContext);
      realSubtract(&logMass, &logP, &logMass, calculationContext);
      realSubtract(&logMass, &logQ, &logMass, calculationContext);
      realAdd(n, const_1, &nPlusOne, calculationContext);
      WP34S_Ln(&nPlusOne, &value, calculationContext);
      realSubtract(&logMass, &value, &logMass, calculationContext);
    }
    realExp(&logMass, &value, calculationContext);
    if(realIsZero(&value)) {
      realNextToward(&value, const_1, &value, calculationContext);
    }
    realPlus(&value, res, realContext);
  }

  void WP34S_Cdfu_Binomial(const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext) {
    real_t a, b, logP, logQ, logit, lower, p, q0, upper;
    realContext_t *calculationContext;

    if(realIsNaN(x) || !binomialParametersAreValid(p0, n)) {
      realSetNaN(res);
      return;
    }
    realToIntegralValue(x, &p, DEC_ROUND_CEILING, realContext);
    if(realCompareLessEqual(&p, const_0)) {
      realSetOne(res);
      return;
    }
    if(realCompareGreaterThan(&p, n) || realIsZero(p0)) {
      realSetZero(res);
      return;
    }
    if(realCompareEqual(p0, const_1)) {
      realSetOne(res);
      return;
    }

    realCopy(&p, &a);
    realSubtract(n, &p, &b, &ctxtReal51);
    realAdd(&b, const_1, &b, &ctxtReal51);
    calculationContext = binomialCalculationContext(&a, &b);
    realCopy(&p, &a);
    realSubtract(n, &p, &b, calculationContext);
    realAdd(&b, const_1, &b, calculationContext);
    binomialProbabilityData(p0, &q0, &logP, &logQ, &logit, calculationContext);
    if(!distributionBetaPair(&a, &b, p0, &q0, &logit, &lower, &upper, calculationContext)) {
      realSetNaN(res);
      return;
    }
    binomialMarkProbability(&lower, calculationContext);
    realPlus(&lower, res, realContext);
  }

  void WP34S_Cdf_Binomial(const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext) {
    real_t p;

    if(realIsNaN(x) || !binomialParametersAreValid(p0, n)) {
      realSetNaN(res);
      return;
    }
    realToIntegralValue(x, &p, DEC_ROUND_FLOOR, realContext);
    WP34S_Cdf_Binomial2(&p, p0, n, res, realContext);
  }

  void WP34S_Cdf_Binomial2(const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext) {
    real_t a, b, logP, logQ, logit, lower, q0, upper;
    realContext_t *calculationContext;

    if(realIsNaN(x) || !binomialParametersAreValid(p0, n)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessThan(x, const_0)) {
      realSetZero(res);
      return;
    }
    if(realCompareGreaterEqual(x, n) || realIsZero(p0)) {
      realSetOne(res);
      return;
    }
    if(realCompareEqual(p0, const_1)) {
      realSetZero(res);
      return;
    }

    realSubtract(n, x, &a, &ctxtReal51);
    realAdd(x, const_1, &b, &ctxtReal51);
    calculationContext = binomialCalculationContext(&a, &b);
    realSubtract(n, x, &a, calculationContext);
    realAdd(x, const_1, &b, calculationContext);
    binomialProbabilityData(p0, &q0, &logP, &logQ, &logit, calculationContext);
    realChangeSign(&logit);
    if(!distributionBetaPair(&a, &b, &q0, p0, &logit, &lower, &upper, calculationContext)) {
      realSetNaN(res);
      return;
    }
    binomialMarkProbability(&lower, calculationContext);
    realPlus(&lower, res, realContext);
  }

  void WP34S_Qf_Binomial(const real_t *x, const real_t *p0, const real_t *n, real_t *res, realContext_t *realContext) {
    real_t estimate, mean, q, standardDeviation, variance;

    if(!binomialParametersAreValid(p0, n) || realIsNaN(x)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessEqual(x, const_0)) {
      realSetZero(res);
      return;
    }
    if(realCompareGreaterEqual(x, const_1) || realCompareEqual(p0, const_1)) {
      realCopy(n, res);
      return;
    }
    if(realIsZero(n) || realIsZero(p0)) {
      realSetZero(res);
      return;
    }

    realMultiply(p0, n, &mean, realContext);
    realSubtract(const_1, p0, &q, realContext);
    realMultiply(&q, &mean, &variance, realContext);
    realSquareRoot(&variance, &standardDeviation, realContext);
    WP34S_normal_moment_approx(x, &standardDeviation, &mean, &estimate, realContext);
    WP34S_Qf_Newton(QF_NEWTON_BINOMIAL, x, &estimate, p0, n, NULL, &mean, realContext);
    if(realIsNaN(&mean)) {
      realSetNaN(res);
    }
    else {
      realCopy(realCompareLessEqual(&mean, n) ? &mean : n, res);
    }
  }

#endif // !OPTION_DIST_C
