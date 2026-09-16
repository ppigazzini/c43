# Where the pictures in AN0020 come from

Nothing here was drawn by hand and nothing was retouched.

## `a20-NN.png` and `vdc-NN.png` — captures from the simulator

Re-shot on 2026-08-30 from `C47 Sim 00.109.04.00b0, custom build 847da926-mod`, which is the commit
this note belongs to. Every run was `--reset`, one process per capture. The scripts are in
`_Project_Improvements/_scratch/an0020-full-verify/work/`: `shots.sh` for the menu crops, `vdc.sh`
for the vector display captures and `aircraft.sh` for the three of Section 14.

The crops are taken on the calculator's own softkey grid, not by eye. `KEY_X` in `src/c47/c47.c`
gives the softkey borders as -1, 66, 133, 200, 267, 333, 400, and `SOFTMENU_HEIGHT` in `defines.h`
is 23, so the three softkey rows start at 171, 194 and 217 and the block is 400 by 69. At scale 2
that makes every one-key capture 134 by 46, every two-key one 268 by 46, every three-key one 402 by
46 and every menu block 800 by 138. On the page the scale is one number as well: 18 mm for one key,
36 mm for two, 54 mm for three.

The captures are written dark on light, which is how the positive display reads on paper. The
simulator's snap is the other way round, so `bmpcrop.py` inverts it.

The fourteen `vdc-NN` captures of Section 7 show the ΁←→΁ conversion menu under the value, so the
state of 3DPHYS and 3Dxyz is in the picture. They are at SIG 2, which is what the section's captions
quote. The rest are at the factory display setting.

`a20-08` and `a20-27` are the R47. They came from an R47 build made from the same commit:
`git archive 847da926` into a scratch tree, `dep/` copied in, then `make simr47 t47`.

## `vdc-10`, `vdc-15`, `vdc-16`, `sketch-aircraft.png`, `sketch-thrust.png`

Drawings, not captures. `vdc-15` and `vdc-16` were redrawn from the definitions in OpenStax
Calculus Volume 3 section 2.7 and Ellingson Electromagnetics I section 4.4, both openly licensed.
`vdc-10` is the cylindrical figure. The two sketches are the author's own.
