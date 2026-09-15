// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file exponential.c
 ***********************************************/

#include "c47.h"

#if !defined(OPTION_DIST_B)
  void fnExponentialP  (uint16_t unusedButMandatoryParameter){}
  void fnExponentialL  (uint16_t unusedButMandatoryParameter){}
  void fnExponentialR  (uint16_t unusedButMandatoryParameter){}
  void fnExponentialI  (uint16_t unusedButMandatoryParameter){}

#else
  static bool_t exponentialCheckDomain(bool_t registersValid, real_t *x, real_t *i, real_t *unusedSecond, real_t *unusedThird, uint16_t unusedParameter) {
    if(!registersValid) {
      return false;
    }

    if(realIsNaN(x)) {
      if(!getSystemFlag(FLAG_SPCRES)) {
        displayDomainErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function exponentialCheckDomain:", "x is NaN", NULL, NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      }
      return false;
    }
    else if(realIsSpecial(i) || realCompareLessEqual(i, const_0)) {
      displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function exponentialCheckDomain:", "the parameter must be " STD_lambda " > 0", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return false;
    }
    return true;
  }


  void fnExponentialP(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, dof;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_R, &dof, 0, NULL, 0, NULL, 0, exponentialCheckDomain)) {
      WP34S_Pdf_Expon(&val, &dof, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnExponentialL(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, dof;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_R, &dof, 0, NULL, 0, NULL, 0, exponentialCheckDomain)) {
      WP34S_Cdf_Expon(&val, &dof, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnExponentialR(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, dof;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_R, &dof, 0, NULL, 0, NULL, 0, exponentialCheckDomain)) {
      WP34S_Cdfu_Expon(&val, &dof, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnExponentialI(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, dof;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_R, &dof, 0, NULL, 0, NULL, 0, exponentialCheckDomain)) {
      if(realCompareLessEqual(&val, const_0) || realCompareGreaterEqual(&val, const_1)) {
        if(getSystemFlag(FLAG_SPCRES)) {
          convertRealToResultRegister(const_NaN, REGISTER_X, amNone);
        }
        else {
          displayDomainErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
          #if (EXTRA_INFO_ON_CALC_ERROR == 1)
            moreInfoOnError("In function fnExponentialI:", "the argument must be 0 < x < 1", NULL, NULL);
          #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        }
        return;
      }
      WP34S_Qf_Expon(&val, &dof, &ans, &ctxtReal39);
      if(realIsNaN(&ans)) {
        displayDomainErrorMessage(ERROR_NO_ROOT_FOUND, ERR_REGISTER_LINE, REGISTER_X);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function fnExponentialI:", "WP34S_Qf_Expon did not converge", NULL, NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        if(getSystemFlag(FLAG_SPCRES)) {
          convertRealToResultRegister(const_NaN, REGISTER_X, amNone);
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
   * \brief Checks the exponential rate parameter.
   ***********************************************/
  static bool_t exponentialParameterIsValid(const real_t *lambda) {
    return !realIsSpecial(lambda) && realCompareGreaterThan(lambda, const_0);
  }


  /********************************************//**
   * \brief Retains the strict side of a finite non-endpoint probability.
   ***********************************************/
  static void exponentialMarkProbability(real_t *value, realContext_t *realContext) {
    if(realIsZero(value)) {
      realNextToward(value, const_1, value, realContext);
    }
    else if(realCompareEqual(value, const_1)) {
      realNextToward(value, const_0, value, realContext);
    }
  }


  /********************************************//**
   * \brief Retains the positive side of an underflowed finite value.
   ***********************************************/
  static void exponentialMarkPositive(real_t *value, realContext_t *realContext) {
    if(realIsZero(value)) {
      realNextToward(value, const_1, value, realContext);
    }
  }


  void WP34S_Pdf_Expon(const real_t *x, const real_t *lambda, real_t *res, realContext_t *realContext) {
    REAL_T_PTR(scaled, 75);
    REAL_T_PTR(value, 75);

    if(realIsNaN(x) || !exponentialParameterIsValid(lambda)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessThan(x, const_0) || realIsInfinite(x)) {
      realSetZero(res);
      return;
    }
    if(realIsZero(x)) {
      realCopy(lambda, res);
      return;
    }
    realMultiply(x, lambda, scaled, realContext);
    if(realCompareLessEqual(scaled, const_10000)) {
      realMinus(scaled, value, realContext);
      realExp(value, value, realContext);
      if(realCompareEqual(value, const_1)) {
        realNextToward(value, const_0, value, realContext);
      }
      realMultiply(value, lambda, res, realContext);
    }
    else {
      WP34S_Ln(lambda, value, realContext);
      realSubtract(value, scaled, value, realContext);
      realExp(value, res, realContext);
      exponentialMarkPositive(res, realContext);
    }
  }

  void WP34S_Cdfu_Expon(const real_t *x, const real_t *lambda, real_t *res, realContext_t *realContext) {
    if(realIsNaN(x) || !exponentialParameterIsValid(lambda)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessEqual(x, const_0)) {
      realSetOne(res);
      return;
    }
    if(realIsInfinite(x)) {
      realSetZero(res);
      return;
    }
    realMultiply(x, lambda, res, realContext);
    realChangeSign(res);
    realExp(res, res, realContext);
    exponentialMarkProbability(res, realContext);
  }

  void WP34S_Cdf_Expon(const real_t *x, const real_t *lambda, real_t *res, realContext_t *realContext) {
    if(realIsNaN(x) || !exponentialParameterIsValid(lambda)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessEqual(x, const_0)) {
      realSetZero(res);
      return;
    }
    if(realIsInfinite(x)) {
      realSetOne(res);
      return;
    }
    realMultiply(x, lambda, res, realContext);
    realChangeSign(res);
    WP34S_ExpM1(res, res, realContext);
    realChangeSign(res);
    exponentialMarkProbability(res, realContext);
  }

  void WP34S_Qf_Expon(const real_t *x, const real_t *lambda, real_t *res, realContext_t *realContext) {
    REAL_T_PTR(p, 75);

    if(realIsNaN(x) || !exponentialParameterIsValid(lambda) || realCompareLessThan(x, const_0) || realCompareGreaterThan(x, const_1)) {
      realSetNaN(res);
      return;
    }
    if(realIsZero(x)) {
      realSetZero(res);
      return;
    }
    if(realCompareEqual(x, const_1)) {
      realSetPlusInfinity(res);
      return;
    }
    realMinus(x, p, realContext);
    WP34S_Ln1P(p, p, realContext);
    realChangeSign(p);
    realDivide(p, lambda, res, realContext);
    exponentialMarkPositive(res, realContext);
  }

#endif // !OPTION_DIST_B
