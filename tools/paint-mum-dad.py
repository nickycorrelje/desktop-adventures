# The painting in my living room: mum & dad. Repaints the right-hand figure (it used to be me) as my dad,
# with short black hair and a black sweater, in the room art and in its tile (icon-frame.png).
# Edits assets/world-home.png and assets/icon-frame.png in place; running it twice gives the same result.
# Note: tools/make-home-anim.py rebuilds world-home.png from world-home-full.png; run this script again after that.
# Run: cd tools && python3 paint-mum-dad.py
from pngio import read_png, write_png

BLACK = (0x2b, 0x24, 0x33, 255)      # ink, the darkest colour of the palette
SKIN = (0xf2, 0xc9, 0xa0, 255)
EYE = (0x2b, 0x24, 0x33, 255)
MOUTH = (0xd9, 0x48, 0x2b, 255)

def paint(path, k, x0, y0, rows, bg, alpha):
    """Paint rows of letters onto the art at art pixel (x0, y0). The art is drawn in k x k blocks.
    K black, h skin, c eye, i mouth, e background, . leave as it is."""
    px = read_png(path)
    colours = {'K': BLACK, 'h': SKIN, 'c': EYE, 'i': MOUTH, 'e': bg}
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == '.': continue
            for y in range(k):
                for x in range(k):
                    px[(y0 + dy) * k + y][(x0 + dx) * k + x] = colours[ch]
    write_png(path, px, alpha)

# Room art: the figure stands in art columns 227–237, rows 26–49 (world-home.png, blocks of 4).
# Face in 229–234 and sweater in 227–236, the same places as the figure it replaces.
CREAM = (0xf6, 0xef, 0xe3, 255)
paint('../assets/world-home.png', 4, 227, 26, [
    'eeKKKKKKeee',   # 26  short black hair
    'eKKKKKKKKee',   # 27
    'eKhhhhhhKee',   # 28
    'eehhhhhheee',   # 29
    'eehchhcheee',   # 30  eyes
    'eehhhhhheee',   # 31
    'eehhiihheee',   # 32  mouth
    'eehhhhhheee',   # 33
    'eeeehheeeee',   # 34  neck
    'eKKKKKKKKee',   # 35  black sweater
] + ['KKKKKKKKKKe'] * 14, CREAM, alpha=False)   # 36–49

# Tile (icon-frame.png, 96 x 96, blocks of 4): the figure is columns 14–19, rows 5–17.
paint('../assets/icon-frame.png', 4, 14, 5, [
    'KKKKKK',   # 5  hair
    'KhhhKe',   # 6
    'ehhhee',   # 7
    'ehhhee',   # 8
    'ehhhee',   # 9
    'ehhhee',   # 10
    'eeheee',   # 11 neck
] + ['KKKKKK'] * 6, CREAM, alpha=True)   # 12–17 sweater
print('painted mum & dad')
