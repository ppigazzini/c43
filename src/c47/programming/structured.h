// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file structured.h
 ***********************************************/
#if !defined(STRUCTURED_H)
  #define STRUCTURED_H

  void   fnIf                   (uint16_t structureNumber);
  void   fnElse                 (uint16_t structureNumber);
  void   fnEndif                (uint16_t structureNumber);
  bool_t structTestFeedsIf      (uint8_t *step);
  bool_t structStepIsIf         (uint8_t *step);
  bool_t structDisplayOutdent   (uint8_t *step);
#endif // !STRUCTURED_H
