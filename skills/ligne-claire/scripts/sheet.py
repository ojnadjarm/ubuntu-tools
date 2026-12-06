"""Contact sheet of a frame dir with time labels: python sheet.py <dir> <out.jpg> [cols] [width]."""
import glob, sys, os
import cv2, numpy as np
d, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
tw = int(sys.argv[4]) if len(sys.argv) > 4 else 320
fs = sorted(glob.glob(os.path.join(d, "f_*.png")))
tiles = []
for f in fs:
    im = cv2.imread(f)
    th = int(im.shape[0] * tw / im.shape[1])
    im = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
    k = int(os.path.basename(f)[2:6]) - 1
    cv2.putText(im, "%.1f" % (k / 24), (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 200), 2)
    tiles.append(im)
while len(tiles) % cols:
    tiles.append(np.zeros_like(tiles[0]))
rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
