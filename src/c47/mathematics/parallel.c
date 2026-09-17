// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file parallel.c
 ***********************************************/

#include "c47.h"


/******************************************************************************************************************************************************************************************/
/* real34 || ...                                                                                                                                                                          */
/******************************************************************************************************************************************************************************************/

static bool_t parallelExactRegisters(real34_t *result) {
  int32_t xExponent, yExponent, sumExponent;
  longInteger_t x, y, product, sum;

  if(!convertRegisterToScaledLongInteger(REGISTER_X, x, &xExponent)) {
    return false;
  }
  if(!convertRegisterToScaledLongInteger(REGISTER_Y, y, &yExponent)) {
    longIntegerFree(x);
    return false;
  }
  if(longIntegerIsZero(x) || longIntegerIsZero(y)) {
    longIntegerFree(y);
    longIntegerFree(x);
    return false;
  }

  longIntegerInit(product);
  longIntegerMultiplyUnbounded(x, y, product);
  addSubtractScaledLongIntegers(x, xExponent, y, yExponent, false, sum, &sumExponent);
  const bool_t ok = divideScaledLongIntegersToReal34(product, xExponent + yExponent, false, sum, sumExponent, result);
  longIntegerFree(sum);
  longIntegerFree(product);
  longIntegerFree(y);
  longIntegerFree(x);
  return ok;
}

/********************************************//**
 * \brief Y(real34) || X(real34) ==> X(real34)
 *
 * \param void
 * \return void
 ***********************************************/
static void doParallelReal(void) {
  real_t y, x, product;
  real34_t exactResult;
  const uint32_t typeX = getRegisterDataType(REGISTER_X);
  const uint32_t typeY = getRegisterDataType(REGISTER_Y);

  if(typeX == dtLongInteger && typeY == dtReal34 && real34IsInfinite(REGISTER_REAL34_DATA(REGISTER_Y))) {
    convertLongIntegerRegisterToReal34(REGISTER_X, &exactResult);
    reallocateRegister(REGISTER_X, dtReal34, REAL34_SIZE_IN_BLOCKS, amNone);
    real34Copy(&exactResult, REGISTER_REAL34_DATA(REGISTER_X));
    return;
  }
  if(typeY == dtLongInteger && typeX == dtReal34 && real34IsInfinite(REGISTER_REAL34_DATA(REGISTER_X))) {
    convertLongIntegerRegisterToReal34(REGISTER_Y, &exactResult);
    reallocateRegister(REGISTER_X, dtReal34, REAL34_SIZE_IN_BLOCKS, amNone);
    real34Copy(&exactResult, REGISTER_REAL34_DATA(REGISTER_X));
    return;
  }
  if((typeX == dtLongInteger || typeY == dtLongInteger) && parallelExactRegisters(&exactResult)) {
    reallocateRegister(REGISTER_X, dtReal34, REAL34_SIZE_IN_BLOCKS, amNone);
    real34Copy(&exactResult, REGISTER_REAL34_DATA(REGISTER_X));
    return;
  }

  if(!getRegisterAsReal(REGISTER_X, &x) || !getRegisterAsReal(REGISTER_Y, &y)) {
    return;
  }

  if(realIsNaN(&x) || realIsNaN(&y)) {
    realSetNaN(&x);
  } else if(!realIsZero(&x)) {
    if(realIsZero(&y)) {
      realCopy(&y, &x);
    } else if(realIsInfinite(&x)) {
      if(realIsInfinite(&y)) {
        realSetNaN(&x);
      } else {
        realCopy(&y, &x);
      }
    } else if(!realIsInfinite(&y)) {
      // y || x = xy / (x+y)
      realMultiply(&y, &x, &product, &ctxtReal39);
      realAdd(&y, &x, &y, &ctxtReal39);
      realDivide(&product, &y, &x, &ctxtReal39);
    }
  }
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}



/******************************************************************************************************************************************************************************************/
/* complex34 || ...                                                                                                                                                                       */
/******************************************************************************************************************************************************************************************/

/********************************************//**
 * \brief Y(complex34) || X(complex34) ==> X(complex34)
 *
 * \param void
 * \return void
 ***********************************************/
static void doParallelComplex(void) {
  real_t yReal, xReal, productReal, sumReal, denominator;
  real_t yImag, xImag, productImag, sumImag;
  bool_t xIsZero, yIsZero, xIsInfinite, yIsInfinite;

  if(!getRegisterAsComplex(REGISTER_X, &xReal, &xImag) || !getRegisterAsComplex(REGISTER_Y, &yReal, &yImag)) {
    return;
  }

  xIsZero = realIsZero(&xReal) && realIsZero(&xImag);
  yIsZero = realIsZero(&yReal) && realIsZero(&yImag);
  xIsInfinite = realIsInfinite(&xReal) || realIsInfinite(&xImag);
  yIsInfinite = realIsInfinite(&yReal) || realIsInfinite(&yImag);

  if(realIsNaN(&xReal) || realIsNaN(&xImag) || realIsNaN(&yReal) || realIsNaN(&yImag)) {
    realSetNaN(&xReal);
    realSetNaN(&xImag);
  } else if(!xIsZero) {
    if(yIsZero) {
      realCopy(&yReal, &xReal);
      realCopy(&yImag, &xImag);
    } else if(xIsInfinite) {
      if(yIsInfinite) {
        realSetNaN(&xReal);
        realSetNaN(&xImag);
      } else {
        realCopy(&yReal, &xReal);
        realCopy(&yImag, &xImag);
      }
    } else if(!yIsInfinite) {
      // y || x = xy / (x + y)
      mulComplexComplex(&yReal, &yImag, &xReal, &xImag, &productReal, &productImag, &ctxtReal75);
      realAdd(&yReal, &xReal, &sumReal, &ctxtReal75);
      realAdd(&yImag, &xImag, &sumImag, &ctxtReal75);

      realChangeSign(&sumImag);
      mulComplexComplex(&productReal, &productImag, &sumReal, &sumImag, &xReal, &xImag, &ctxtReal75);
      realMultiply(&sumReal, &sumReal, &denominator, &ctxtReal39);
      realFMA(&sumImag, &sumImag, &denominator, &denominator, &ctxtReal39);
      realDivide(&xReal, &denominator, &xReal, &ctxtReal39);
      realDivide(&xImag, &denominator, &xImag, &ctxtReal39);
    }
  }
  convertComplexToResultRegister(&xReal, &xImag, REGISTER_X);
}

/********************************************//**
 * \brief regX ==> regL and regY || regX ==> regX
 * Drops Y, enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter
 * \return void
 ***********************************************/
void fnParallel(uint16_t unusedButMandatoryParameter) {
  processRealComplexDyadicFunction(doParallelReal, doParallelComplex);
}
