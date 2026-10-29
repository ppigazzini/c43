# The AN0017 capture cases: (id, kind, setup, value). captures.py runs them; the id is the file name in screens/.
# kind 'x' is the X line after: setup; nim value; ENTER. kind 'menu' is the soft-key band after: ENTER; setup. The BOLD flag is set in every run.
PI = '3.141592653589793238462643383279503e%d'
D34 = '1.234567890123456789012345678901234'
DISP = 'press @f; press "@k 15"'
CASES = []


def x(cid, setup, value):
  CASES.append((cid, 'x', setup, value))


# The DISP menu, pages 1 and 2.
CASES.append(('m-disp', 'menu', DISP, None))
CASES.append(('m-disp2', 'menu', DISP + '; press "@k 17"', None))

# Table 1, the examples of the Word draft.
for fmt in ('fix', 'sci', 'eng', 'unit'):
  cmd = 'upfx' if fmt == 'unit' else fmt
  x('ex-%s2-a' % fmt, '%s 2' % cmd, '31.4159')
  x('ex-%s2-b' % fmt, '%s 2' % cmd, '0.0314159')
x('ex-sig2-a', 'sig 2', '31.4159')
x('ex-sig2-b', 'sig 2', '0.0314159')
x('ex-sig2-c', 'sig 2', '314159.')
x('ex-all2-a', 'all 2', '31.4159')
x('ex-all2-b', 'all 2', '0.0314159')
x('ex-all2-c', 'all 2', '0.00314')
x('ex-sig3', 'sig 3', '12345.')
x('ex-sci3', 'sci 3', '12345.')

# FIX: 1a no exponent, 1b small values, 1c large values.
x('fix1a-1', 'fix 3', '0.00123')
x('fix1a-2', 'fix 3', '1234567890123456789.')
x('fix1a-3', 'fix 3', '123456789012345678.')
x('fix1a-4', 'fix 19', D34)
x('fix1a-5', 'fix 19', '-123.4567890123456789012345678901234')
x('fix1a-6', 'fix 19', '123456.7890123456789012345678901234')
x('fix1b-1', 'fix 3', '0.000123')
x('fix1b-2', 'fix 3; flag ENGOVR 1', '0.000123')
x('fix1b-3', 'fix 3', '-0.0000123456')
x('fix1b-4', 'fix 3; flag ENGOVR 1', '-0.0000123456')
x('fix1b-5', 'fix 0', '0.4')
x('fix1c-1', 'fix 3', '12345678901234567890.')
x('fix1c-2', 'fix 3', '123456789012345678901.')
x('fix1c-3', 'fix 3', '1234567890123456789012.')

# The digit count at n = 19: 2a no power of ten on the line, 2b a power of ten or a prefix on the line.
x('dig2a-1', 'sci 19', D34)
x('dig2a-2', 'eng 19', '123.4567890123456789012345678901234')
x('dig2a-3', 'sig 19', '-123.4567890123456789012345678901234')
x('dig2b-1', 'sci 19', '-123456.7890123456789012345678901234')
x('dig2b-2', 'sci 19', D34 + 'e-100')
x('dig2b-3', 'eng 19', '-123456.7890123456789012345678901234')
x('dig2b-4', 'upfx 19', '-123456.7890123456789012345678901234')
x('dig2b-5', 'sig 19', '-' + D34 + 'e-10')

# SIG 2 over the range, TRL0 set and clear, ENGOVR clear and set.
for s0 in (1, 0):
  for eo in (0, 1):
    for k in range(-6, 9):
      x('sg%d%d-%+03d' % (s0, eo, k), 'sig 2; flag TRL0 %d; flag ENGOVR %d' % (s0, eo), PI % k)
x('sig0s-1', 'sig 2; flag TRL0 1', '2.5')
x('sig0s-2', 'sig 2; flag TRL0 1', '314159.')
x('sig0c-1', 'sig 2; flag TRL0 0', '2.5')
x('sig0c-2', 'sig 2; flag TRL0 0', '314159.')
x('sigl-1', 'sig 2', '999499.')
x('sigl-2', 'sig 2', '999500.')
x('sigs-1', 'sig 2', '0.00123')
x('sigs-2', 'sig 2; flag ENGOVR 1', '0.00123')

# ALL 0, 2 and 4 over the small values, ENGOVR clear.
for m in (0, 2, 4):
  for k in range(-6, 1):
    x('al%d-%+03d' % (m, k), 'all %d; flag ENGOVR 0' % m, PI % k)
x('all-1', 'all 2', '0.0314159')
x('all-2', 'all 2', '0.00314')

# UNIT prefixes at the two ends.
for k in (-16, -15, 17, 18):
  x('pf%+03d' % k, 'upfx 4', PI % k)

# UNIT prefixes in range, showing a metric prefix.
for k in (-3, 3):
  x('pf%+03d' % k, 'upfx 4', PI % k)

# The EEX SI-prefix feature (MR 2036): the PFX and EEXPFX menus, and the first ←ENG on an integer. m-eexpfx-c47 is captured on the C47 t47 and
# m-eexpfx-r47 on the R47 t47 (make simr47 t47, then captures.py --only m-eexpfx-r47 --t47 <r47 t47>), where its bottom-right key is blank.
CASES.append(('m-pfx', 'menu', 'menu PFX', None))
CASES.append(('m-eexpfx-c47', 'menu', 'menu EEXPFX', None))
CASES.append(('m-eexpfx-r47', 'menu', 'menu EEXPFX', None))
CASES.append(('eng-ms', 'xs', 'nim 1500000; press ENTER; ←eng', None))

