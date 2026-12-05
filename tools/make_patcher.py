"""Builds patcher.html: a single offline web page that turns the user's own copy of
Hotone's official Ampero Mini V2.2 firmware into HSM STUDIO.

    python3 ../firmware/build.py OFFICIAL.bin       # builds HSM_AMPERO_MINI_vX.Y.bin
    python3 make_patcher.py OFFICIAL.bin            # .bin or Hotone's .zip

The page carries only what differs from the official file (plus both SHA-256
values). It contains no complete firmware.
"""
import base64
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "firmware"))
sys.dont_write_bytecode = True
import build

TEMPLATE = os.path.join(HERE, "patcher_template.html")
OUTPUT = os.path.join(HERE, "..", "patcher.html")


def varint(value):
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        out.append(byte | (0x80 if value else 0))
        if not value:
            return bytes(out)


def delta(old, new):
    """Records of (gap since the previous record, length, new bytes)."""
    assert len(old) == len(new)
    out, at, previous, runs = bytearray(), 0, 0, 0
    while at < len(old):
        if old[at] == new[at]:
            at += 1
            continue
        end = at
        while end < len(old) and old[end] != new[end]:
            end += 1
        out += varint(at - previous) + varint(end - at) + new[at:end]
        previous = at = end
        runs += 1
    return bytes(out), runs


def main(official_path):
    official = build.read_input(official_path)
    new = open(build.OUTPUT, "rb").read()
    insert_at = 48 + struct.unpack_from("<I", official, 48)[0] + 0x1C + build.STOCK_ROM_LENGTH
    expanded = official[:insert_at] + bytes(build.ROM_EXTRA) + official[insert_at:]
    data, runs = delta(expanded, new)
    values = {
        "@VERSION@": build.VERSION,
        "@INPUT_SHA@": hashlib.sha256(official).hexdigest(),
        "@OUTPUT_SHA@": hashlib.sha256(new).hexdigest(),
        "@SIZE@": str(len(official)),
        "@INSERT_AT@": str(insert_at),
        "@INSERT@": str(build.ROM_EXTRA),
        "@NAME@": os.path.basename(build.OUTPUT),
        "@DELTA@": base64.b64encode(data).decode(),
    }
    page = open(TEMPLATE, encoding="utf-8").read()
    for key, value in values.items():
        assert key in page, key
        page = page.replace(key, value)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    changed = sum(a != b for a, b in zip(expanded, new))
    print("patcher.html: %d records, %d changed bytes, %d bytes of page"
          % (runs, changed, len(page.encode())))
    print("input ", values["@INPUT_SHA@"])
    print("output", values["@OUTPUT_SHA@"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
