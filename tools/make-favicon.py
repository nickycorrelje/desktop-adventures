# Makes the favicons from my pixel head (assets/head.png). Standard library only, no Pillow needed.
#   ../favicon.ico            16, 32 and 48 px (transparent), for browser tabs
#   ../assets/favicon-32.png  32 px (transparent)
#   ../apple-touch-icon.png   180 px on the cream paper colour, for phone home screens
# The head is cropped to its pixels, made square and scaled up by whole pixels (nearest neighbour), so it stays crisp.
# Run: cd tools && python3 make-favicon.py
import struct, zlib

def read_png(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    pos, idat = 8, b''
    while pos < len(data):
        n, kind = struct.unpack('>I4s', data[pos:pos + 8]); body = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if kind == b'IHDR': w, h, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', body)
        elif kind == b'IDAT': idat += body
    assert depth == 8 and ctype == 6 and interlace == 0, 'expects 8-bit RGBA, not interlaced'
    raw, stride, rows, prev = zlib.decompress(idat), w * 4, [], bytearray(w * 4)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - 4] if i >= 4 else 0; b = prev[i]; c = prev[i - 4] if i >= 4 else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append([tuple(line[x * 4:x * 4 + 4]) for x in range(w)]); prev = line
    return rows

def png_bytes(px):
    h, w = len(px), len(px[0])
    raw = b''.join(b'\x00' + bytes(v for p in row for v in p) for row in px)
    chunk = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))

def icon(head, size, bg=None, margin=0):
    """The head centred on a size x size canvas, scaled up by the largest whole number that fits."""
    hh, hw = len(head), len(head[0])
    k = max(1, (size - 2 * margin) // max(hw, hh))
    ox, oy = (size - hw * k) // 2, (size - hh * k) // 2
    out = [[bg or (0, 0, 0, 0)] * size for _ in range(size)]
    for y in range(hh * k):
        for x in range(hw * k):
            p = head[y // k][x // k]
            if p[3]: out[oy + y][ox + x] = p
    return out

def shrink(head, size):
    """For sizes smaller than the head: nearest-neighbour down to fit, centred."""
    hh, hw = len(head), len(head[0]); s = max(hw, hh) / size
    w, h = round(hw / s), round(hh / s)
    small = [[head[min(hh - 1, int(y * s))][min(hw - 1, int(x * s))] for x in range(w)] for y in range(h)]
    return icon(small, size)

src = read_png('../assets/head.png')
ys = [y for y, row in enumerate(src) if any(p[3] for p in row)]
xs = [x for x in range(len(src[0])) if any(row[x][3] for row in src)]
head = [row[xs[0]:xs[-1] + 1] for row in src[ys[0]:ys[-1] + 1]]
# head.png is drawn with big pixels (one art pixel = a block of k x k). Find k from the runs of equal pixels and
# go back to one pixel per art pixel, so every icon size can scale it up by whole steps again.
from math import gcd
k = 0
for line in head + [list(c) for c in zip(*head)]:
    run = 1
    for a, b in zip(line, line[1:]):
        if a == b: run += 1
        else: k, run = gcd(k, run), 1
    k = gcd(k, run)
head = [row[::k] for row in head[::k]]
print(f'head: {len(head[0])} x {len(head)} art pixels (blocks of {k})')

sizes = {n: (shrink(head, n) if max(len(head), len(head[0])) > n else icon(head, n)) for n in (16, 32, 48)}
pngs = {n: png_bytes(px) for n, px in sizes.items()}
ico = struct.pack('<HHH', 0, 1, len(pngs)); off = 6 + 16 * len(pngs); body = b''
for n, b in pngs.items():
    ico += struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, 1, 32, len(b), off); off += len(b); body += b
open('../favicon.ico', 'wb').write(ico + body)
open('../assets/favicon-32.png', 'wb').write(pngs[32])
open('../apple-touch-icon.png', 'wb').write(png_bytes(icon(head, 180, bg=(0xf4, 0xef, 0xe3, 255), margin=24)))
print('favicons written')
