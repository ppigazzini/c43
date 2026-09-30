# AN0017 captures and readings

Four firmwares were measured.

| Name         | Build                                                                                                  | t47 sha256                                                         |
|--------------|--------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| old          | `591d82889`, master of 2026-09-19, before the rounding-mode work; `git archive`, `make simc47 t47`     | `ec6c00902c8398370a98e9c8b019ee1faa207f4ca5c2ccc044f3cfeddde69601` |
| working tree | `/Users/jacomostert/c43/t47`, C47 Sim 00.109.04.00b0, `348c3493-mod`, `Display-Rounding` of 2026-09-23 | `4b99a7f98f90a89e6a2e635516e5a7777693aa41190d1a3ed3cdcd66d34cfe0b` |
| 5774eeb30    | `Display-Rounding` of 2026-09-23 13:48, the first issue of the note; `git archive`, `make simc47 t47`   | `d9c19a3e78c08edb849989e55a33f5745090e726de44a650cb97059e26d3e74f` |
| 0c5c79c79    | `Display-Rounding` of 2026-09-30, with `TRL0` for `SIG0`; `git archive`, `make simc47 t47`             | `6357752aeed9c4dcce205435c0393907fac0204add60e05f80259a5db1fd9625` |

Copy each `t47` into its own scratch folder and run it there. `b920fa6` renames the flag `SIG0` to `TRL0`, and `cases.py` writes `TRL0`. For a
build before it, write the cases with `SIG0`: `sed 's/TRL0/SIG0/g' cases.py > cases-sig0.py`. A build before `b920fa6` also takes `res/` from
the folder of its `t47`, so link `res` there.

## Files

| File          | What it does                                                                                              |
|---------------|-----------------------------------------------------------------------------------------------------------|
| `cases.py`    | every capture case: id, kind, setup, value; `USED` lists the pictures the note prints                     |
| `captures.py` | runs each case in its own `t47 --reset` with the BOLD flag set, writes `<id>.bmp`, and the PNGs of `USED` |
| `compare.py`  | compares the captures of two firmwares byte for byte, and stacks them into sheets for reading the tables  |
| `persist.sh`  | the persistence readings: SIG 3, FIX 3, ALL 3 and ALL 5, OFF, on again                                    |
| `rmodes.sh`   | the RM and DRM readings of Section 6 that are not pictures, working tree only                             |
| `rsdrdp.sh`   | RSD, RDP, XRSD and XRDP at a tie under RM 0, 1 and 4 and DRM 0 and 1, working tree only                   |
| `xfn51.sh`    | 51-digit arithmetic simulated with XFN and XRSD 51, against 34-digit reals, working tree only             |

## Capture policy

- The X line alone (`snapx`) wherever the menu and the other lines of the screen do not matter.
- The soft-key band alone (`snapmenu`) where the screen does not matter.
- The whole screen (`snap`) only where both are needed. The note has no such picture.
- The BOLD flag is set in every run.

## Commands

    python3 captures.py --t47 <working tree t47> --cases cases.py --out <scratch>/new --png ..
    python3 captures.py --t47 <old t47> --cases cases.py --out <scratch>/old
    python3 compare.py --cases cases.py --old <scratch>/old --new <scratch>/new --sheets <scratch>/sheets --per 25
    zsh persist.sh <t47> <empty scratch folder> [<setting> <value> <name>]

The PNGs are upscaled threefold with a point filter. The table readings in the note are read off the `new_<k>.png` sheets, and `compare.py`
reports which cases differ between the firmwares. On 2026-09-23 one case of the 316 that both firmwares run differed, `ex-sig3`. The `rm-`,
`rsd-`, `rdp-`, `xrsd-` and `xrdp-` cases are DRM cases, and 591d82889 has no DRM. The 37 that set DRM give no capture there and `compare.py`
reports them as MISSING. The five `rm-` cases driven by keys reach another menu there and are reported as DIFF.

On 2026-09-30 every case ran on `5774eeb30` and on `0c5c79c79`: 349 of the 358 captures are byte for byte the same. Nine differ. `m-disp2` shows
`TRL0` where it showed `SIG0`. The eight `rsd-`, `rdp-`, `xrsd-` and `xrdp-` cases no longer show the message RM leaves. On `0c5c79c79` the
number keyed after RM clears the message, with `nim` and with the digits pressed as keys alike; on `5774eeb30` `nim` left it. The result on the
right of each of the eight is the same pixel for pixel. The nine PNGs are from `0c5c79c79`.

On 2026-09-30 every case ran on `e9227ecc2` and on `e9227ecc2` with the TRL0 round-up fix in `display.c`: 360 of the 361 captures are byte for byte
the same. `trl-all-r` differs, and shows the zeros. Its PNG is from the build with the fix.

    zsh rmodes.sh <working tree t47> <empty scratch folder>
