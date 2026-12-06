#!/usr/bin/env python3
"""Draws the boot animation from hsm_logo_800x480.svg.

    python3 make_boot_gif.py

The version written near the bottom ("firmware vX.Y") comes from the VERSION file.

Writes:
  hsm_boot_vX.Y.gif         the animation build.py puts in the firmware (times in 8 ms)
  ../images/boot.gif        the same one with times adjusted for computer viewers
  ../images/boot_last.png   the last frame

The background (the dark panel, its grid lines and the version text) is there from
the start; only the logo moves: the H, S and M of the mark rise from the bottom and
then S-T-U-D-I-O are "painted" from left to right. Needs "sips" (macOS), ImageMagick
("magick") and the Ubuntu Sans font (another one can be given in the FONT variable).
build.py needs none of this: it uses the ready made GIF.
"""
import os
import re
import struct
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "hsm_logo_800x480.svg")
W, H = 800, 480
NAVY, GRID = (0x16, 0x20, 0x2C), (0x25, 0x2F, 0x3C)
YELLOW, WHITE, GREY = (0xFC, 0xB7, 0x12), (0xF9, 0xF9, 0xF9), (0x65, 0x65, 0x65)
TEXT_SIZE, TEXT_X, TEXT_BASELINE = 24, 424.5, 427.2          # as in the drawing
# The palette: navy, the grid lines, then a ramp from navy to each ink (the
# anti-aliased edges), 32 colours in all.
LEVELS = {"yellow": 10, "white": 10, "grey": 6}
INKS = {"yellow": YELLOW, "white": WHITE, "grey": GREY}
FONT = os.environ.get("FONT") or os.path.expanduser("~/Library/Fonts/UbuntuSans-Regular.ttf")
VERSION = open(os.path.join(HERE, "VERSION")).read().strip()

# times in firmware units (1 = 8 ms)
BACKGROUND, STEP, AFTER_HSM, FINAL = 25, 5, 30, 150


def build_palette():
    colours = [NAVY, GRID]
    first = {}
    for kind in ("yellow", "white", "grey"):
        first[kind] = len(colours)
        for k in range(1, LEVELS[kind] + 1):
            colours.append(tuple(round(NAVY[c] + (INKS[kind][c] - NAVY[c]) * k / LEVELS[kind])
                                 for c in range(3)))
    assert len(colours) <= 32
    colours += [NAVY] * (32 - len(colours))
    return colours, first


COLOURS, FIRST = build_palette()
PALETTE = bytes(v for colour in COLOURS for v in colour)


def level(kind, alpha):
    """Palette index of `alpha` (0..1) of an ink over the navy."""
    k = round(alpha * LEVELS[kind])
    return 0 if k <= 0 else FIRST[kind] + min(k, LEVELS[kind]) - 1


# --------------------------------------------------------------------- masks ---

def render_masks():
    """Coverage (0..255) of the grid lines, of H, S, M, of the STUDIO text and of the
    version text."""
    svg = open(SOURCE).read()
    paths = [re.search(r'\bd="([^"]*)"', tag).group(1) for tag in re.findall(r"<path\b[^>]*/>", svg)]
    assert len(paths) == 10, "the SVG changed: expected 10 shapes"
    head = svg[:svg.index("<style>")]
    shapes = {"grid": paths[1:6], "H": paths[6], "S": paths[7], "M": paths[8], "STUDIO": paths[9]}
    masks = {}
    with tempfile.TemporaryDirectory() as folder:
        for name, shape in shapes.items():
            data = shape if isinstance(shape, list) else [shape]
            base = os.path.join(folder, name)
            with open(base + ".svg", "w") as f:
                f.write(head + '<rect x="-100" y="-600" width="2000" height="1800" fill="#ffffff"/>'
                        + "".join('<path d="%s" fill="#000000"/>' % d for d in data) + "</svg>")
            subprocess.run(["sips", "-s", "format", "png", base + ".svg", "--out", base + ".png"],
                           check=True, capture_output=True)
            subprocess.run(["magick", base + ".png", "-alpha", "off", "-colorspace", "gray",
                            "-negate", "-depth", "8", "gray:" + base + ".raw"], check=True)
            masks[name] = open(base + ".raw", "rb").read()
            assert len(masks[name]) == W * H
    return masks


def neighbours(p):
    x, y = p % W, p // W
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H:
                yield (y + dy) * W + x + dx


def split_letters(mask):
    """Splits the text into S, T, U, D, I, O (S, T and U touch in the drawing)."""
    seen, labels = set(), {}
    for start in range(W * H):
        if mask[start] <= 32 or start in seen:
            continue
        seen.add(start)
        stack, component = [start], []
        while stack:
            p = stack.pop()
            component.append(p)
            for q in neighbours(p):
                if mask[q] > 32 and q not in seen:
                    seen.add(q)
                    stack.append(q)
        left = min(p % W for p in component)
        for p in component:
            if left < 400:                                    # S+T+U: cut after S and after T
                letter = 0 if p % W < 363 else 1 if p % W < 437 else 2
            else:
                letter = 3 if left < 580 else 4 if left < 615 else 5
            labels[p] = letter
    edge = list(labels)                                       # soft edges follow the nearest letter
    while edge:
        following = []
        for p in edge:
            for q in neighbours(p):
                if mask[q] and q not in labels:
                    labels[q] = labels[p]
                    following.append(q)
        edge = following
    letters = [[p for p, l in labels.items() if l == n] for n in range(6)]
    assert all(len(part) > 1000 for part in letters), [len(part) for part in letters]
    return letters


