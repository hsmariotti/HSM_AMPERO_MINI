"""Compiles hsm.c and hsm.s and links both at the address build.py uses.

    python3 assemble.py

Writes hsm_bin.py, which build.py imports. Only needed after changing one of the
sources. Requires a clang with ARM support (the one in Xcode works); the linking
is done here, without ld.
"""
import hashlib
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = ("hsm.s", "hsm.c", "scenes.c")
OUTPUT = os.path.join(HERE, "hsm_bin.py")
BASE = 0x80093000                      # free SDRAM, after the boot animation (ends 0x80092C66)
LIMIT = 0x80099000                     # from here to 0x8009F000: build.py's tables

TARGET = ["--target=thumbv7em-none-eabi", "-mcpu=cortex-m7", "-mthumb"]
CFLAGS = ["-Os", "-std=c11", "-ffreestanding", "-fno-builtin", "-fno-pic",
          "-mfloat-abi=soft", "-fno-common", "-fno-exceptions", "-fno-unwind-tables",
          "-fno-asynchronous-unwind-tables", "-Wall", "-Wextra", "-Werror"]


def source_digest():
    h = hashlib.sha256()
    for name in SOURCES:
        h.update(open(os.path.join(HERE, name), "rb").read())
    return h.hexdigest()


class Object:
    def __init__(self, data):
        assert data[:6] == b"\x7fELF\x01\x01", "not a little-endian ELF32 object"
        self.data = data
        shoff, = struct.unpack_from("<I", data, 32)
        entsize, count, names = struct.unpack_from("<HHH", data, 46)
        self.sections = [struct.unpack_from("<10I", data, shoff + i * entsize)
                         for i in range(count)]
        self.names = [self._string(self.sections[names], s[0]) for s in self.sections]
        table = next(s for s in self.sections if s[1] == 2)          # SHT_SYMTAB
        strings = self.sections[table[6]]
        self.symbols = []
        for at in range(table[4], table[4] + table[5], 16):
            name, value, size, info, other, shndx = struct.unpack_from("<IIIBBH", data, at)
            self.symbols.append((self._string(strings, name), value, info, shndx))
        self.address = {}

    def _string(self, section, offset):
        start = section[4] + offset
        return self.data[start:self.data.index(b"\0", start)].decode()


def thumb_branch_addend(first, second):
    s = (first >> 10) & 1
    j1, j2 = (second >> 13) & 1, (second >> 11) & 1
    value = (s << 24) | ((j1 ^ s ^ 1) << 23) | ((j2 ^ s ^ 1) << 22) \
        | ((first & 0x3FF) << 12) | ((second & 0x7FF) << 1)
    return value - (1 << 25) if s else value


def thumb_branch_encode(first, second, offset):
    assert -(1 << 24) <= offset < (1 << 24) and offset % 2 == 0, "branch out of range"
    s = (offset >> 24) & 1
    j1 = ((offset >> 23) & 1) ^ s ^ 1
    j2 = ((offset >> 22) & 1) ^ s ^ 1
    first = (first & 0xF800) | (s << 10) | ((offset >> 12) & 0x3FF)
    second = (second & 0xD000) | (j1 << 13) | (j2 << 11) | ((offset >> 1) & 0x7FF)
    return first, second


def mov_immediate(first, second):
    return ((first & 15) << 12) | (((first >> 10) & 1) << 11) \
        | (((second >> 12) & 7) << 8) | (second & 0xFF)


def mov_encode(first, second, value):
    first = (first & 0xFBF0) | (((value >> 11) & 1) << 10) | (value >> 12)
    second = (second & 0x8F00) | (((value >> 8) & 7) << 12) | (value & 0xFF)
    return first, second


def link(objects):
    image = bytearray()
    for obj in objects:
        for index, section in enumerate(obj.sections):
            kind, flags, offset, size, align = section[1], section[2], section[4], section[5], section[8]
            # SHF_ALLOC; the unwind tables (.ARM.exidx) stay out of the firmware
            if not flags & 2 or not size or kind == 0x70000001 \
                    or obj.names[index].startswith(".ARM."):
                continue
            align = max(align, 4)
            image += bytes(-len(image) % align)
            obj.address[index] = BASE + len(image)
            image += bytes(size) if kind == 8 else obj.data[offset:offset + size]

    defined = {}
    for obj in objects:
        for name, value, info, shndx in obj.symbols:
            if info >> 4 and shndx in obj.address:               # global, defined
                assert name not in defined, "duplicate symbol: " + name
                defined[name] = obj.address[shndx] + value

    for obj in objects:
        for section in obj.sections:
            if section[1] != 9 or section[7] not in obj.address:  # SHT_REL
                assert section[1] != 4 or section[7] not in obj.address, "unexpected RELA"
                continue
            base = obj.address[section[7]]
            for at in range(section[4], section[4] + section[5], 8):
                offset, info = struct.unpack_from("<II", obj.data, at)
                name, value, sinfo, shndx = obj.symbols[info >> 8]
                kind = info & 0xFF
                if shndx == 0:
                    assert name in defined, "undefined symbol: " + name
                    target = defined[name]
                elif shndx == 0xFFF1:
                    target = value
                else:
                    target = obj.address[shndx] + value
                place = base + offset
                where = place - BASE
                if kind == 2:                                     # ABS32
                    addend, = struct.unpack_from("<I", image, where)
                    struct.pack_into("<I", image, where, (target + addend) & 0xFFFFFFFF)
                    continue
                first, second = struct.unpack_from("<HH", image, where)
                if kind in (10, 30):                              # THM_CALL / JUMP24
                    distance = (target & ~1) + thumb_branch_addend(first, second) - place
                    first, second = thumb_branch_encode(first, second, distance)
                elif kind in (47, 48):                            # THM_MOVW / MOVT
                    addend = mov_immediate(first, second)
                    addend -= (addend & 0x8000) << 1
                    full = (target + addend) & 0xFFFFFFFF
                    first, second = mov_encode(first, second,
                                               full >> 16 if kind == 48 else full & 0xFFFF)
                else:
                    raise SystemExit("unhandled relocation %d (%s)" % (kind, name))
                struct.pack_into("<HH", image, where, first, second)
    return bytes(image), defined


def main():
    objects = []
    with tempfile.TemporaryDirectory() as folder:
        for name in SOURCES:
            out = os.path.join(folder, name + ".o")
            flags = CFLAGS if name.endswith(".c") else []
            subprocess.run(["clang"] + TARGET + flags + ["-c", os.path.join(HERE, name), "-o", out],
                           check=True)
            objects.append(Object(open(out, "rb").read()))
    code, symbols = link(objects)
    code += bytes(-len(code) % 4)
    assert BASE + len(code) <= LIMIT, "code too large: %d bytes" % len(code)
    lines = ["# Written by assemble.py from hsm.s, hsm.c and scenes.c. Do not edit.",
             'SOURCE_SHA256 = "%s"' % source_digest(),
             "BASE = 0x%08X" % BASE,
             "CODE = bytes.fromhex("]
    text = code.hex()
    lines += ['    "%s"' % text[i:i + 72] for i in range(0, len(text), 72)]
    lines += [")", "SYMBOLS = {"]
    lines += ['    "%s": 0x%08X,' % (n, symbols[n]) for n in sorted(symbols)]
    lines += ["}", ""]
    with open(OUTPUT, "w", newline="\n") as f:
        f.write("\n".join(lines))
    print("written: %s (%d bytes at 0x%08X)" % (OUTPUT, len(code), BASE))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
