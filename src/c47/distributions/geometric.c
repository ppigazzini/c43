// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file geometric.c
 ***********************************************/

#include "c47.h"

#if !defined(OPTION_DIST_C)
  void fnGeometricP           (uint16_t unusedButMandatoryParameter){}
  void fnGeometricL           (uint16_t unusedButMandatoryParameter){}
  void fnGeometricR           (uint16_t unusedButMandatoryParameter){}
  void fnGeometricI           (uint16_t unusedButMandatoryParameter){}
  //void WP34S_Pdf_Geom         (const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext){}
  //void WP34S_Cdfu_Geom        (const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext){}
  //void WP34S_Cdf_Geom         (const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext){}
  //void WP34S_Qf_Geom          (const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext){}
  //void WP34S_qf_discrete_final(uint16_t dist, const real_t *r, const real_t *p, const real_t *i, const real_t *j, const real_t *k, real_t *res, realContext_t *realContext){}

#else
  static bool_t geometricCheckDomain(bool_t registersValid, real_t *x, real_t *i, real_t *unusedSecond, real_t *unusedThird, uint16_t unusedParameter) {
    if(!registersValid) {
      return false;
    }

    if(realIsNaN(x)) {
      if(!getSystemFlag(FLAG_SPCRES)) {
        displayDomainErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
        #if (EXTRA_INFO_ON_CALC_ERROR == 1)
          moreInfoOnError("In function geometricCheckDomain:", "x is NaN", NULL, NULL);
        #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      }
      return false;
    }
    else if(realIsSpecial(i) || realCompareLessEqual(i, const_0) || realCompareGreaterThan(i, const_1)) {
      displayDomainErrorMessage(ERROR_INVALID_DISTRIBUTION_PARAM, ERR_REGISTER_LINE, REGISTER_X);
      #if (EXTRA_INFO_ON_CALC_ERROR == 1)
        moreInfoOnError("In function geometricCheckDomain:", "the parameter must be 0 < p " STD_LESS_EQUAL " 1", NULL, NULL);
      #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
      return false;
    }
    return true;
  }


  void fnGeometricP(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, 0, NULL, 0, NULL, 0, geometricCheckDomain)) {
      WP34S_Pdf_Geom(&val, &prob, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnGeometricL(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, 0, NULL, 0, NULL, 0, geometricCheckDomain)) {
      WP34S_Cdf_Geom(&val, &prob, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnGeometricR(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, 0, NULL, 0, NULL, 0, geometricCheckDomain)) {
      WP34S_Cdfu_Geom(&val, &prob, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }


  void fnGeometricI(uint16_t unusedButMandatoryParameter) {
    real_t val, ans, prob;

    if(WP34S_CheckDistributionParameters(&val, REGISTER_P, &prob, 0, NULL, 0, NULL, 0, geometricCheckDomain)) {
      if(realCompareLessEqual(&val, const_0) || realCompareGreaterEqual(&val, const_1)) {
        if(getSystemFlag(FLAG_SPCRES)) {
          convertRealToResultRegister(const_NaN, REGISTER_X, amNone);
        }
        else {
          displayDomainErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
          #if (EXTRA_INFO_ON_CALC_ERROR == 1)
            moreInfoOnError("In function fnGeometricI:", "the argument must be 0 < x < 1", NULL, NULL);
          #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
        }
        return;
      }
      WP34S_Qf_Geom(&val, &prob, &ans, &ctxtReal39);
      convertRealToResultRegister(&ans, REGISTER_X, amNone);
      adjustResult(REGISTER_X, false, false, REGISTER_X, -1, -1);
    }
  }



  /******************************************************
   * This functions are borrowed from the WP34S project
   ******************************************************/

  /********************************************//**
   * \brief Checks the geometric probability parameter.
   ***********************************************/
  static bool_t geometricParameterIsValid(const real_t *p) {
    return !realIsSpecial(p) && realCompareGreaterThan(p, const_0) && realCompareLessEqual(p, const_1);
  }


  /********************************************//**
   * \brief Evaluates log(1-p) without losing a small p or a small 1-p.
   ***********************************************/
  static void geometricLogSurvival(const real_t *p, real_t *res, realContext_t *realContext) {
    real_t argument;

    if(realCompareLessEqual(p, const_1on2)) {
      realMinus(p, &argument, realContext);
      WP34S_Ln1P(&argument, res, realContext);
    }
    else {
      realSubtract(const_1, p, &argument, realContext);
      WP34S_Ln(&argument, res, realContext);
    }
  }


  /********************************************//**
   * \brief Retains the strict side of a finite non-endpoint probability.
   ***********************************************/
  static void geometricMarkProbability(real_t *value, realContext_t *realContext) {
    if(realIsZero(value)) {
      realNextToward(value, const_1, value, realContext);
    }
    else if(realCompareEqual(value, const_1)) {
      realNextToward(value, const_0, value, realContext);
    }
  }


  /********************************************//**
   * \brief Classifies the adjacent geometric CDF step at p51.
   ***********************************************/
  static void geometricQuantileFinal(const real_t *candidate, const real_t *probability, const real_t *p0, real_t *res, realContext_t *realContext) {
    real_t cdf;

    WP34S_Cdf_Geom(candidate, p0, &cdf, &ctxtReal51);
    if(realCompareLessThan(&cdf, probability)) {
      realAdd(candidate, const_1, res, realContext);
    }
    else {
      realCopy(candidate, res);
    }
  }

  void WP34S_Pdf_Geom(const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext) {
    real_t p;

    if(realIsNaN(x) || !geometricParameterIsValid(p0)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessThan(x, const_0) || realIsInfinite(x) || !realIsAnInteger(x)) {
      realSetZero(res);
      return;
    }
    if(realIsZero(x)) {
      realCopy(p0, res);
      return;
    }
    geometricLogSurvival(p0, &p, realContext);
    realMultiply(x, &p, &p, realContext);
    realExp(&p, &p, realContext);
    realMultiply(&p, p0, res, realContext);
    if(realCompareLessThan(p0, const_1)) {
      geometricMarkProbability(res, realContext);
    }
  }

  void WP34S_Cdfu_Geom(const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext) {
    real_t p, q;

    if(realIsNaN(x) || !geometricParameterIsValid(p0)) {
      realSetNaN(res);
      return;
    }
    realToIntegralValue(x, &p, DEC_ROUND_CEILING, realContext);
    if(realCompareLessThan(&p, const_1)) {
      realSetOne(res);
      return;
    }
    if(realIsInfinite(&p)) {
      realSetZero(res);
      return;
    }
    geometricLogSurvival(p0, &q, realContext);
    realMultiply(&p, &q, &p, realContext);
    realExp(&p, res, realContext);
    if(realCompareLessThan(p0, const_1)) {
      geometricMarkProbability(res, realContext);
    }
  }

  void WP34S_Cdf_Geom(const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext) {
    real_t p, q;

    if(realIsNaN(x) || !geometricParameterIsValid(p0)) {
      realSetNaN(res);
      return;
    }
    if(realCompareLessThan(x, const_0)) {
      realSetZero(res);
      return;
    }
    if(realIsInfinite(x)) {
      realSetOne(res);
      return;
    }
    realToIntegralValue(x, &p, DEC_ROUND_FLOOR, realContext);
    realAdd(&p, const_1, &p, realContext);
    geometricLogSurvival(p0, &q, realContext);
    realMultiply(&p, &q, &p, realContext);
    WP34S_ExpM1(&p, res, realContext);
    realChangeSign(res);
    if(realCompareLessThan(p0, const_1)) {
      geometricMarkProbability(res, realContext);
    }
  }

  void WP34S_Qf_Geom(const real_t *x, const real_t *p0, real_t *res, realContext_t *realContext) {
    real_t p, q;

    if(realIsNaN(x) || !geometricParameterIsValid(p0) || realCompareLessThan(x, const_0) || realCompareGreaterThan(x, const_1)) {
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
    realMinus(x, &p, realContext);
    WP34S_Ln1P(&p, &p, realContext);
    geometricLogSurvival(p0, &q, realContext);
    realDivide(&p, &q, &p, realContext);
    realSubtract(&p, const_1, &p, realContext);
    realToIntegralValue(&p, &p, DEC_ROUND_FLOOR, realContext);
    geometricQuantileFinal(&p, x, p0, res, realContext);
  }

  void WP34S_qf_discrete_final(uint16_t dist, const real_t *r, const real_t *p, const real_t *i, const real_t *j, const real_t *k, real_t *res, realContext_t *realContext) {
    real_t q;

    switch(dist) { // qf_discrete_cdf
      case QF_DISCRETE_CDF_POISSON:        WP34S_Cdf_Poisson2(r, i, &q, &ctxtReal51);        break;
      case QF_DISCRETE_CDF_BINOMIAL:       WP34S_Cdf_Binomial2(r, i, j, &q, &ctxtReal51);    break;
      case QF_DISCRETE_CDF_GEOMETRIC:      WP34S_Cdf_Geom(r, i, &q, &ctxtReal51);            break;
      case QF_DISCRETE_CDF_NEGBINOM:       cdf_NegBinomial2(r, i, j, &q, &ctxtReal51);       break;
      case QF_DISCRETE_CDF_HYPERGEOMETRIC: cdf_Hypergeometric2(r, i, j, k, &q, &ctxtReal75); break;
      default:                             realSetZero(&q);
    }
    realAdd(&q, const_0, &q, realContext);
    if(realCompareLessThan(&q, p)) {
      realAdd(r, const_1, res, realContext);
    }
    else { // qf_discrere_out
      realCopy(r, res);
    }
  }

#endif // !OPTION_DIST_C
