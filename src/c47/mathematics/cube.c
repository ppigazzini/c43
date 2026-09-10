// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file cube.c
 ***********************************************/

#include "c47.h"

static void cubeLonI(void) {
  longInteger_t x, c;

  if(!getRegisterAsLongInt(REGISTER_X, x, NULL)) {
    goto end;
  }

  longIntegerInit(c);
  longIntegerMultiply(x, x, c);
  longIntegerMultiply(c, x, c);
  convertLongIntegerToLongIntegerRegister(c, REGISTER_X);
  longIntegerFree(c);
end:
  longIntegerFree(x);
}

static void cubeShoI(void) {
  uint64_t square;

  // TODO: set the overflow/carry flags properly
  square = WP34S_intMultiply(*(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)), *(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)));
  *(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)) = WP34S_intMultiply(square, *(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)));
}

static void cubeReal(void) {
  real_t x, xSquared;

  if(!getRegisterAsReal(REGISTER_X, &x)) {
    return;
  }

  if(realIsInfinite(&x) && !getSystemFlag(FLAG_SPCRES)) {
    displayCalcErrorMessage(ERROR_ARG_EXCEEDS_FUNCTION_DOMAIN, ERR_REGISTER_LINE, REGISTER_X);
    #if (EXTRA_INFO_ON_CALC_ERROR == 1)
      moreInfoOnError("In function cubeReal:", "cannot use " STD_PLUS_MINUS STD_INFINITY " as X input of curt when flag SPCRES is not set", NULL, NULL);
    #endif // (EXTRA_INFO_ON_CALC_ERROR == 1)
    return;
  }

  realMultiply(&x, &x, &xSquared, &ctxtReal39);
  realMultiply(&xSquared, &x, &x, &ctxtReal39);
  convertRealToResultRegister(&x, REGISTER_X, amNone);
}

/********************************************//**
 * \brief Cubes a complex number with compensated component factors
 *
 * \param[in]  real       real component
 * \param[in]  imag       imaginary component
 * \param[out] cubedReal  real component of the cube
 * \param[out] cubedImag  imaginary component of the cube
 * \param[in]  realContext work context
 * \return void
 ***********************************************/
static void cubeComplex(const real_t *real, const real_t *imag, real_t *cubedReal, real_t *cubedImag, realContext_t *realContext) {
  real_t factor, product, term, correction, resultReal, resultImag;

  if(realIsNaN(real) || realIsNaN(imag)) {
    realSetNaN(cubedReal);
    realSetNaN(cubedImag);
    return;
  }

  if(realIsInfinite(real) || realIsInfinite(imag)) {
    realCopy(real, &factor);
    realCopy(imag, &product);
    setInfiniteComplexAngle((3 * getInfiniteComplexAngle(&factor, &product)) % 8, cubedReal, cubedImag);
    return;
  }

  // Real part: a(a^2 - 3b^2)
  realMultiply(const_3, imag, &factor, realContext);
  realMultiply(real, real, &product, realContext);
  realChangeSign(&factor);
  realFMA(&factor, imag, &product, &term, realContext);
  realChangeSign(&product);
  realFMA(real, real, &product, &correction, realContext);
  realAdd(&correction, &term, &correction, realContext);
  realMultiply(real, &correction, &resultReal, realContext);

  // Imaginary part: b(3a^2 - b^2)
  realMultiply(const_3, real, &factor, realContext);
  realMultiply(&factor, real, &product, realContext);
  realCopy(imag, &correction);
  realChangeSign(&correction);
  realFMA(&correction, imag, &product, &term, realContext);
  realChangeSign(&product);
  realFMA(&factor, real, &product, &correction, realContext);
  realAdd(&correction, &term, &correction, realContext);
  realMultiply(imag, &correction, &resultImag, realContext);

  if(realIsZero(&resultReal)) {
    realSetZero(&resultReal);
  }
  if(realIsZero(&resultImag)) {
    realSetZero(&resultImag);
  }
  realCopy(&resultReal, cubedReal);
  realCopy(&resultImag, cubedImag);
}

static void cubeCplx(void) {
  real_t a, b;

  if(getRegisterAsComplex(REGISTER_X, &a, &b)) {
    cubeComplex(&a, &b, &a, &b, &ctxtReal39);
    convertComplexToResultRegister(&a, &b, REGISTER_X);
  }
}

/********************************************//**
 * \brief regX ==> regL and regX × regX × regX ==> regX
 * enables stack lift and refreshes the stack
 *
 * \param[in] unusedButMandatoryParameter
 * \return void
 ***********************************************/
void fnCube(uint16_t unusedButMandatoryParameter) {
  processIntRealComplexMonadicFunction(&cubeReal, &cubeCplx, &cubeShoI, &cubeLonI);
}