def version_text():
    """Coverage (0..255) of the version text."""
    assert os.path.exists(FONT), "font not found: %s (set the FONT variable)" % FONT
    mask = subprocess.run(
        ["magick", "-size", "%dx%d" % (W, H), "xc:black", "-font", FONT, "-pointsize", str(TEXT_SIZE),
         "-fill", "white", "-annotate", "+%s+%s" % (TEXT_X, TEXT_BASELINE), "firmware v" + VERSION,
         "-depth", "8", "gray:-"], check=True, capture_output=True).stdout
    assert len(mask) == W * H and max(mask) > 200
    return mask


# -------------------------------------------------------------------- frames ---

def animation():
    """List of (full screen as palette indices, time)."""
    masks = render_masks()
    canvas = bytearray(W * H)                             # navy
    for p in range(W * H):
        if masks["grid"][p] > 127:
            canvas[p] = 1
    alpha = {}                                            # pixel -> (ink, how much of it)
    for p, cover in enumerate(version_text()):            # already part of the background
        if cover:
            assert canvas[p] == 0, "the version text touches a grid line"
            canvas[p] = level("grey", cover / 255)
    for name in ("H", "S", "M", "STUDIO"):
        assert not any(masks[name][p] and canvas[p] for p in range(W * H)), name + " touches the grid"
    frames = [(bytes(canvas), BACKGROUND)]

    def reveal(pixels, mask, kind, key, steps):
        low, high = min(map(key, pixels)), max(map(key, pixels))
        done = set()
        for step in range(1, steps + 1):
            limit = low + (high - low) * step / steps
            for p in pixels:
                if p not in done and key(p) <= limit:
                    done.add(p)
                    cover = mask[p] / 255
                    old = alpha.get(p, 0.0)
                    alpha[p] = old + (1 - old) * cover
                    canvas[p] = level(kind, alpha[p])
            frames.append((bytes(canvas), STEP))

    for name in ("H", "S", "M"):                          # from the bottom up
        pixels = [p for p in range(W * H) if masks[name][p]]
        reveal(pixels, masks[name], "yellow", lambda p: -(p // W), 5)
    frames[-1] = (frames[-1][0], AFTER_HSM)

    for pixels, steps in zip(split_letters(masks["STUDIO"]), (3, 3, 3, 3, 2, 3)):
        reveal(pixels, masks["STUDIO"], "white", lambda p: p % W + 0.25 * (p // W - 250), steps)
    frames[-1] = (frames[-1][0], FINAL)
    return frames


# ----------------------------------------------------------------------- GIF ---

def lzw(data, min_code_size):
    clear = 1 << min_code_size
    end = clear + 1
    out, acc, bits, size = bytearray(), 0, 0, min_code_size + 1

    def emit(code):
        nonlocal acc, bits
        acc |= code << bits
        bits += size
        while bits >= 8:
            out.append(acc & 255)
            acc >>= 8
            bits -= 8

    table, nxt = {}, end + 1
    emit(clear)
    current = data[0]
    for k in data[1:]:
        key = (current, k)
        if key in table:
            current = table[key]
            continue
        emit(current)
        if nxt < 4096:
            table[key] = nxt
            if nxt == (1 << size) and size < 12:
                size += 1
            nxt += 1
        else:
            emit(clear)
            table, nxt, size = {}, end + 1, min_code_size + 1
        current = k
    emit(current)
    emit(end)
    if bits:
        out.append(acc & 255)
    return bytes(out)


def encode(frames, delay_of):
    """Like the stock animation the pedal plays: one global palette, partial frames
    drawn over the previous one (the part of the screen that changed)."""
    out = bytearray(b"GIF89a" + struct.pack("<HHBBB", W, H, 0xF4, 0, 0) + PALETTE)   # 32 colours
    out += b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"
    previous = None
    for canvas, delay in frames:
        if previous is None:
            left, top, right, bottom = 0, 0, W, H
        else:
            changed = [p for p in range(W * H) if canvas[p] != previous[p]]
            assert changed, "repeated frame"
            left, right = min(p % W for p in changed), max(p % W for p in changed) + 1
            top, bottom = changed[0] // W, changed[-1] // W + 1
        data = lzw(b"".join(canvas[y * W + left:y * W + right] for y in range(top, bottom)), 5)
        out += b"\x21\xf9\x04\x04" + struct.pack("<H", delay_of(delay)) + b"\x00\x00"
        out += b"\x2c" + struct.pack("<HHHHB", left, top, right - left, bottom - top, 0) + b"\x05"
        out += b"".join(bytes([len(data[i:i + 255])]) + data[i:i + 255] for i in range(0, len(data), 255))
        out += b"\x00"
        previous = canvas
    return bytes(out + b";")


def main():
    frames = animation()
    pedal = encode(frames, lambda d: d)
    preview = encode(frames, lambda d: round(d * 0.8))    # viewers count in 10 ms
    with open(os.path.join(HERE, "hsm_boot_v%s.gif" % VERSION), "wb") as f:
        f.write(pedal)
    images = os.path.join(HERE, "..", "images")
    os.makedirs(images, exist_ok=True)
    with open(os.path.join(images, "boot.gif"), "wb") as f:
        f.write(preview)
    rgb = b"".join(PALETTE[3 * i:3 * i + 3] for i in frames[-1][0])
    subprocess.run(["magick", "-size", "%dx%d" % (W, H), "-depth", "8", "rgb:-",
                    os.path.join(images, "boot_last.png")], input=rgb, check=True)
    print("v%s: %d frames, %d bytes, %.2f s on the pedal"
          % (VERSION, len(frames), len(pedal), sum(d for _, d in frames) * 0.008))


if __name__ == "__main__":
    main()
