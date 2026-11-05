# AN0036 screen captures

Build: `make simc47 t47` (C47 Sim 00.109.05.00b2).  Every capture is a `--reset` run.
Run each from the repository root, then upscale the bmp to png at 3x with
`_Project_Improvements/dsl-testing/bmp2png.py`.

The program listing is `LAMBX.p47u`, encoded with `./rejig LAMBX.p47u -o LAMBX.p47`.
The program listing is `XTOX.p47u`, encoded with `./rejig XTOX.p47u -o XTOX.p47`.

```
D=docs/appnotes/sources/AN0036_Lambert_W/screens

# 01-xfn : XFN menu, second page, Wm and Wp on the f row
./t47 --reset --exec 'press @g; press "@k 20"; press "@k 22"; press "@k 22"; snap '$D'/01-xfn'

# 02-roots : the three roots on the stack after LAMBX
./t47 --reset --exec 'readp '$D'/scripts/LAMBX.p47; xeq LAMBX; snap '$D'/02-roots'

# 03-show : SHOW of the negative root, all 34 digits
./t47 --reset --snapskiprefresh --exec 'readp '$D'/scripts/LAMBX.p47; xeq LAMBX; show; show; snap '$D'/03-show'

# upscale each
python3 _Project_Improvements/dsl-testing/bmp2png.py $D/01-xfn.bmp   $D/01-xfn.png   3
python3 _Project_Improvements/dsl-testing/bmp2png.py $D/02-roots.bmp $D/02-roots.png 3
python3 _Project_Improvements/dsl-testing/bmp2png.py $D/03-show.bmp  $D/03-show.png  3
```

`@k 20` is the 9 key, whose g label opens the XFN menu.  From page 1 a single down-arrow
wraps to the last page, so two are needed to land on the second page where Wm and Wp sit.
