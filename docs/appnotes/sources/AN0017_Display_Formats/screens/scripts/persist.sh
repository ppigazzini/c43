#!/bin/zsh
# AN0017 persistence reading: a setting set, OFF, on again without --reset, then a value captured on the X line; a --reset run is the control.
#   zsh persist.sh <path to t47> <empty work folder> [<setting> <value> <name>]
# The default is SIG 3 and 12345. The note's readings: 'sig 3' 12345. p_sig3, 'fix 3' 0.000123 p_fix3, 'fix 3; all 3' 0.000123 p_all3 and
# 'all 5' 0.000123 p_all5. ALL 3 is the factory setting, so 'fix 3; all 3' shows ALL 3 replacing FIX 3, and ALL 5 shows a setting the factory
# does not give.
# OFF writes backup.cfg in the work folder, so never run this from the repository root. Both captures are left in the work folder.
T47=${1:a}
SET=${3:-sig 3}
VAL=${4:-12345.}
NAME=${5:-p}
cd $2
rm -f backup.cfg
$T47 --reset --exec "$SET; off" > $NAME.log 2>&1
$T47 --exec "flag BOLD 1; nim $VAL; press ENTER; snapx ${NAME}_on" >> $NAME.log 2>&1
$T47 --reset --exec "flag BOLD 1; nim $VAL; press ENTER; snapx ${NAME}_reset" >> $NAME.log 2>&1
rm -f backup.cfg ${NAME}_on.REGS.TSV.T47.TSV ${NAME}_reset.REGS.TSV.T47.TSV
ls ${NAME}_on.bmp ${NAME}_reset.bmp