# Table of SIG 4 and UNIT 4, pi divided and multiplied by powers of ten.
for k in range(-5, 7):
  x('t5s%+03d' % k, 'sig 4', PI % k)
  x('t5u%+03d' % k, 'upfx 4', PI % k)

# Rounding modes, working tree only: 591d82889 has no DRM, so these cases give no capture there. MODE is f CHS (@k 14), UP (@k 17) is page 2,
# RMODES is f F5 on it, and on RMODES F1 is DRM and F2 is RM.
RMODES = 'press @f; press "@k 14"; press "@k 17"; press @f; press F5'
CASES.append(('rm-rmodes', 'menu', RMODES, None))
CASES.append(('rm-drmode', 'menu', RMODES + '; press F1', None))
CASES.append(('rm-drmode0', 'menu', RMODES + '; press F1; press F1', None))
CASES.append(('rm-rmode', 'menu', RMODES + '; press F2', None))
CASES.append(('rm-ti', 'xs', 'nim 2.345; press ENTER; fix 2; ' + RMODES + '; press F1; press F1', None))
for m in range(7):
  x('rm-fix2-d%d-a' % m, 'fix 2; nim %d; drm' % m, '2.345')
  x('rm-fix2-d%d-b' % m, 'fix 2; nim %d; drm' % m, '-2.345')
  x('rm-fix2-d%d-c' % m, 'fix 2; nim %d; drm' % m, '0.125')
  x('rm-fix2-d%d-d' % m, 'fix 2; nim %d; drm' % m, '2.3451')
x('rm-sig3-d0', 'sig 3; nim 0; drm', '12345.')

# The integer group width, IPGRP, on the g row of IPART (g F1 on DISP page 1), and what it does to the SIG switch.
CASES.append(('m-ipart', 'menu', DISP + '; press @g; press F1', None))
for g in (2, 3, 4, 5):
  for k in range(3, 9):
    x('gw%d%+03d' % (g, k), 'sig 2; ipgrp %d' % g, PI % k)

# Table 5, TRL0 clear at SIG 4 and SIG 9.
for k in range(-5, 7):
  x('t5c4%+03d' % k, 'sig 4; flag TRL0 0', PI % k)
  x('t5c9%+03d' % k, 'sig 9; flag TRL0 0', PI % k)

# RSD, RDP, XRSD and XRDP at a tie, RM and DRM set apart, working tree only. The X line is taken after the command; an XFN composite is first
# collapsed to one real with × then +. The number keyed after RM clears the message RM leaves.
for rm, drm in ((0, 1), (1, 0)):
  s = 'nim %d; drm; nim %d; rm; ' % (drm, rm)
  CASES.append(('rsd-rm%d' % rm, 'xs', s + 'nim 2.345; rsd 3', None))
  CASES.append(('rdp-rm%d' % rm, 'xs', s + 'nim 0.125; rdp 2', None))
  CASES.append(('xrsd-rm%d' % rm, 'xs', s + 'nim 2.345; x→xfn; xrsd 3; ×; xeq +', None))
  CASES.append(('xrdp-rm%d' % rm, 'xs', s + 'nim 1; x→xfn; nim 8; x→xfn; xdiv; xrdp 2; ×; xeq +', None))

# ALL 3 and TRL0: one unit in the 34th digit above 2, TRL0 set and clear, and one unit below 2 with TRL0 set.
x('trl-all-s', 'all 3; flag TRL0 1', '2.000000000000000000000000000000001')
x('trl-all-c', 'all 3; flag TRL0 0', '2.000000000000000000000000000000001')
x('trl-all-r', 'all 3; flag TRL0 1', '1.999999999999999999999999999999999')

# The pictures the note prints.
USED = ['m-disp', 'm-disp2', 'trl-all-s', 'trl-all-c', 'trl-all-r', 'fix1a-1', 'fix1a-2', 'fix1b-1', 'fix1b-2', 'fix1c-1',
        'fix1c-2', 'dig2a-1', 'dig2a-2', 'dig2b-1', 'dig2b-4', 'sig0s-1', 'sig0s-2', 'sig0c-1', 'sig0c-2', 'sigl-1', 'sigl-2', 'sigs-1', 'sigs-2',
        'all-1', 'all-2', 'pf-03', 'pf+03', 'pf-16', 'pf+18', 't5s-04', 't5s-03', 't6s4+08', 't6s4+09', 'rm-rmodes', 'rm-drmode', 'rm-drmode0', 'rm-ti',
        'rm-fix2-d0-a', 'rm-fix2-d1-a', 'm-ipart', 'gw3+06', 'gw4+06', 'rsd-rm0', 'rsd-rm1', 'rdp-rm0', 'rdp-rm1', 'xrsd-rm0', 'xrsd-rm1',
        'xrdp-rm0', 'xrdp-rm1', 'm-pfx', 'm-eexpfx-c47', 'm-eexpfx-r47', 'eng-ms']

# The side-by-side table.
for k in range(-6, 21):
  x('t6a0%+03d' % k, 'all 0; flag ENGOVR 1', PI % k)
  x('t6a4%+03d' % k, 'all 4; flag ENGOVR 0', PI % k)
  x('t6s4%+03d' % k, 'sig 4', PI % k)
  x('t6u4%+03d' % k, 'upfx 4', PI % k)
