# Regenerating the AN0031 screen captures

Every picture in the note is a real capture from the GTK simulator, driven headlessly through the t47
DSL. Nothing is mocked up or retouched; the only processing is a 3x upscale remapped onto the house
2-bit palette.

## Build

```
make sim
```

`make sim` leaves a `./c47` copy at the repo root; run it from there (from its own folder it fails on
`res/c47_pre.css`).

## Capture

`--reset` starts from factory defaults, `snap <name>` writes `<name>.bmp` in the CWD. The DSL runs
`xeq <NAME> <arg>` by catalog name, so none of these depend on menu slots. The one press each script
carries matters: a keypress clears the boot splash (first script) or the temporary-information line,
which since the 2026-08 firmware SURVIVES `snap` (older recipes patched dsl.c to show it; that is no
longer needed — the algti shot is now just a snap with no clearing press).

```
./c47 --reset --exec 'nim 1.324717957244746025960908854478097; xeq ALGDEP 3; press "@k 32"; snap a1dep'
./c47 --reset --exec 'nim 1.324717957244746025960908854478097; xeq ALGDEP 3; snap a2ti'
./c47 --reset --exec 'nim 1.324717957244746025960908854478097; xeq ALGDEP 3; press "@k 32"; xeq SLVC; press "@k 32"; snap a3slvc'
./c47 --reset --exec 'press "@k 32"; item 109; xeq ALGDEP 6; snap a4refuse'
./t47 --reset --exec 'press "@k 32"; nim 2; ln; nim 3; ln; nim 6; ln; menu POLY; press @g; press F1; press @f; press F2; press "@k 32"; snap a5lindep'
```

The fifth runs in headless `./t47` and drives the POLY softkeys rather than the catalog names, because
the conversion `zyx→v₃` is spelt with glyphs no keyboard types. `@g F1` is that conversion, `@f F2` is
`LINDEP`, and the closing `@k 32` is EXIT, which drops the menu so the capture shows the stack alone.

| shot | file | shows |
| --- | --- | --- |
| a1dep | algdep.png | the plastic number identified: X = [ 1 0 -1 -1 ], Y = 29 digits of surplus |
| a2ti | algti.png | the temporary-information line rendering the relation as x³ − x − 1 |
| a3slvc | algslvc.png | the round trip: SLVC consumes the vector and returns the three roots |
| a4refuse | algrefuse.png | π at degree 6 refused, X untouched (item 109 is the π constant) |
| a5lindep | alglindep.png | the relation among ln 2, ln 3 and ln 6: X = [ 1 1 -1 ]ᵀ, Y = 31 |

## Scale for print

```
magick <shot>.bmp -sample 300% -remap screens/<file> png8:screens/<file>
```

The `-remap` onto the committed PNG keeps the 2-bit house colormap. After the firmware has moved,
rerun and `magick compare -metric AE` against what is committed; the status bar carries the capture
date, so a same-day rerun is the only one expected to be pixel-identical.
