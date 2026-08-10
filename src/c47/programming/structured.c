// SPDX-License-Identifier: GPL-3.0-only
// SPDX-FileCopyrightText: Copyright The WP43 and C47 Authors

/********************************************//**
 * \file structured.c IF, ELSE, ENDIF, WHILE, DO, ENDWHILE and VALID of the STRUCT programming set
 ***********************************************/

#include "c47.h"

// The op code of a step, 0 when the step cannot be read. It carries the bounds check the reads here need: the step after a test has not been reached yet,
// so the second byte of a two-byte op can lie past the end of program memory.
static uint16_t structOpOfStep(uint8_t *step) {
  uint16_t stepOp;

  if(step == NULL || !programBytesAvailable(step, 1)) {
    return 0;
  }
  stepOp = *step;
  if(stepOp & 0x80) {
    if(!programBytesAvailable(step, 2)) {
      return 0;
    }
    stepOp = ((stepOp & 0x7f) << 8) | *(step + 1);
  }
  return stepOp;
}

// True for the STRUCT commands that carry a partner number. Their number reads as subscript digits joined to the name.
bool_t structOpHasNumber(uint16_t op) {
  return op == ITM_IF || op == ITM_ELSE || op == ITM_ENDIF || op == ITM_WHILE || op == ITM_DO || op == ITM_ENDWHILE;
}

// True when the step is IF or DO. BST asks, so that stepping backwards treats a test and the step it feeds as the one action stepping forwards does.
bool_t structStepIsIfOrDo(uint8_t *step) {
  uint16_t op = structOpOfStep(step);

  return op == ITM_IF || op == ITM_DO;
}

// True for the STRUCT structure tokens, which display at the LBL column in PEM and in XPORTP whatever the option state.
bool_t structDisplayOutdent(uint8_t *step) {
  return structOpHasNumber(structOpOfStep(step));
}

// True for the STRUCT steps a jump lands on: the two branch ends of IF, and both ends of WHILE, since ENDWHILE goes back to its WHILE. The label scan
// records each one, so every STRUCT jump is the lookup a GTO to a local label makes.
bool_t structStepIsJumpTarget(uint8_t *step) {
  uint16_t op = structOpOfStep(step);

  return op == ITM_ELSE || op == ITM_ENDIF || op == ITM_WHILE || op == ITM_ENDWHILE;
}

// The op code of the step after 'step' when that step is a complete IF or DO, 0 otherwise. The run loop then runs the test and that step as one action
// instead of taking the legacy skip. Compiled in every build: without the option the IF must still be reached, or a false test would skip it and run the
// branch it did not select. All three bytes must be present, since the caller reads the number as the third one, and a program damaged at that point
// would read past the end.
uint16_t structFusedOp(uint8_t *step) {
  uint8_t *next = findNextStep(step);
  uint16_t op = structOpOfStep(next);

  if((op == ITM_IF || op == ITM_DO) && programBytesAvailable(next, 3)) {
    return op;
  }
  return 0;
}

// True when the step after 'step' must run whatever the test answered. The legacy rule skips the step after a false test, and skipping a structure token
// would break the structure with no message: a skipped ENDWHILE leaves the loop after one pass and a skipped ELSE runs the branch it should have skipped.
bool_t structNoLegacySkip(uint8_t *step) {
  return structFusedOp(step) != 0 || structStepIsJumpTarget(findNextStep(step));
}

#if !defined(OPTION_STRUCTURED_PGM)

// The items exist in every build so programs stay portable; without the option the commands only report that they cannot run on this hardware. IF and DO
// are reached with the test answer still pending, and that display would cover the message, so it goes first.
static void structNotHere(void) {
  temporaryInformation = TI_NO_INFO;
  displayCalcErrorMessage(ERROR_NOT_AVAILABLE_HERE, ERR_REGISTER_LINE, REGISTER_X);
}

void fnIf(uint16_t unusedButMandatoryParameter) {
  structNotHere();
}

