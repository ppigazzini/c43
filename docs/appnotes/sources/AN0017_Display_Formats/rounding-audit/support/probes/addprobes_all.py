#!/usr/bin/env python3
# Adds every display rounding probe to a display.c, found by text, not by line number: real34ToDisplayString2, the long integer display, DMS angles
# and times. Each function is renamed _inner and wrapped under its own name. Usage: addprobes_all.py <in display.c> <out display.c>
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
HEX = """      for(const unsigned char *p = (const unsigned char *)displayString; *p; p++) {
        printf("%02x", *p);
      }"""


def once(a, b):
  global s
  assert s.count(a) == 1, a[:70]
  s = s.replace(a, b)


R2 = "static void real34ToDisplayString2(const real34_t *real34, char *displayString, int16_t displayHasNDigits, bool_t limitExponent, bool_t noFix, bool_t frontSpace, bool_t complex, irfracOption_t limitIrfrac) {"
once(R2, R2.replace("real34ToDisplayString2(", "real34ToDisplayString2_inner("))
once("""    real34Copy(&real34bak, real34);
  }
}
""", """    real34Copy(&real34bak, real34);
  }
}

""" + R2 + """
  char probeIn[64];
  real34ToString(real34, probeIn);
  real34ToDisplayString2_inner(real34, displayString, displayHasNDigits, limitExponent, noFix, frontSpace, complex, limitIrfrac);
  #if defined(PC_BUILD)
    if(getenv("C47PROBE") != NULL) {
      printf("PROBE|%s|%u|%u|%u|", probeIn, (unsigned)displayFormat, (unsigned)displayFormatDigits, (unsigned)displayRoundingMode);
""" + HEX + """
      printf("|%s\\n", displayValueX);
      fflush(stdout);
    }
  #endif // PC_BUILD
}
""")

once("""  convertLongIntegerRegisterToLongInteger(regist, lgInt);
  longIntegerToDisplayString(lgInt, displayString, strLg, max_Width, maxExp, allowLARGELI);
  longIntegerFree(lgInt);""", """  convertLongIntegerRegisterToLongInteger(regist, lgInt);
  char *probeIn = NULL;
  #if defined(PC_BUILD)
    if(getenv("C47PROBE") != NULL) {
      probeIn = malloc(4000);
      longIntegerToAllocatedString(lgInt, probeIn, 4000);
    }
  #endif // PC_BUILD
  longIntegerToDisplayString(lgInt, displayString, strLg, max_Width, maxExp, allowLARGELI);
  #if defined(PC_BUILD)
    if(probeIn != NULL) {
      printf("PROBELI|%s|", probeIn);
""" + HEX + """
      printf("|%s\\n", displayValueX);
      fflush(stdout);
      free(probeIn);
    }
  #endif // PC_BUILD
  longIntegerFree(lgInt);""")

AN = "void angle34ToDisplayString2(const real34_t *angle34, uint8_t modeIn, char *displayString, int16_t displayHasNDigits, bool_t limitExponent, bool_t frontSpace, irfracOption_t limitIrfrac) {"
once(AN, "static " + AN.replace("angle34ToDisplayString2(", "angle34ToDisplayString2_inner("))
once("""      sprintf(errorMessage, commonBugScreenMessages[bugMsgValueFor], "angle34ToDisplayString2", mode, "mode");
      displayBugScreen(errorMessage);
    }
  }
}
""", """      sprintf(errorMessage, commonBugScreenMessages[bugMsgValueFor], "angle34ToDisplayString2", mode, "mode");
      displayBugScreen(errorMessage);
    }
  }
}

""" + AN + """
  char probeIn[64];
  real34ToString(angle34, probeIn);
  angle34ToDisplayString2_inner(angle34, modeIn, displayString, displayHasNDigits, limitExponent, frontSpace, limitIrfrac);
  #if defined(PC_BUILD)
    if(getenv("C47PROBE") != NULL) {
      printf("PROBEAN|%s|%u|%u|%u|", probeIn, (unsigned)modeIn, (unsigned)displayFormat, (unsigned)displayFormatDigits);
""" + HEX + """
      printf("\\n");
      fflush(stdout);
    }
  #endif // PC_BUILD
}
""")

TM = "void timeToDisplayString(calcRegister_t regist, char *displayString, bool_t ignoreTDisp) {"
once(TM, "static " + TM.replace("timeToDisplayString(", "timeToDisplayString_inner("))
once("""    strcat(displayString, "a.m.");
  }
}
""", """    strcat(displayString, "a.m.");
  }
}

""" + TM + """
  timeToDisplayString_inner(regist, displayString, ignoreTDisp);
  #if defined(PC_BUILD)
    if(getenv("C47PROBE") != NULL) {
      char probeIn[64];
      real34ToString(REGISTER_REAL34_DATA(regist), probeIn);
      printf("PROBETM|%s|%u|", probeIn, (unsigned)timeDisplayFormatDigits);
""" + HEX + """
      printf("\\n");
      fflush(stdout);
    }
  #endif // PC_BUILD
}
""")
once("""  //printf("B exponentShift=%i exponentShiftLimit=%i\\n", exponentShift, exponentShiftLimit);
  longIntegerToAllocatedString(lgInt, displayString, strLg);
""", """  //printf("B exponentShift=%i exponentShiftLimit=%i\\n", exponentShift, exponentShiftLimit);
  longIntegerToAllocatedString(lgInt, displayString, strLg);
  #if defined(PC_BUILD)
    if(getenv("C47PROBE") != NULL) {
      printf("PROBESHIFT|%d|%d|%s\\n", (int)exponentShift, (int)strlen(displayString), displayString);
    }
  #endif // PC_BUILD
""")
open(dst, "w", encoding="utf-8").write(s)
print("probes added to", dst)
