// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file arcsin.h
 ***********************************************/
#if !defined(ARCSIN_H)
  #define ARCSIN_H

  void fnArcsin   (uint16_t unusedButMandatoryParameter);

  uint8_t ArcsinComplex(const cplx_t *x, cplx_t *r, realContext_t *realContext);
#endif // !ARCSIN_H
