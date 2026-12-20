"""Compare RGB and alpha channels across all captured scale sets."""

import sys
from pathlib import Path

from PIL import Image, ImageChops

ref, cur = map(Path, sys.argv[1:])
files = sorted(ref.glob("*/*.png"))
assert files and len(files) == len(list(cur.glob("*/*.png")))
diff = []
for f in files:
    rel = f.relative_to(ref)
    with Image.open(f) as a, Image.open(cur / rel) as b:
        assert a.size == b.size, rel
        if ImageChops.difference(a, b).getbbox(alpha_only=False):
            diff.append(str(rel))
print(len(files), "pairs,", len(diff), "unequal", diff)
