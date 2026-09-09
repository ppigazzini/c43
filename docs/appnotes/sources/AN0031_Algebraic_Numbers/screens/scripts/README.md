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

`--reset` starts from factory defaults, `snap <name>` writes `<name>.bmp` in the CWD. x→POLY and
V→Σ=0 are spelt with glyphs no keyboard types, so the scripts call x→POLY by its item number,
`item 1971 <degree>`, and reach V→Σ=0 through the POLY softkeys, so the fifth script depends on the
menu layout where the first four do not. A keypress clears the boot splash (first script) or the
temporary-information line, which survives `snap` (the algti shot is a snap with no clearing press).

```
./c47 --reset --exec 'nim 1.324717957244746025960908854478097; item 1971 3; press "@k 32"; snap a1dep'
./c47 --reset --exec 'nim 1.324717957244746025960908854478097; item 1971 3; snap a2ti'
./c47 --reset --exec 'nim 1.324717957244746025960908854478097; item 1971 3; press "@k 32"; xeq SLVC; press "@k 32"; snap a3slvc'
./c47 --reset --exec 'press "@k 32"; item 109; item 1971 6; snap a4refuse'
./c47 --reset --exec 'press "@k 32"; nim 2; xeq LN; nim 3; xeq LN; nim 6; xeq LN; menu POLY; press @g; press F1; press @f; press F2; press "@k 32"; snap a5lindep'
```

In the fifth, `@g F1` on POLY is the conversion `zyx→v₃`, `@f F2` is `V→Σ=0`, and the closing `@k 32` is
EXIT, which drops the menu so the capture shows the stack alone. Item 109 is the π constant.

| shot | file | shows |
| --- | --- | --- |
| a1dep | algdep.png | the plastic number identified: X = [ 1 0 -1 -1 ], Y = 29 digits of surplus |
| a2ti | algti.png | the temporary-information line rendering the relation as x³ − x − 1 |
| a3slvc | algslvc.png | the round trip: SLVC consumes the vector and returns the three roots |
| a4refuse | algrefuse.png | π at degree 6 refused, X untouched |
| a5lindep | alglindep.png | the relation among ln 2, ln 3 and ln 6: X = [ 1 1 -1 ], Y = 31 |

## Scale for print

```
magick <shot>.bmp -sample 300% -remap screens/<file> png8:screens/<file>
```

The `-remap` onto the committed PNG keeps the 2-bit house colormap. After the firmware has moved,
rerun and `magick compare -metric AE` against what is committed; the status bar carries the capture
date, so a same-day rerun is the only one expected to be pixel-identical.
