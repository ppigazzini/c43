// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file power.h
 ***********************************************/
#if !defined(POWER_H)
  #define POWER_H

  void fnPower    (uint16_t unusedButMandatoryParameter);

  void PowerReal(const real_t *y, const real_t *x, real_t *res, realContext_t *realContext);
  uint8_t PowerComplex(const cplx_t *y, const cplx_t *x, cplx_t *r, realContext_t *realContext);
  void longIntegerPower(longInteger_t base, longInteger_t exponent, longInteger_t result);
#endif // !POWER_H
