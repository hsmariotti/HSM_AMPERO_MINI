#!/usr/bin/env python3
"""Draws the boot animation from hsm_logo_800x480.svg.

    python3 make_boot_gif.py

The version written in the lower right corner comes from the VERSION file.

Writes:
  hsm_boot_vX.Y.gif         the animation build.py puts in the firmware (times in 8 ms)
  ../images/boot.gif        the same one with times adjusted for computer viewers
  ../images/boot_last.png   the last frame

The background (both panels and the "Firmware vX.Y" text) is there from the
start; only the logo letters move: H, S and M rise from the bottom and then
S-T-U-D-I-O are "painted" from left to right. Needs "sips" (macOS), ImageMagick
("magick") and the Ubuntu Bold font (another one can be given in the FONT
variable). build.py needs none of this: it uses the ready made GIF.
"""
import os
import re
import struct
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "hsm_logo_800x480.svg")
W, H = 800, 480
NAVY, GOLD = (0x11, 0x17, 0x22), (0xFC, 0xB7, 0x12)
LEVELS = 8                                    # shades between the navy and the yellow
TEXT_COLOR = (0xA8, 0x77, 0x00)               # dark yellow of the version text
TEXT_SIZE, TEXT_RIGHT, TEXT_BOTTOM = 22, 18, 12
# 16 colours: 0..7 from navy to yellow; 8..15 from yellow to dark yellow
PALETTE = bytes([round(NAVY[c] + (GOLD[c] - NAVY[c]) * k / (LEVELS - 1))
                 for k in range(LEVELS) for c in range(3)] +
                [round(GOLD[c] + (TEXT_COLOR[c] - GOLD[c]) * k / LEVELS)
                 for k in range(1, LEVELS + 1) for c in range(3)])
FONT = os.environ.get("FONT") or os.path.expanduser("~/Library/Fonts/Ubuntu-Bold.ttf")
VERSION = open(os.path.join(HERE, "VERSION")).read().strip()

# times in firmware units (1 = 8 ms)
BACKGROUND, STEP, AFTER_HSM, FINAL = 25, 5, 30, 150


# --------------------------------------------------------------------- masks ---

def render_masks():
    """Coverage (0..255) of the dark panel, of H, S, M and of the STUDIO text."""
    svg = open(SOURCE).read()
    paths = [re.search(r'\bd="([^"]*)"', tag).group(1) for tag in re.findall(r"<path\b[^>]*/>", svg)]
    assert len(paths) == 6, "the SVG changed: expected 6 shapes"
    head = svg[:svg.index("<style>")]
    masks = {}
    with tempfile.TemporaryDirectory() as folder:
        for name, index in (("panel", 1), ("M", 2), ("H", 3), ("S", 4), ("STUDIO", 5)):
            base = os.path.join(folder, name)
            with open(base + ".svg", "w") as f:
                f.write(head + '<rect x="-100" y="-600" width="2000" height="1800" fill="#ffffff"/>'
                        '<path d="%s" fill="#000000"/></svg>' % paths[index])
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
            if 678 <= left < 681:
                letter = 4
            elif left < 300:                              # S+T+U: slanted cut
                u = p % W + 0.25 * (p // W - 250)
                letter = 0 if u < 375 else 1 if u < 439 else 2
            else:
                letter = 3 if left < 600 else 4 if left < 680 else 5
            labels[p] = letter
    edge = list(labels)                                   # soft edges follow the nearest letter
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
    """Coverage (0..255) of the version text in the lower right corner."""
    assert os.path.exists(FONT), "font not found: %s (set the FONT variable)" % FONT
    mask = subprocess.run(
        ["magick", "-size", "%dx%d" % (W, H), "xc:black", "-font", FONT, "-pointsize", str(TEXT_SIZE),
         "-fill", "white", "-gravity", "SouthEast",
         "-annotate", "+%d+%d" % (TEXT_RIGHT, TEXT_BOTTOM), "Firmware v" + VERSION,
         "-depth", "8", "gray:-"], check=True, capture_output=True).stdout
    assert len(mask) == W * H and max(mask) > 200
    return mask


# -------------------------------------------------------------------- frames ---

def animation():
    """List of (full screen as palette indices, time)."""
    masks = render_masks()
    tone = [1 - v / 255 for v in masks["panel"]]          # 0 = navy, 1 = yellow
    index = lambda t: min(LEVELS - 1, max(0, round(t * (LEVELS - 1))))
    canvas = bytearray(index(t) for t in tone)
    for p, cover in enumerate(version_text()):            # already part of the background
        step = round(cover / 255 * LEVELS)
        if step:
            assert canvas[p] == LEVELS - 1, "the version text left the yellow panel"
            canvas[p] = LEVELS - 1 + step
    frames = [(bytes(canvas), BACKGROUND)]

    def reveal(pixels, mask, gold_ink, key, steps):
        low, high = min(map(key, pixels)), max(map(key, pixels))
        done = set()
        for step in range(1, steps + 1):
            limit = low + (high - low) * step / steps
            for p in pixels:
                if p not in done and key(p) <= limit:
                    done.add(p)
                    cover = mask[p] / 255
                    tone[p] = tone[p] + (1 - tone[p]) * cover if gold_ink else tone[p] * (1 - cover)
                    canvas[p] = index(tone[p])
            frames.append((bytes(canvas), STEP))

    for name in ("H", "S", "M"):                          # from the bottom up
        pixels = [p for p in range(W * H) if masks[name][p]]
        reveal(pixels, masks[name], True, lambda p: -(p // W), 5)
    frames[-1] = (frames[-1][0], AFTER_HSM)

    for pixels, steps in zip(split_letters(masks["STUDIO"]), (3, 3, 3, 3, 2, 3)):
        reveal(pixels, masks["STUDIO"], False, lambda p: p % W + 0.25 * (p // W - 250), steps)
    frames[-1] = (frames[-1][0], FINAL)
    return frames


# ----------------------------------------------------------------------- GIF ---

def lzw(data, min_code_size=8):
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
    """The same structure as the stock animation the pedal plays (8 bit LZW and
    partial frames drawn over the previous one), with a 16 colour palette."""
    out = bytearray(b"GIF89a" + struct.pack("<HHBBB", W, H, 0x83, 0, 0) + PALETTE)
    out += b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"
    previous = None
    for canvas, delay in frames:
        if previous is None:
            left, top, right, bottom, table = 0, 0, W, H, b""
        else:
            changed = [p for p in range(W * H) if canvas[p] != previous[p]]
            assert changed, "repeated frame"
            left, right = min(p % W for p in changed), max(p % W for p in changed) + 1
            top, bottom = changed[0] // W, changed[-1] // W + 1
            table = PALETTE
        data = lzw(b"".join(canvas[y * W + left:y * W + right] for y in range(top, bottom)))
        out += b"\x21\xf9\x04\x04" + struct.pack("<H", delay_of(delay)) + b"\x00\x00"
        out += b"\x2c" + struct.pack("<HHHHB", left, top, right - left, bottom - top, 0x83 if table else 0)
        out += table + b"\x08"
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
