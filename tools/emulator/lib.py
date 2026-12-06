"""Slices a firmware image into its ROM and SDRAM parts and disassembles ranges of it
(clang assembles a .inst dump, objdump prints it back as text, which emu3.py interprets).

Needs clang and an objdump that understands Thumb-2 (LLVM's; on macOS the Xcode command
line tools provide both). Set CLANG / OBJDUMP if yours have other names."""
import os
import re
import struct
import subprocess
import tempfile

CLANG = os.environ.get("CLANG", "clang")
OBJDUMP = os.environ.get("OBJDUMP", "objdump")

fw = {}                  # tag -> the whole firmware file (filled in by emu3.image)
ROM, RAM = {}, {}        # tag -> program ROM, SDRAM image


def seg(n):
    p = fw[n][48:]
    t = struct.unpack_from('<8I', p, 0)
    return [p[t[i * 2]:t[i * 2] + t[i * 2 + 1]] for i in range(4)]


def parts(n):
    s = seg(n)[0]
    L = struct.unpack_from('<I', s, 4)[0]
    return s[0x1c:0x1c + L], s[0x1c + L:]


def dis(n, a, b, pretty=True):
    if a >= 0x80000000:
        r = RAM[n][a - 0x80000000:b - 0x80000000]
    else:
        r = ROM[n][a:b]
    src = '.syntax unified\n.thumb\n.text\n' + ''.join(
        '.inst.n 0x%04x\n' % v for v in struct.unpack('<%dH' % (len(r) // 2), r[:len(r) // 2 * 2]))
    tmp = tempfile.gettempdir()
    asm = os.path.join(tmp, 'ampero_d%d.s' % os.getpid())
    obj = os.path.join(tmp, 'ampero_d%d.o' % os.getpid())
    with open(asm, 'w') as f:
        f.write(src)
    subprocess.run([CLANG, '--target=thumbv7em-none-eabi', '-mcpu=cortex-m7', '-c', asm, '-o', obj], check=True)
    out = subprocess.run([OBJDUMP, '-d', '--no-show-raw-insn', '--mcpu=cortex-m7', obj],
                         capture_output=True, text=True, check=True).stdout
    res = []
    for l in out.splitlines():
        mm = re.match(r'\s*([0-9a-f]+):\s+(.*)', l)
        if mm:
            off = int(mm.group(1), 16)
            txt = re.sub(r'\s+', ' ', mm.group(2))
            # fix the targets of relative branches
            txt = re.sub(r'\b(b[a-z.]*|cbz r\d+,|cbnz r\d+,)\s+0x([0-9a-f]+) <[^>]*>',
                         lambda k: '%s 0x%x' % (k.group(1), int(k.group(2), 16) + a), txt)
            res.append((a + off, txt))
    return res


def show(n, a, b):
    for addr, t in dis(n, a, b):
        print('%x: %s' % (addr, t))
