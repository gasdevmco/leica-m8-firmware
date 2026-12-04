#!/usr/bin/env python3
"""
M16C lump (Motorola S-records, body controller) -> flat binary of its flash. Read-only.

The lump holds S2 records (24-bit addresses) in 0xC0000-0xFFFFF: the 256 KB flash of the
M16C/62P (M30624FG). Unused bytes are 0xFF (erased flash). Checks every record's checksum.

    python3 tools/m16c_srec.py work/split-2.014/M16C.bin work/m16c-2.014.bin
    -> image of 0xC0000-0xFFFFF (262,144 bytes); load it at 0xC0000.
"""
import sys

BASE, SIZE = 0xC0000, 0x40000


def parse(path):
    img = bytearray(b'\xff' * SIZE)
    used = 0
    for n, line in enumerate(open(path, errors='strict'), 1):
        line = line.strip()
        if not line:
            continue
        assert line[0] == 'S', 'line %d: not an S-record' % n
        kind = line[1]
        raw = bytes.fromhex(line[2:])
        assert len(raw) == raw[0] + 1, 'line %d: bad length' % n
        assert (sum(raw) & 0xFF) == 0xFF, 'line %d: bad checksum' % n
        if kind in '123':
            al = int(kind) + 1
            addr = int.from_bytes(raw[1:1 + al], 'big')
            data = raw[1 + al:-1]
            assert BASE <= addr and addr + len(data) <= BASE + SIZE, 'line %d: outside flash' % n
            img[addr - BASE:addr - BASE + len(data)] = data
            used += len(data)
    return img, used


def main():
    img, used = parse(sys.argv[1])
    open(sys.argv[2], 'wb').write(img)
    print('%d data bytes; image 0x%X-0x%X -> %s' % (used, BASE, BASE + SIZE - 1, sys.argv[2]))


if __name__ == '__main__':
    main()
