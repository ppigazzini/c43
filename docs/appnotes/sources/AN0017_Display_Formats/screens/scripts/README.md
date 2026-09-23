# AN0017 captures and readings

Two firmwares were measured.

| Name         | Build                                                                                                  | t47 sha256                                                         |
|--------------|--------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| old          | `591d82889`, master of 2026-09-19, before the rounding-mode work; `git archive`, `make simc47 t47`     | `ec6c00902c8398370a98e9c8b019ee1faa207f4ca5c2ccc044f3cfeddde69601` |
| working tree | `/Users/jacomostert/c43/t47`, C47 Sim 00.109.04.00b0, `348c3493-mod`, `Display-Rounding` of 2026-09-23 | `4b99a7f98f90a89e6a2e635516e5a7777693aa41190d1a3ed3cdcd66d34cfe0b` |

Copy each `t47` into its own scratch folder and run it there.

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
    python3 captures.py --t47 <old t47> --cases cases.py --out <scratch>/old --only ex-sig3 --png .. --suffix=-old
    python3 compare.py --cases cases.py --old <scratch>/old --new <scratch>/new --sheets <scratch>/sheets --per 25
    zsh persist.sh <t47> <empty scratch folder> [<setting> <value> <name>]

The PNGs are upscaled threefold with a point filter. The table readings in the note are read off the `new_<k>.png` sheets, and `compare.py`
reports which cases differ between the firmwares. On 2026-09-23 one case of the 316 that both firmwares run differed, `ex-sig3`. The `rm-`,
`rsd-`, `rdp-`, `xrsd-` and `xrdp-` cases are DRM cases, and 591d82889 has no DRM. The 37 that set DRM give no capture there and `compare.py`
reports them as MISSING. The five `rm-` cases driven by keys reach another menu there and are reported as DIFF.

    zsh rmodes.sh <working tree t47> <empty scratch folder>
