// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file structured.c IF, ELSE and ENDIF of the STRUCT programming set
 ***********************************************/

#include "c47.h"

// True when the step holds exactly this operation. Same test as checkOpCodeOfStep(), with the bounds check the reads here need: the step after a test
// has not been reached yet, so the second byte of a two-byte op can lie past the end of program memory.
static bool_t structStepIs(uint8_t *step, uint16_t op) {
  uint16_t stepOp;

  if(step == NULL || !programBytesAvailable(step, 1)) {
    return false;
  }
  stepOp = *step;
  if(stepOp & 0x80) {
    if(!programBytesAvailable(step, 2)) {
      return false;
    }
    stepOp = ((stepOp & 0x7f) << 8) | *(step + 1);
  }
  return stepOp == op;
}

// True when the step is IF. BST asks, so that stepping backwards treats a test and its IF as the one action stepping forwards does.
bool_t structStepIsIf(uint8_t *step) {
  return structStepIs(step, ITM_IF);
}

// True for the STRUCT structure tokens, which display at the LBL column in PEM and in XPORTP whatever the option state.
bool_t structDisplayOutdent(uint8_t *step) {
  return structStepIs(step, ITM_IF) || structStepIs(step, ITM_ELSE) || structStepIs(step, ITM_ENDIF);
}

// True when the step after 'step' is a complete IF, so the run loop runs the test and the IF as one action instead of taking the legacy skip. Compiled
// in every build: without the option the IF must still be reached, or a false test would skip it and run the branch it did not select.
// All three bytes must be present, since the caller reads the number as the third one, and a program damaged at that point would read past the end.
bool_t structTestFeedsIf(uint8_t *step) {
  uint8_t *next = findNextStep(step);

  return structStepIs(next, ITM_IF) && programBytesAvailable(next, 3);
}

#if !defined(OPTION_STRUCTURED_PGM)

// The items exist in every build so programs stay portable; without the option the commands only report that they cannot run on this hardware. IF is
// reached with the test answer still pending, and that display would cover the message, so it goes first.
void fnIf(uint16_t unusedButMandatoryParameter) {
  temporaryInformation = TI_NO_INFO;
  displayCalcErrorMessage(ERROR_NOT_AVAILABLE_HERE, ERR_REGISTER_LINE, REGISTER_X);
}

void fnElse(uint16_t unusedButMandatoryParameter) {
  temporaryInformation = TI_NO_INFO;
  displayCalcErrorMessage(ERROR_NOT_AVAILABLE_HERE, ERR_REGISTER_LINE, REGISTER_X);
}

void fnEndif(uint16_t unusedButMandatoryParameter) {
  temporaryInformation = TI_NO_INFO;
  displayCalcErrorMessage(ERROR_NOT_AVAILABLE_HERE, ERR_REGISTER_LINE, REGISTER_X);
}

#else // OPTION_STRUCTURED_PGM

// Jump to the end of this branch, landing on the step after it. scanLabelsAndPrograms() already recorded every ELSE and ENDIF in the label list, after
// the real labels, with the step that follows each one, so this is the lookup a GTO to a local label makes and there is nothing to scan.
// It takes the NEAREST one after the step in hand, and never wraps: a branch always ends below its IF. That is what lets the same number serve several
// structures in one program, as long as they follow one another rather than nest. A false IF ends its branch at either token, whichever comes first;
// an ELSE only at the ENDIF, since a second ELSE of the same structure belongs to the branch it is skipping.
static bool_t structJumpToEndOfBranch(bool_t elseEndsIt, uint16_t structureNumber) {
  const uint16_t lastLabel = numberOfLabels + numberOfStructureLabels;
  uint16_t label;

  for(label = numberOfLabels; label < lastLabel; label++) {
    if(labelList[label].program != currentProgramNumber || *(labelList[label].labelPointer) != structureNumber) {
      continue;
    }
    if(((-labelList[label].step) - programList[currentProgramNumber - 1].step + 1) <= currentLocalStepNumber) { // above the step in hand
      continue;
    }
    if(!structStepIs(labelList[label].labelPointer - 2, ITM_ENDIF)
    && !(elseEndsIt && structStepIs(labelList[label].labelPointer - 2, ITM_ELSE))) {
      continue;
    }
    currentLocalStepNumber = (-labelList[label].step) - programList[currentProgramNumber - 1].step + 2; // the step after the one found
    currentStep = labelList[label].instructionPointer;
    return true;
  }
  return false;
}

void fnIf(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(temporaryInformation != TI_TRUE && temporaryInformation != TI_FALSE) {
    displayCalcErrorMessage(ERROR_IF_DO_CONDITION_MISSING, ERR_REGISTER_LINE, REGISTER_X);
    return;
  }
  if(temporaryInformation == TI_TRUE) {
    temporaryInformation = TI_NO_INFO;
    fnSkip(0);
    return;
  }
  temporaryInformation = TI_NO_INFO;
  if(!structJumpToEndOfBranch(true, structureNumber)) {
    displayCalcErrorMessage(ERROR_ELSE_ENDIF_NOT_FOUND, ERR_REGISTER_LINE, REGISTER_X);
  }
}

// Closes the true branch by jumping past its own ENDIF. An ELSE that no IF opened is reached the same way and jumps the same way.
void fnElse(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(!structJumpToEndOfBranch(false, structureNumber)) {
    displayCalcErrorMessage(ERROR_ELSE_ENDIF_NOT_FOUND, ERR_REGISTER_LINE, REGISTER_X);
  }
}

// Nothing to do. Both branches end here and the step after it is the one to run.
void fnEndif(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  fnSkip(0);
}

#endif // OPTION_STRUCTURED_PGM
