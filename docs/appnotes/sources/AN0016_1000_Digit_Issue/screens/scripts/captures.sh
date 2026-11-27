#!/bin/zsh
# AN0016 screen captures. Every picture in the note is a fresh capture from t47, built with
#   make simc47 t47
# from the repository root on the XFN-additions branch at 84a00116e (XSD/XSD# added). Run this from a
# scratch folder holding a copy of t47 and a symlink to res, so nothing lands in the working tree:
#   cp <repo>/t47 .; ln -s <repo>/res res; zsh captures.sh
#
# Every run starts with `press ENTER` on the empty stack to clear the --reset splash, then builds the
# composite and opens `menu XFCNS` so the XFN viewer formats the 1034-digit number. Viewer shots keep the
# top 168 display rows (status bar plus composite), dropping the soft-key band, as the Word original crops
# the viewer. SHOW shots keep the whole 240-row screen. capconv.py does the crop and the threefold
# point upscale to an 8-bit grayscale PNG with the ink black.
set -e
HERE=${0:a:h}
SCR=$HERE/..
T=./t47
flt='gdk|xpc|Connection invalid|Error received|reset|Activated|Registered|- - -|catalog|End of|Overrode|Cleared|Exported|TSV'

run() { $T --reset --exec "$1" 2>&1 | grep -viE "$flt" }

# viewer shot: build the composite, open the viewer, snap, keep the top 168 rows
view() { run "press ENTER; $2; menu XFCNS; snap $1" > ./capture.log; python3 -I $HERE/capconv.py ./$1.bmp $SCR/$1.png 3 168 }
# SHOW shot: build the composite, open the viewer, SHOW, snap the whole screen
show() { run "press ENTER; $2; menu XFCNS; show; snap $1" > ./capture.log; python3 -I $HERE/capconv.py ./$1.bmp $SCR/$1.png 3 0 }
# menu-ribbon shot: open XFCNS, page to the wanted page with $2, snap the 400x69 band with all 18 keys
band() { run "press ENTER; menu XFCNS; $2 snapmenu $1" > ./capture.log; python3 -I $HERE/capconv.py ./$1.bmp $SCR/$1.png 3 0 }

view s-pi-view       "rad; xπ"
show s-pi-show       "rad; xπ"
view s-sqr-view      "rad; xπ; nim 1e-10; x→xfn; xmult; nim 2; x→xfn; xpower"
show s-sqr-show      "rad; xπ; nim 1e-10; x→xfn; xmult; nim 2; x→xfn; xpower"
view s-acos-view     "rad; nim 0; x→xfn; xacos; nim 2; x→xfn; xmult"
show s-acos-show     "rad; nim 0; x→xfn; xacos; nim 2; x→xfn; xmult"
view s-sin-view      "rad; xπ; xsin"
view s-fma-entry     "nim 4.102067615e-20; chs; nim 3141592654; nim 1e-19"
view s-forensic-xfn  "deg; nim 9; x→xfn; xsin; xcos; xtan; xatan; xacos; xasin"
view s-forensic-prog "deg; nim 9; x→xfn; 3sto 50; xsin; xcos; xtan; xatan; xacos; xasin; 3rcl 50; xsub"
view s-user-c47      "flag USER 1; rad; xπ"

# the standard-trigonometry forensics result is a plain SHOW, not the XFN viewer: double show under
# --snapskiprefresh, then the whole screen
$T --reset --snapskiprefresh --exec 'press ENTER; deg; nim 9; sin; cos; tan; arctan; arccos; arcsin; show; show; snap s-forensic-std' > ./capture.log 2>&1
python3 -I $HERE/capconv.py ./s-forensic-std.bmp $SCR/s-forensic-std.png 3 0

# the three XFCNS pages. Page 1 is the default. @k 22 on a 54-item menu wraps from page 1 to the last
# page (3), so a second @k 22 reaches page 2.
band s-xfcns-p1 ""
band s-xfcns-p3 "press \"@k 22\";"
band s-xfcns-p2 "press \"@k 22\"; press \"@k 22\";"

echo "captures done"
