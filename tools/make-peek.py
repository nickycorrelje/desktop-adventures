# The red dog peeking out of a window of my house in Utrecht (index.html): cuts the dog's head (ear, eye, nose)
# from the first frame of assets/anim-dog.png into assets/anim-peek.png. css/site.css (.peek) moves it up and down
# behind the window glass. Run: cd tools && python3 make-peek.py
from pngio import read_png, write_png

K = 4                                   # one art pixel of the worlds = 4 px in the png
dog = read_png('../assets/anim-dog.png')
# Frame 0, art columns 2–10 and rows 2–11: the front of the dog, 9 x 10 art pixels, as wide as a window pane pair.
head = [row[2 * K:11 * K] for row in dog[2 * K:12 * K]]
write_png('../assets/anim-peek.png', head)
print(f'anim-peek.png: {len(head[0])} x {len(head)} px')
