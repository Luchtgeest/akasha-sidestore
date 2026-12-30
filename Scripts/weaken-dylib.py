#!/usr/bin/env python3
# Modified for personal use, 2026-12-31
"""Make the runner's links to the test frameworks weak, in place.

Those frameworks are not in the app: they come from the developer disk image. When it is not
mounted, dyld kills the app before any code runs. With weak links the app starts, and
iCTRLCompat/DiveFront.m says what is missing. When the image is mounted nothing changes.

Two edits, no size change: LC_LOAD_DYLIB -> LC_LOAD_WEAK_DYLIB for the matching libraries, and
the weak bit on every import from them (LC_DYLD_CHAINED_FIXUPS; in an LC_DYLD_INFO binary the
load command alone is enough for dyld to bind to null).

Usage: weaken-dylib.py <macho>
"""
import re
import struct
import sys

FAT_MAGIC, MH_MAGIC_64 = 0xCAFEBABE, 0xFEEDFACF
LOAD, WEAK, REEXPORT, LAZY, UPWARD = 0x0C, 0x80000018, 0x8000001F, 0x20, 0x80000023
CHAINED = 0x80000034
WANT = re.compile(r"/(lib)?(XCTest|XCTestCore|XCTestSupport|XCTAutomationSupport|XCUIAutomation|XCUnit|Testing|XCTestSwiftSupport)(\.|$)")


def weaken(buf, base):
    if struct.unpack_from("<I", buf, base)[0] != MH_MAGIC_64:
        sys.exit("not a 64-bit Mach-O")
    names, ordinals, seen, fix = [], set(), 0, None
    off = base + 32
    for _ in range(struct.unpack_from("<I", buf, base + 16)[0]):
        cmd, size = struct.unpack_from("<II", buf, off)
        if cmd in (LOAD, WEAK, REEXPORT, LAZY, UPWARD):
            seen += 1                                   # ordinals count every kind, from 1
            a = off + struct.unpack_from("<I", buf, off + 8)[0]
            name = bytes(buf[a:buf.index(b"\0", a)]).decode()
            if WANT.search(name) and cmd in (LOAD, WEAK):
                struct.pack_into("<I", buf, off, WEAK)
                ordinals.add(seen)
                names.append(name)
        elif cmd == CHAINED:
            fix = base + struct.unpack_from("<I", buf, off + 8)[0]
        off += size
    if not names:
        sys.exit("no test framework is linked: nothing to weaken")
    n = 0
    if fix is not None:
        _ver, _starts, imports, _symbols, count, fmt = struct.unpack_from("<6I", buf, fix)
        step, width, bit = {1: (4, "<I", 8), 2: (8, "<I", 8), 3: (16, "<Q", 16)}[fmt]
        for i in range(count):
            p = fix + imports + i * step
            v = struct.unpack_from(width, buf, p)[0]
            if v & ((1 << bit) - 1) in ordinals:
                struct.pack_into(width, buf, p, v | 1 << bit)
                n += 1
    return names, n


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    buf = bytearray(open(path, "rb").read())
    bases = [0]
    if struct.unpack_from(">I", buf, 0)[0] == FAT_MAGIC:
        bases = [struct.unpack_from(">I", buf, 8 + 20 * i + 8)[0] for i in range(struct.unpack_from(">I", buf, 4)[0])]
    for b in bases:
        names, n = weaken(buf, b)
        print("   weak:", ", ".join(x.rsplit("/", 1)[-1] for x in names), f"({n} imports)")
    open(path, "wb").write(buf)


main()