void fnElse(uint16_t unusedButMandatoryParameter) {
  structNotHere();
}

void fnEndif(uint16_t unusedButMandatoryParameter) {
  structNotHere();
}

void fnWhile(uint16_t unusedButMandatoryParameter) {
  structNotHere();
}

void fnDo(uint16_t unusedButMandatoryParameter) {
  structNotHere();
}

void fnEndwhile(uint16_t unusedButMandatoryParameter) {
  structNotHere();
}

void fnValid(uint16_t unusedButMandatoryParameter) {
  structNotHere();
}

// Without the option there is no VALID to put the numbers in, so a program is never refused for carrying 0, an edit clears nothing, and no step of a
// program the editor is working on carries a number to clear. The program editor calls all three whatever the build, so all three are here.
bool_t structProgramHasUnnumbered(void) {
  return false;
}

bool_t structRangeHasNumbered(uint8_t *from, uint8_t *to) {
  return false;
}

void structClearProgramNumbers(void) {
}

#else // OPTION_STRUCTURED_PGM

#define STRUCT_MAX_NUMBER  255 // the highest partner number, which is what one operand byte holds
#define STRUCT_MAX_NESTING 63  // the deepest nesting VALID can hold open at once

// True when the step holds exactly this operation.
static bool_t structStepIs(uint8_t *step, uint16_t op) {
  return structOpOfStep(step) == op;
}

// The structures VALID has open at the step it is looking at: the op that opened each one, whether its DO has been seen, and the step number it opened
// at, which is what an unclosed structure reports.
static uint16_t structOpenedBy[STRUCT_MAX_NESTING];
static bool_t   structOpenSawDo[STRUCT_MAX_NESTING];
static uint16_t structOpenStepNumber[STRUCT_MAX_NESTING];
static uint16_t structOpenNumber[STRUCT_MAX_NESTING];
static bool_t   structOpenCrossed[STRUCT_MAX_NESTING];

// A structure number runs from 01 to 99. Anything outside that was never numbered. The listing shows a number above 99 as its last two digits, so a
// hand-made file carrying one reads as 00 and is treated as one.
static bool_t structNumberIsValid(uint16_t structureNumber) {
  return structureNumber != 0 && structureNumber <= STRUCT_MAX_NUMBER; // one operand byte, so only 0 is out of range
}

// Running an unnumbered step stops the program.
static bool_t structNumberMissing(uint16_t structureNumber) {
  if(structNumberIsValid(structureNumber)) {
    return false;
  }
  temporaryInformation = TI_NO_INFO;
  displayCalcErrorMessage(ERROR_STRUCTURE_NOT_NUMBERED, ERR_REGISTER_LINE, REGISTER_X);
  return true;
}

// The nearest recorded structure step of this number: the nearest below when 'below' is set, the nearest above otherwise. Only the op codes named are
// considered, and 'secondOp' is 0 when one op ends the search. scanLabelsAndPrograms() recorded every one of them in the label list, after the real
// labels, in program and step order, so the walk stops as soon as it is past what it is looking for and program memory is never scanned. Nearest and
// never wrapping is what lets the same number serve several structures, as long as they follow one another rather than nest.
static uint16_t structFindPartner(uint16_t structureNumber, uint16_t firstOp, uint16_t secondOp, bool_t below) {
  const uint16_t lastLabel = numberOfLabels + numberOfStructureLabels;
  const uint16_t programStep = programList[currentProgramNumber - 1].step;
  uint16_t label, bestLabel = lastLabel;

  for(label = numberOfLabels; label < lastLabel; label++) {
    if(labelList[label].program > currentProgramNumber) {
      break;
    }
    if(labelList[label].program != currentProgramNumber) {
      continue;
    }
    uint16_t localStep = (-labelList[label].step) - programStep + 1;
    if(below ? (localStep <= currentLocalStepNumber) : (localStep >= currentLocalStepNumber)) {
      if(!below) {
        break; // the entries ascend, so everything from here on is below the step in hand
      }
      continue;
    }
    if(*(labelList[label].labelPointer) != structureNumber) {
      continue;
    }
    if(!structStepIs(labelList[label].labelPointer - 2, firstOp)
    && !(secondOp != 0 && structStepIs(labelList[label].labelPointer - 2, secondOp))) {
      continue;
    }
    if(below) {
      return label; // the first one below is the nearest
    }
    bestLabel = label; // above, the last one seen is the nearest
  }
  return bestLabel;
}

