"""Compare an as-is and a to-be screenshot.

Usage: python pixdiff.py before.png after.png [out_dir]
Prints the changed-pixel ratio (%) and the changed area's box.
With out_dir, saves both images with a red box around the changed area.
"""
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

TOLERANCE = 16  # per-channel difference ignored as anti-aliasing noise


def diff(before, after):
    w, h = max(before.width, after.width), max(before.height, after.height)
    # Pad to the same size: a size change itself counts as changed pixels.
    a = Image.new("RGB", (w, h), "white"); a.paste(before.convert("RGB"))
    b = Image.new("RGB", (w, h), "white"); b.paste(after.convert("RGB"))
    mask = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > TOLERANCE else 0)
    changed = mask.histogram()[255]
    if before.size != after.size:
        # Pixels outside the smaller image are changed even if padding matches.
        changed = max(changed, w * h - min(before.width, after.width) * min(before.height, after.height))
    return changed / (w * h) * 100, mask.getbbox()


def mark(img, box, path):
    out = img.convert("RGB")
    ImageDraw.Draw(out).rectangle(box, outline="red", width=max(4, out.width // 300))
    out.save(path)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        x = Image.new("RGB", (100, 100), "white")
        y = x.copy(); ImageDraw.Draw(y).rectangle((10, 10, 29, 29), fill="black")
        pct, box = diff(x, y)
        assert abs(pct - 4.0) < 0.01 and box == (10, 10, 30, 30), (pct, box)
        assert diff(x, x) == (0.0, None)
        assert diff(x, Image.new("RGB", (100, 200), "white"))[0] == 50.0
        print("ok"); sys.exit()
    before, after = Image.open(sys.argv[1]), Image.open(sys.argv[2])
    pct, box = diff(before, after)
    print(f"changed: {pct:.2f}%  box: {box}")
    if box and len(sys.argv) > 3:
        out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
        mark(before, box, out / f"{Path(sys.argv[1]).stem}_marked.png")
        mark(after, box, out / f"{Path(sys.argv[2]).stem}_marked.png")
