// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file dot.h
 ***********************************************/
#if !defined(DOT_H)
  #define DOT_H

  void fnDot(uint16_t unusedButMandatoryParameter);
  void dotCplx    (const cplx_t *x, const cplx_t *y, real_t *rReal, realContext_t *realContext);
#endif // !DOT_H