// Go to the step after the partner found. The label list holds that step, so the jump is the lookup a GTO to a local label makes.
static bool_t structJumpToLabel(uint16_t label) {
  if(label >= numberOfLabels + numberOfStructureLabels) {
    return false;
  }
  currentLocalStepNumber = (-labelList[label].step) - programList[currentProgramNumber - 1].step + 2; // the step after the one found
  currentStep = labelList[label].instructionPointer;
  return true;
}

static bool_t structJumpToPartner(uint16_t structureNumber, uint16_t firstOp, uint16_t secondOp, bool_t below) {
  return structJumpToLabel(structFindPartner(structureNumber, firstOp, secondOp, below));
}

void fnIf(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(structNumberMissing(structureNumber)) {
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
  // A false IF ends its branch at either token, whichever comes first.
  if(!structJumpToPartner(structureNumber, ITM_ENDIF, ITM_ELSE, true)) {
    displayCalcErrorMessage(ERROR_ELSE_ENDIF_NOT_FOUND, ERR_REGISTER_LINE, REGISTER_X);
  }
}

// Closes the true branch by jumping past its own ENDIF. An ELSE that no IF opened is reached the same way and jumps the same way. Only the ENDIF ends
// this search, since a second ELSE of the same structure belongs to the branch it is skipping.
void fnElse(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(structNumberMissing(structureNumber)) {
    return;
  }
  if(!structJumpToPartner(structureNumber, ITM_ENDIF, 0, true)) {
    displayCalcErrorMessage(ERROR_ELSE_ENDIF_NOT_FOUND, ERR_REGISTER_LINE, REGISTER_X);
  }
}

// Nothing to do. Both branches end here and the step after it is the one to run.
void fnEndif(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(structNumberMissing(structureNumber)) {
    return;
  }
  fnSkip(0);
}

// Nothing to do. The test follows it, and the ENDWHILE comes back to the step after this one.
void fnWhile(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(structNumberMissing(structureNumber)) {
    return;
  }
  fnSkip(0);
}

// The test answer decides the loop: true runs the body, false leaves the structure by jumping past its own ENDWHILE.
void fnDo(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(structNumberMissing(structureNumber)) {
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
  if(!structJumpToPartner(structureNumber, ITM_ENDWHILE, 0, true)) {
    displayCalcErrorMessage(ERROR_ENDWHILE_NOT_FOUND, ERR_REGISTER_LINE, REGISTER_X);
  }
}

// Goes back to its own WHILE, landing on the step after it, which is the test. An ENDWHILE that no WHILE opened has nowhere to go and says so.
void fnEndwhile(uint16_t structureNumber) {
  if(programRunStop != PGM_RUNNING) {
    return;
  }
  if(structNumberMissing(structureNumber)) {
    return;
  }
  // The nearest WHILE above is the loop this closes, unless an ENDWHILE of the same number lies between the two: that one closed it, so nothing is open
  // here and the jump would re-enter a finished loop.
  const uint16_t whileLabel    = structFindPartner(structureNumber, ITM_WHILE, 0, false);
  const uint16_t endwhileLabel = structFindPartner(structureNumber, ITM_ENDWHILE, 0, false);

  if(whileLabel < numberOfLabels + numberOfStructureLabels
  && (endwhileLabel >= numberOfLabels + numberOfStructureLabels || labelList[endwhileLabel].step > labelList[whileLabel].step)) {
    structJumpToLabel(whileLabel);
    return;
  }
  displayCalcErrorMessage(ERROR_ENDWHILE_WITHOUT_WHILE, ERR_REGISTER_LINE, REGISTER_X);
}

// True when the byte range holds a numbered STRUCT step. The editor asks before it inserts or deletes a range.
bool_t structRangeHasNumbered(uint8_t *from, uint8_t *to) {
  uint8_t *step = from;

  while(step != NULL && step < to) {
    if(structOpHasNumber(structOpOfStep(step))) {
      return true;
    }
    step = findNextStep(step);
  }
  return false;
}

// Set every partner number of the open program back to 0. An edit that adds or removes a numbered step can leave the rest paired wrongly, and the
// numbers are what the run and the file writer check, so they go and VALID puts them back.
void structClearProgramNumbers(void) {
  uint8_t *step = beginOfCurrentProgram;

  while(step != NULL && step < endOfCurrentProgram && !isAtEndOfProgram(step) && !isAtEndOfPrograms(step)) {
    uint8_t *nextStep = findNextStep(step);

    if(structOpHasNumber(structOpOfStep(step)) && nextStep != NULL && nextStep - step >= 3) {
      *(step + 2) = 0;
    }
    step = nextStep;
  }
}

// True when a structure step of the selected program carries a number outside 01 to 99. Such a program can be neither stored nor run, so the file writer
// asks before it opens the file. The caller has already selected the program.
bool_t structProgramHasUnnumbered(void) {
  uint8_t *step = beginOfCurrentProgram;

  while(step != NULL && step < endOfCurrentProgram && !isAtEndOfProgram(step) && !isAtEndOfPrograms(step)) {
    uint8_t *nextStep = findNextStep(step);

    if(structOpHasNumber(structOpOfStep(step)) && nextStep != NULL && nextStep - step >= 3 && !structNumberIsValid(*(step + 2))) {
      return true;
    }
    step = nextStep;
  }
  return false;
}

// A paused run owns the program pointer: it is where R/S resumes. VALID reads the program and must leave that alone, so it only moves the editor when
// no run is waiting.
static bool_t structMayMoveThePointer(void) {
  return programRunStop == PGM_STOPPED;
}

// Put the editor on this step, the same way goToGlobalStep() does, so the listing scrolls to it and the cursor lands on it rather than on the header.
static void structGoToLocalStep(uint16_t localStepNumber) {
  currentLocalStepNumber = localStepNumber;
  defineCurrentStep();
  firstDisplayedLocalStepNumber = (localStepNumber >= 3) ? localStepNumber - 3 : 0; // 0 is what keeps the program header line on screen, as GTO does
  defineFirstDisplayedStep();
  pemCursorIsZerothStep = false;
}

// The commands that leave a test answer for the step after them, which is what an IF or a DO reads. They are every item a program can hold whose
// function leaves temporaryInformation at TI_TRUE or TI_FALSE. A new test command has to be added here as well.
TO_QSPI const int16_t structTest[] = {
  ITM_ISE,        ITM_ISG,        ITM_ISZ,        ITM_DSE,        ITM_DSL,        ITM_DSZ,
  ITM_XEQU,       ITM_XNE,        ITM_XEQUP0,     ITM_XEQUM0,     ITM_XAEQU,      ITM_XLT,
  ITM_XLE,        ITM_XGE,        ITM_XGT,        ITM_XGEP0,      ITM_XLEM0,
  ITM_FC,         ITM_FS,         ITM_FCC,        ITM_FCS,        ITM_FCF,        ITM_FSC,
  ITM_FSS,        ITM_FSF,        ITM_BS,         ITM_BC,
  ITM_EVEN,       ITM_ODD,        ITM_FPQ,        ITM_INTQ,       ITM_LINTQ,      ITM_SINTQ,
  ITM_NANQ,       ITM_SPECQ,      ITM_INFQ,       ITM_PRIME,      ITM_NUMBRQ,     ITM_REALQ,
  ITM_CPXQ,       ITM_STRINGQ,    ITM_MATRIXQ,    ITM_REALMATQ,   ITM_COMPLEXMATQ,
  ITM_M_SQRQ,     ITM_M_FIND,     ITM_ISVECT2DQ,  ITM_ISVECT3DQ,
  ITM_ISREZQ,     ITM_ISIMZQ,     ITM_ISRENZQ,    ITM_ISIMNZQ,
  ITM_ANGLEQ,     ITM_DATEQ,      ITM_TIMEQ,      ITM_LEAPQ,      ITM_CONFIGQ,
  ITM_LBLQ,       ITM_TOP,        ITM_ENTRY,      ITM_KEYQ,       ITM_CONVG
};

// True when the item leaves a test answer.
static bool_t structOpIsTest(uint16_t op) {
  uint16_t i;

  for(i = 0; i < sizeof(structTest) / sizeof(structTest[0]); i++) {
    if(op == (uint16_t)structTest[i]) {
      return true;
    }
  }
  return false;
}

// Put the editor on the step VALID is reporting and raise the message, so the program opens where the fault is with that step in view.
static void structReportFault(uint16_t localStepNumber, uint16_t error) {
  if(structMayMoveThePointer()) {
    structGoToLocalStep(localStepNumber);
  }
  temporaryInformation = TI_NO_INFO; // a pending test display would otherwise cover the message
  displayCalcErrorMessage(error, ERR_REGISTER_LINE, REGISTER_X);
}

// One walk of the open program, from its first step to its END. It checks the structures and, on the second call, numbers them: every structure gets
// its own number, in the order the openers appear, IF and WHILE in two series of their own. A fault stops the walk with the editor on the offending
// step, and nothing is numbered, because the checking call always runs first.
static bool_t structWalkProgram(bool_t numbering) {
  uint8_t *step = beginOfCurrentProgram;
  uint16_t localStepNumber = 1, depth = 0, previousOp = 0, previousStepOp = 0;
  uint16_t ifNext = 0, whileNext = 0;
  bool_t ifPending = true, whilePending = true; // a series that has issued no number since the last boundary has nothing to separate

  while(step != NULL && step < endOfCurrentProgram && !isAtEndOfProgram(step) && !isAtEndOfPrograms(step)) {
    uint16_t op = structOpOfStep(step);
    uint8_t *nextStep = findNextStep(step);

    // A label after a return starts the next routine, with any number of REMs between the two. A structure still open there closes in a routine of its
    // own, so it is marked and its closers take a number of their own, which its opener does not carry. No jump then pairs the two.
    if(op == ITM_LBL && (previousOp == ITM_RTN || previousOp == ITM_RTNP1)) {
      uint16_t open;

      for(open = 0; open < depth; open++) {
        structOpenCrossed[open] = true;
      }
      // The new routine starts above the numbers of the one before it. One boundary costs one number, however many boundaries follow one another. A
      // structure open across the boundary takes a fresh number for its closers, which separates it already, so no step is spent on top of that.
      if(depth == 0) {
        if(!ifPending) {
          if(ifNext < STRUCT_MAX_NUMBER) {
            ifNext++;
          }
          ifPending = true;
        }
        if(!whilePending) {
          if(whileNext < STRUCT_MAX_NUMBER) {
            whileNext++;
          }
          whilePending = true;
        }
      }
    }

    // The step before an IF or a DO has to leave a test answer. Nothing stands between the two, so this reads the step itself and not the last step
    // that was not a REM.
    if((op == ITM_IF || op == ITM_DO) && !structOpIsTest(previousStepOp)) {
      structReportFault(localStepNumber, ERROR_IF_DO_CONDITION_MISSING);
      return false;
    }

    if(op == ITM_IF || op == ITM_WHILE) {
      if(depth >= STRUCT_MAX_NESTING) {
        structReportFault(localStepNumber, ERROR_NESTING_TOO_DEEP);
        return false;
      }
      if((op == ITM_IF ? ifNext : whileNext) >= STRUCT_MAX_NUMBER) {
        structReportFault(localStepNumber, ERROR_NESTING_TOO_DEEP);
        return false;
      }
      structOpenedBy[depth] = op;
      structOpenSawDo[depth] = false;
      structOpenStepNumber[depth] = localStepNumber;
      structOpenCrossed[depth] = false;
      structOpenNumber[depth] = (op == ITM_IF) ? ++ifNext : ++whileNext; // every structure takes a number of its own, never one already used
      if(op == ITM_IF) {
        ifPending = false;
      }
      else {
        whilePending = false;
      }
      depth++;
    }
    else if(structOpHasNumber(op)) {
      const uint16_t opener = (op == ITM_ELSE || op == ITM_ENDIF) ? ITM_IF : ITM_WHILE;

      if(depth == 0) {
        structReportFault(localStepNumber, ERROR_STRUCTURE_CLOSES_NOTHING);
        return false;
      }
      if(structOpenedBy[depth - 1] != opener) {
        structReportFault(localStepNumber, ERROR_STRUCTURES_OVERLAP);
        return false;
      }
      if(op == ITM_DO) {
        structOpenSawDo[depth - 1] = true;
      }
      if(op == ITM_ENDWHILE && !structOpenSawDo[depth - 1]) { // a loop with no test never ends, so it is a fault and not a run to be started
        structReportFault(structOpenStepNumber[depth - 1], ERROR_WHILE_WITHOUT_DO);
        return false;
      }
    }
    // A closer takes the number its opener was given, unless a routine boundary came between them, when it takes a fresh one instead. Both passes
    // allocate, so both count the same numbers.
    if(structOpHasNumber(op) && depth > 0) {
      const uint16_t level = depth - 1;

      if(structOpenCrossed[level] && op != ITM_IF && op != ITM_WHILE) {
        if((structOpenedBy[level] == ITM_IF ? ifNext : whileNext) >= STRUCT_MAX_NUMBER) {
          structReportFault(localStepNumber, ERROR_NESTING_TOO_DEEP);
          return false;
        }
        structOpenNumber[level] = (structOpenedBy[level] == ITM_IF) ? ++ifNext : ++whileNext;
        structOpenCrossed[level] = false;
        if(structOpenedBy[level] == ITM_IF) {
          ifPending = false;
        }
        else {
          whilePending = false;
        }
      }
      // The number is the step's third byte. A step damaged shorter than that is left alone: writing it would land on the step after, or on the END.
      if(numbering && nextStep != NULL && nextStep - step >= 3) {
        *(step + 2) = (uint8_t)structOpenNumber[level];
      }
    }
    if(op == ITM_ENDIF || op == ITM_ENDWHILE) {
      depth--;
    }
    previousStepOp = op;
    if(op != ITM_REM) { // a REM is transparent to the routine boundary, and to nothing else
      previousOp = op;
    }
    step = nextStep;
    localStepNumber++;
  }

  if(depth > 0) {
    structReportFault(structOpenStepNumber[depth - 1], ERROR_STRUCTURE_NOT_CLOSED); // the innermost one still open
    return false;
  }
  return true;
}

// Numbers the structures of the open program and reports the first fault. It is not programmable: it edits the program.
void fnValid(uint16_t unusedButMandatoryParameter) {
  defineCurrentProgramFromCurrentStep();
  if(!structWalkProgram(false)) {
    return;
  }
  const uint16_t editedStep   = currentLocalStepNumber;         // VALID numbers the program and leaves the editor exactly as it found it,
  const uint16_t editedFirst  = firstDisplayedLocalStepNumber;  // the step under the cursor and the step at the top of the window both
  const bool_t   editedZeroth = pemCursorIsZerothStep;

  (void)structWalkProgram(true); // the checking call above passed, so this one cannot fault
  if(structMayMoveThePointer()) {
    currentLocalStepNumber = editedStep;
    defineCurrentStep();
    firstDisplayedLocalStepNumber = editedFirst;
    defineFirstDisplayedStep();
    pemCursorIsZerothStep = editedZeroth;
  }
  temporaryInformation = TI_NO_INFO;
}

#endif // OPTION_STRUCTURED_PGM
