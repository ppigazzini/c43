#!/usr/bin/env python3
# Adds output probes for DMS angles and times to the scratch display.c: each function is renamed _inner and wrapped under its own name.
p = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rounding-audit/tree/src/c47/display.c"
L = open(p, encoding="utf-8").read().split("\n")
assert L[1811].startswith("void angle34ToDisplayString2(") and L[1923] == "}"
assert L[2831].startswith("void timeToDisplayString(") and L[3059] == "}"
HEX = """      for(const unsigned char *p = (const unsigned char *)displayString; *p; p++) {
        printf("%02x", *p);
      }"""
time_wrap = """
// PROBE, scratch only: time input seconds, output string as hex
void timeToDisplayString(calcRegister_t regist, char *displayString, bool_t ignoreTDisp) {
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
}"""
angle_wrap = """
// PROBE, scratch only: angle input, mode, output string as hex
void angle34ToDisplayString2(const real34_t *angle34, uint8_t modeIn, char *displayString, int16_t displayHasNDigits, bool_t limitExponent, bool_t frontSpace, irfracOption_t limitIrfrac) {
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
}"""
L.insert(3060, time_wrap)
L[2831] = L[2831].replace("void timeToDisplayString(", "static void timeToDisplayString_inner(")
L.insert(1924, angle_wrap)
L[1811] = L[1811].replace("void angle34ToDisplayString2(", "static void angle34ToDisplayString2_inner(")
open(p, "w", encoding="utf-8").write("\n".join(L))
print("probes added")
