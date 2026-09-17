// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file neighb.c
 ***********************************************/

#include "c47.h"

/********************************************//**
 * \brief Compares a finite Real34 value with a long-integer register exactly
 *
 * \param[in] real34 Real34 value
 * \param[in] regist long-integer register
 * \return negative, zero or positive when real34 is less than, equal to or greater than regist
 ***********************************************/
static int32_t compareReal34ToLongIntegerRegister(const real34_t *real34, calcRegister_t regist) {
  int32_t exponent, comparison;
  longInteger_t coefficient, integer, scale;

  convertReal34ToScaledLongInteger(real34, coefficient, &exponent);
  convertLongIntegerRegisterToLongInteger(regist, integer);
  longIntegerInit(scale);

  if(exponent > 0) {
    longIntegerPowerUIntUInt(10u, (uint32_t)exponent, scale);
    longIntegerMultiplyUnbounded(coefficient, scale, coefficient);
  }
  else if(exponent < 0) {
    longIntegerPowerUIntUInt(10u, (uint32_t)-exponent, scale);
    longIntegerMultiplyUnbounded(integer, scale, integer);
  }

  comparison = longIntegerCompare(coefficient, integer);
  longIntegerFree(scale);
  longIntegerFree(integer);
  longIntegerFree(coefficient);
  return comparison;
}

static void neighbShoI(void) {
  bool_t subtract, negx, negy;
  uint64_t x, y;

  if(getRegisterAsShortInt(REGISTER_X, &negx, &x, NULL, NULL) && getRegisterAsShortInt(REGISTER_Y, &negy, &y, NULL, NULL)) {
    if(negx != negy) {
      subtract = negy;
    }
    else if(x == y) {
      return;
    }
    else if(negx) {
      subtract = y > x;
    }
    else {
      subtract = y < x;
    }

    if(subtract) {
      *(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)) = WP34S_intSubtract(*(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)), 1);
    }
    else {
      *(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)) = WP34S_intAdd(*(REGISTER_SHORT_INTEGER_DATA(REGISTER_X)), 1);
    }
  }
}

static void neighbLonI(void) {
  longInteger_t x, y;

  if(!getRegisterAsLongInt(REGISTER_X, x, NULL)) {
    goto end1;
  }
  if(!getRegisterAsLongInt(REGISTER_Y, y, NULL)) {
    goto end2;
  }

  const int32_t cmp = longIntegerCompare(y, x);

  if(cmp != 0) {
    int32ToLongInteger(cmp > 0 ? 1 : -1, y);
    longIntegerAdd(x, y, x);
  }
  convertLongIntegerToLongIntegerRegister(x, REGISTER_X);

end2:
  longIntegerFree(y);
end1:
  longIntegerFree(x);
}

static void neighbReal(void) {
  real_t x, y;
  angularMode_t xAngularMode = amNone;

  if(!getRegisterAsReal(REGISTER_X, &x) || !getRegisterAsReal(REGISTER_Y, &y)) {
    return;
  }

  if(getRegisterDataType(REGISTER_X) == dtReal34) {
    xAngularMode = getRegisterAngularMode(REGISTER_X);
  }

  if(getRegisterDataType(REGISTER_X) == dtReal34 && getRegisterDataType(REGISTER_Y) == dtLongInteger && !real34IsSpecial(REGISTER_REAL34_DATA(REGISTER_X))) {
    const int32_t comparison = compareReal34ToLongIntegerRegister(REGISTER_REAL34_DATA(REGISTER_X), REGISTER_Y);

    if(comparison < 0) {
      realCopy(const_plusInfinity, &y);
    }
    else if(comparison > 0) {
      realCopy(const_minusInfinity, &y);
    }
  }

  realNextToward(&x, &y, &x, &ctxtReal34);
  convertRealToResultRegister(&x, REGISTER_X, xAngularMode);
}

void fnNeighb(uint16_t unusedButMandatoryParameter) {
    processIntRealComplexDyadicFunction(&neighbReal, NULL, &neighbShoI, &neighbLonI);
}
