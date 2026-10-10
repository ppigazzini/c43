#!/usr/bin/env python3
# Compares the captures of two firmwares, case by case, byte for byte, and stacks them into PNG sheets for reading.
#
#   python3 compare.py --cases cases.py --old <folder> --new <folder> --sheets <folder> [--per 12]
#
# Prints one line per case: same or DIFF. Writes <sheets>/new_<k>.png, every case of the new firmware in case order, and
# <sheets>/diff_<k>.png, each differing case as the old capture above the new one. A grey band separates captures, a black band separates pairs.
import argparse, os, struct, zlib


def rows_of(path):
  data = open(path, 'rb').read()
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
    rows.append(bytes(0 if (data[base + (x >> 3)] >> (7 - (x & 7))) & 1 else 255 for x in range(width)))
  return width, rows


def write_png(path, width, rows):
  raw = b''.join(b'\x00' + r.ljust(width, b'\xff') for r in rows)

  def chunk(tag, body):
    return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body) & 0xffffffff)

  png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, len(rows), 8, 0, 0, 0, 0))
  png += chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
  open(path, 'wb').write(png)


def sheets(groups, prefix, per, width=400):
  for k in range(0, len(groups), per):
    rows = []
    for group in groups[k:k + per]:
      for i, path in enumerate(group):
        rows += rows_of(path)[1]
        rows += [bytes([160]) * width] * (2 if i < len(group) - 1 else 0)
      rows += [bytes([0]) * width] * 3
    write_png('%s_%d.png' % (prefix, k // per), width, rows)


ap = argparse.ArgumentParser()
ap.add_argument('--cases', required=True)
ap.add_argument('--old', required=True)
ap.add_argument('--new', required=True)
ap.add_argument('--sheets', required=True)
ap.add_argument('--per', type=int, default=12)
a = ap.parse_args()
ns = {}
exec(open(a.cases).read(), ns)
os.makedirs(a.sheets, exist_ok=True)
allnew, diff = [], []
for cid, kind, setup, value in ns['CASES']:
  o = os.path.join(a.old, cid + '.bmp')
  n = os.path.join(a.new, cid + '.bmp')
  if not (os.path.exists(o) and os.path.exists(n)):
    print('%-14s MISSING' % cid)
    continue
  same = open(o, 'rb').read() == open(n, 'rb').read()
  print('%-14s %s' % (cid, 'same' if same else 'DIFF'))
  allnew.append([n])
  if not same:
    diff.append([o, n])
sheets(allnew, os.path.join(a.sheets, 'new'), a.per)
sheets(diff, os.path.join(a.sheets, 'diff'), a.per)
print('%d cases, %d differ' % (len(allnew), len(diff)))
