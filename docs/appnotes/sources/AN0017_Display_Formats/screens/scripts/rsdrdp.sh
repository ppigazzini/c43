#!/bin/zsh
# AN0017 RSD, RDP, XRSD and XRDP readings: which mode rounds a tie. Each line is its own t47 --reset run; RM and DRM are set apart.
#   zsh rsdrdp.sh <path to t47> <empty work folder>
# XFN: X→XFN makes the composite X×Y+Z in X, Y and Z; × then + collapses it to one 34-digit real. 1/8 is made with XDIV so the tie is in the mantissa.
T47=${1:a}
cd $2
# L is a 40-digit long integer ending in 5: rounded to 39 digits it is a tie in the 1000-digit mantissa, beyond the 34 digits of a real.
L=1234567890123456789012345678901234567845
run() { $T47 --reset --exec "$1" 2>&1 | grep '^R|' }
for rm in 0 1 4; do
  for drm in 0 1; do
    s="nim $rm; rm; nim $drm; drm"
    run "$s; nim 2.345; rsd 3; puts \"R|RM $rm DRM $drm   RSD 3 of 2.345 = [reg X]\""
    run "$s; nim 2.345; chs; rsd 3; puts \"R|RM $rm DRM $drm   RSD 3 of -2.345 = [reg X]\""
    run "$s; nim 0.125; rdp 2; puts \"R|RM $rm DRM $drm   RDP 2 of 0.125 = [reg X]\""
    run "$s; nim 2.345; x→xfn; xrsd 3; ×; xeq +; puts \"R|RM $rm DRM $drm  XRSD 3 of 2.345 = [reg X]\""
    run "$s; nim 1; x→xfn; nim 8; x→xfn; xdiv; xrdp 2; puts \"R|RM $rm DRM $drm  XRDP 2 of 1/8 X=[reg X] Y=[reg Y] Z=[reg Z]\"; ×; xeq +; puts \"R|RM $rm DRM $drm  XRDP 2 of 1/8 = [reg X]\""
    run "$s; nim 2345; x→xfn; nim 1000; x→xfn; xdiv; xrsd 3; ×; xeq +; puts \"R|RM $rm DRM $drm  XRSD 3 of 2345/1000 = [reg X]\""
    run "$s; nim $L; x→xfn; puts \"R|RM $rm DRM $drm  L as XFN X=[reg X] Y=[reg Y] Z=[reg Z]\"; xrsd 39; puts \"R|RM $rm DRM $drm  XRSD 39 of L X=[reg X] Y=[reg Y] Z=[reg Z]\""
    run "$s; nim $L; x→xfn; nim 1000; x→xfn; xdiv; xrdp 2; puts \"R|RM $rm DRM $drm  XRDP 2 of L/1000 X=[reg X] Y=[reg Y] Z=[reg Z]\""
  done
done
