"""Unpacks the initial DTCM data (ARM scatter-loading) of a .bin."""
import os
import struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

def decompress(blob, src, size):
    out = bytearray()
    while len(out) < size:
        c = blob[src]; src += 1
        lit = c & 7
        if not lit:
            lit = blob[src]; src += 1
        run = c >> 4
        if not run:
            run = blob[src]; src += 1
        for _ in range(lit - 1):
            out.append(blob[src]); src += 1
        if c & 8:
            back = blob[src]; src += 1
            at = len(out) - back
            for k in range(run + 2):
                out.append(out[at + k])
        else:
            out += bytes(run)
    return bytes(out)

def tables(tag):
    R, M = lib.ROM[tag], lib.RAM[tag]
    a, b = struct.unpack_from('<II', R, 0x434)
    res = []
    for e in range((a + 0x434) & 0xffffffff, (b + 0x434) & 0xffffffff, 16):
        src, dst, size, fn = struct.unpack_from('<4I', R, e)
        if fn == 0x43c:
            blob, off = (M, src - 0x80000000) if src >= 0x80000000 else (R, src)
            res.append((dst, decompress(blob, off, size)[:size]))
        elif fn == 0x498:
            blob, off = (M, src - 0x80000000) if src >= 0x80000000 else (R, src)
            res.append((dst, bytes(blob[off:off + size])))
    return res

def load(cpu):
    for dst, data in tables(cpu.tag):
        for i, v in enumerate(data):
            cpu.mem[dst + i] = v
