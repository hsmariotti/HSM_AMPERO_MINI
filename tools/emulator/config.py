"""Paths shared by every script in this folder.

Hotone's firmware is NOT part of this repository. Before running anything, get the
official V2.2 package from Hotone and point this folder at it, either by

    export AMPERO_OFFICIAL=/path/to/"Ampero Mini_firmware_V2.2.bin"      (or the .zip)

or by dropping that file into tools/emulator/official/ (that folder is git-ignored).
The file is checked against the SHA-256 that firmware/build.py expects, and the patched
firmware that the suites run is built from it with firmware/build.py (also automatically,
the first time, if it does not exist yet).
"""
import hashlib
import os
import sys
import zipfile

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FIRMWARE = os.path.join(REPO, "firmware")
WORK = os.path.join(HERE, "work")                     # scratch files and generated images
DROP = os.path.join(HERE, "official")                 # optional place for Hotone's file
OFFICIAL_SHA256 = "2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c"

for path in (HERE, FIRMWARE):
    if path not in sys.path:
        sys.path.insert(0, path)


def die(message):
    sys.exit("\n" + message + "\n")


def _find_official():
    given = os.environ.get("AMPERO_OFFICIAL")
    if given:
        if not os.path.isfile(given):
            die("AMPERO_OFFICIAL points to a file that does not exist: " + given)
        return given
    if os.path.isdir(DROP):
        for name in sorted(os.listdir(DROP)):
            if name.lower().endswith((".bin", ".zip")):
                return os.path.join(DROP, name)
    die("Hotone's official V2.2 firmware was not found.\n"
        "Download it from Hotone, then either set AMPERO_OFFICIAL=/path/to/file (.bin or .zip)\n"
        "or copy it into " + DROP + "\n"
        "See tools/emulator/README.md.")


def _official_bin():
    """The official firmware as a plain .bin on disk (extracted from the .zip if needed)."""
    source = _find_official()
    with open(source, "rb") as f:
        data = f.read()
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".bin")]
            if len(names) != 1:
                die("expected exactly one .bin inside " + source)
            data = z.read(names[0])
    if hashlib.sha256(data).hexdigest() != OFFICIAL_SHA256:
        die("This is not Hotone's official V2.2 firmware (SHA-256 differs):\n  " + source)
    os.makedirs(WORK, exist_ok=True)
    out = os.path.join(WORK, "official_V2.2.bin")
    if not os.path.isfile(out) or open(out, "rb").read() != data:
        with open(out, "wb") as f:
            f.write(data)
    return out


def _built_bin(official):
    import build                                    # firmware/build.py
    if not os.path.isfile(build.OUTPUT):
        print("building the patched firmware with firmware/build.py ...", flush=True)
        build.build(official)
    return build.OUTPUT


OFFICIAL = _official_bin()                            # Hotone's V2.2, byte for byte
BUILT = _built_bin(OFFICIAL)                          # what the suites test
NEW = BUILT                                           # short name used by the suites
