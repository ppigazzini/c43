// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file structured.h
 ***********************************************/
#if !defined(STRUCTURED_H)
  #define STRUCTURED_H

  void     fnIf                      (uint16_t structureNumber);
  void     fnElse                    (uint16_t structureNumber);
  void     fnEndif                   (uint16_t structureNumber);
  void     fnWhile                   (uint16_t structureNumber);
  void     fnDo                      (uint16_t structureNumber);
  void     fnEndwhile                (uint16_t structureNumber);
  void     fnValid                   (uint16_t unusedButMandatoryParameter);
  uint16_t structFusedOp             (uint8_t *step);
  bool_t   structNoLegacySkip        (uint8_t *step);
  bool_t   structOpHasNumber         (uint16_t op);
  bool_t   structStepIsIfOrDo        (uint8_t *step);
  bool_t   structStepIsJumpTarget    (uint8_t *step);
  bool_t   structDisplayOutdent      (uint8_t *step);
  bool_t   structProgramHasUnnumbered(void);
  bool_t   structRangeHasNumbered    (uint8_t *from, uint8_t *to);
  void     structClearProgramNumbers (void);
#endif // !STRUCTURED_H
