#!/usr/bin/env python3
# Scratch tool for the AN0016 captures: read a C47 1-bit screen BMP, optionally keep only the top
# <toprows> display rows (the XFN viewer header and composite, dropping the empty lower area and the
# soft-key band), upscale <scale> with a point filter, write an 8-bit grayscale PNG with ink black.
# Not a copy of the shipped bmp2png.py beyond the BMP decode it must share; cropping is the added part.
import struct, sys, zlib

inp, out = sys.argv[1], sys.argv[2]
scale = int(sys.argv[3]) if len(sys.argv) > 3 else 3
toprows = int(sys.argv[4]) if len(sys.argv) > 4 else 0   # 0 = whole screen

data = open(inp, 'rb').read()
offset = struct.unpack_from('<I', data, 10)[0]
width = struct.unpack_from('<i', data, 18)[0]
height = struct.unpack_from('<i', data, 22)[0]
bpp = struct.unpack_from('<H', data, 28)[0]
rowBytes = ((width * bpp + 31) // 8 // 4) * 4
flip = height > 0
height = abs(height)

# display rows, top to bottom
disp = []
for y in range(height):
    src = height - 1 - y if flip else y
    base = offset + src * rowBytes
    line = bytearray()
    for x in range(width):
        if bpp == 1:
            bit = (data[base + (x >> 3)] >> (7 - (x & 7))) & 1
            v = 0 if bit else 255
        elif bpp == 8:
            v = data[base + x]
        else:
            v = data[base + x * (bpp // 8) + 1]
        line.append(v)
    disp.append(line)

if toprows > 0:
    disp = disp[:toprows]

ow, oh = width * scale, len(disp) * scale
rows = []
for line in disp:
    up = bytearray()
    for v in line:
        up.extend([v] * scale)
    for _ in range(scale):
        rows.append(bytes(up))

raw = b''.join(b'\x00' + r for r in rows)
def chunk(tag, body):
    return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body) & 0xffffffff)
png = b'\x89PNG\r\n\x1a\n'
png += chunk(b'IHDR', struct.pack('>IIBBBBB', ow, oh, 8, 0, 0, 0, 0))
png += chunk(b'IDAT', zlib.compress(raw, 9))
png += chunk(b'IEND', b'')
open(out, 'wb').write(png)
print(f'{out} {ow}x{oh} from {inp} rows={len(disp)}')
