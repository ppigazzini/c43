#!/bin/zsh
# AN0017: 51-digit arithmetic simulated with XFN, XRSD 51 after every step, against the same sum in 34-digit reals.
#   zsh xfn51.sh <path to t47> <empty work folder>
T47=${1:a}
cd $2
run() { $T47 --reset --exec "$1" 2>&1 | grep -E '^R\||rror|invalid' }
# (sqrt 2)^2 - 2
run 'nim 2; xeq √Ϳ; nim 2; yˣ; nim 2; xeq -; puts "R|34 digits: (sqrt 2)^2 - 2 = [reg X]"'
run 'nim 2; x→xfn; xsqrt; xrsd 51; puts "R|51: sqrt 2 Y=[reg Y] X=[reg X] Z=[reg Z]"; 3sto 50; 3rcl 50; xmult; xrsd 51; puts "R|51: square Y=[reg Y] X=[reg X] Z=[reg Z]"; nim 2; x→xfn; xsub; xrsd 51; puts "R|51: minus 2 X=[reg X] Y=[reg Y] Z=[reg Z]"; ×; xeq +; puts "R|51: collapsed = [reg X]"'
run 'nim 2; x→xfn; xsqrt; 3sto 50; 3rcl 50; xmult; nim 2; x→xfn; xsub; ×; xeq +; puts "R|1034: (sqrt 2)^2 - 2 = [reg X]"'
# 1/3 times 3
run 'nim 1; nim 3; ÷; nim 3; ×; puts "R|34 digits: (1/3)*3 = [reg X]"'
run 'nim 1; x→xfn; nim 3; x→xfn; xdiv; xrsd 51; nim 3; x→xfn; xmult; xrsd 51; puts "R|51: (1/3)*3 X=[reg X] Y=[reg Y] Z=[reg Z]"; ×; xeq +; puts "R|51: collapsed = [reg X]"'
