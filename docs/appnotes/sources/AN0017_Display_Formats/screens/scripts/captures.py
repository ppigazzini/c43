#!/usr/bin/env python3
# Captures for AN0017. One t47 --reset run per case, the BOLD flag set in every run.
#
#   python3 captures.py --t47 <path to t47> --cases cases.py --out <folder> [--png <folder>] [--only <id prefix>] [--suffix <text>]
#
# --suffix is added to each PNG name, so a capture of a second firmware can sit beside the first: --suffix=-old, with the equals sign because the value starts with a hyphen.
#
# A case is (id, kind, setup, value):
#   kind 'x'     the X line only (snapx), after: setup; nim value (chs for a negative value); ENTER
#   kind 'menu'  the soft-key band only (snapmenu), after: ENTER; setup
#   kind 'xs'    the X line only (snapx), after: ENTER; setup, for a line the setup itself leaves, such as a message
#   kind 'full'  the whole screen (snap), after: ENTER; setup
# The first ENTER of a 'menu' or 'full' case clears the start-up splash. Every capture is written as <out>/<id>.bmp, and with --png also as
# <png>/<id>.png, upscaled threefold with a point filter; a cases file that defines USED converts only the ids in it, the pictures the note
# prints. The others are the readings behind its tables. The TSV file each capture writes beside it is deleted.
import argparse, os, struct, subprocess, sys, zlib


def bmp_to_png(src, dst, scale=3):
  data = open(src, 'rb').read()
  offset = struct.unpack_from('<I', data, 10)[0]
  width = struct.unpack_from('<i', data, 18)[0]
  height = struct.unpack_from('<i', data, 22)[0]
  bpp = struct.unpack_from('<H', data, 28)[0]
  stride = ((width * bpp + 31) // 32) * 4
  flip = height > 0
  height = abs(height)
  rows = []
  for y in range(height):
    base = offset + (height - 1 - y if flip else y) * stride
    line = bytearray()
    for x in range(width):
      bit = (data[base + (x >> 3)] >> (7 - (x & 7))) & 1
      line.extend([0 if bit else 255] * scale)                     # a set bit is ink
    for _ in range(scale):
      rows.append(bytes(line))
  raw = b''.join(b'\x00' + r for r in rows)

  def chunk(tag, body):
    return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body) & 0xffffffff)

  png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width * scale, height * scale, 8, 0, 0, 0, 0))
  png += chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
  open(dst, 'wb').write(png)


def commands(kind, setup, value, name):
  cmds = ['flag BOLD 1']
  if kind == 'x':
    if setup:
      cmds.append(setup)
    cmds.append('nim %s' % value.lstrip('-'))
    if value.startswith('-'):
      cmds.append('chs')
    cmds += ['press ENTER', 'snapx %s' % name]
  else:
    cmds += ['press ENTER', setup, {'menu': 'snapmenu %s', 'xs': 'snapx %s'}.get(kind, 'snap %s') % name]
  return '; '.join(cmds)


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('--t47', required=True)
  ap.add_argument('--cases', required=True)
  ap.add_argument('--out', required=True)
  ap.add_argument('--png')
  ap.add_argument('--only', default='')
  ap.add_argument('--suffix', default='')
  a = ap.parse_args()
  ns = {}
  exec(open(a.cases).read(), ns)
  out = os.path.abspath(a.out)
  os.makedirs(out, exist_ok=True)
  if a.png:
    os.makedirs(a.png, exist_ok=True)
  t47 = os.path.abspath(a.t47)
  failed = 0
  for cid, kind, setup, value in ns['CASES']:
    if not cid.startswith(a.only):
      continue
    name = os.path.join(out, cid)
    bmp = name + '.bmp'
    if os.path.exists(bmp):
      os.remove(bmp)
    log = subprocess.run([t47, '--reset', '--exec', commands(kind, setup, value, name)], cwd=out, capture_output=True, text=True, errors='replace',
                         timeout=120)
    tsv = name + '.REGS.TSV.T47.TSV'
    if os.path.exists(tsv):
      os.remove(tsv)
    if not os.path.exists(bmp):
      failed += 1
      print('%-14s NO CAPTURE  %s' % (cid, (log.stdout + log.stderr).strip().splitlines()[-1:]))
      continue
    if a.png and cid in ns.get('USED', [cid]):
      bmp_to_png(bmp, os.path.join(a.png, cid + a.suffix + '.png'))
  print('cases run, %d without a capture' % failed)
  sys.exit(1 if failed else 0)


main()
