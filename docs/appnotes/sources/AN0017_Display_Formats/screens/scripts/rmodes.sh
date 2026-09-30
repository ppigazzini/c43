#!/bin/zsh
# AN0017 rounding-mode readings, working tree only. Each line is its own t47 --reset run and prints one reading.
#   zsh rmodes.sh <path to t47> <empty work folder>
T47=${1:a}
cd $2
run() { $T47 --reset --exec "$1" 2>&1 | grep '^R|' }
run 'drm#; puts "R|factory DRM#=[reg X]"; rm#; puts "R|factory RM#=[reg X]"'
run 'nim 4; rm; nim 1; drm; nim 2; nim 3; ÷; puts "R|RM 4 DRM 1, 2/3=[reg X]"'
run 'nim 0; rm; nim 4; drm; nim 2; nim 3; ÷; puts "R|RM 0 DRM 4, 2/3=[reg X]"'
run 'fix 2; nim 0; drm; nim 4; rm; nim 2.345; round; puts "R|FIX 2 DRM 0 RM 4, ROUND 2.345=[reg X]"'
run 'fix 2; nim 1; drm; nim 0; rm; nim 2.345; round; puts "R|FIX 2 DRM 1 RM 0, ROUND 2.345=[reg X]"'
run 'fix 2; nim 0; drm; nim 2.345; puts "R|FIX 2 DRM 0, X keeps=[reg X]"'
run 'nim 2; rm; menu DRMODE; press F5; drm#; puts "R|DRMODE F5 after 2 RM: DRM#=[reg X]"; rm#; puts "R|RM#=[reg X]"'
run 'nim 3; drm; menu RMODE; press F2; rm#; puts "R|RMODE F2 after 3 DRM: RM#=[reg X]"; drm#; puts "R|DRM#=[reg X]"'
run 'menu DRMODE; press F6; drm#; puts "R|DRMODE F6: DRM#=[reg X]"'
run 'menu DRMODE; press @f; press F6; drm#; puts "R|DRMODE f F6: DRM#=[reg X]"'
run 'nim 5; drm; drm#; puts "R|5 DRM: DRM#=[reg X]"'
