#!/usr/bin/env python3
"""
Split the BF lump (Blackfin BF561 boot stream, both cores) into its memory blocks. Read-only.

Format (FINDINGS "BF lump"): core A starts with a 4-byte global header 0xA00000DE; then blocks
{u32 address, u32 count, u16 flags, data}. Flags: 0x0001 zero-fill (no data in the stream),
0x0010 ignore (data in the stream, not loaded), 0x8000 last block of a core. Core B follows core A
(no global header). The stream ends exactly at the end of the lump.

Writes OUT/<core>_<ADDR>.bin for every loaded data block and OUT/blocks.txt (all blocks, also
zero-fill / ignore). Usage:
    python3 tools/bf_split.py work/split-2.014/BF.bin work/bf-2.014
"""
import os, struct, sys

ZERO, IGNORE, LAST = 0x0001, 0x0010, 0x8000


def blocks(d):
    """Yield (core, addr, count, flags, data or None) for every block of both cores."""
    assert struct.unpack_from('<I', d, 0)[0] == 0xA00000DE, 'no BF561 global header'
    p, core = 4, 'A'
    while True:
        addr, cnt, fl = struct.unpack_from('<IIH', d, p)
        p += 10
        data = None
        if not fl & ZERO:
            data = d[p:p + cnt]
            assert len(data) == cnt, 'truncated block'
            p += cnt
        yield core, addr, cnt, fl, data
        if fl & LAST:
            if core == 'B':
                break
            core = 'B'
    assert p == len(d), 'stream ends at %d, lump is %d bytes' % (p, len(d))


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    lines = []
    for core, addr, cnt, fl, data in blocks(open(src, 'rb').read()):
        kind = 'zero' if fl & ZERO else 'ignore' if fl & IGNORE else 'data'
        lines.append('%s %08X %6d %04X %s' % (core, addr, cnt, fl, kind))
        if kind == 'data':
            open(os.path.join(out, '%s_%08X.bin' % (core, addr)), 'wb').write(data)
    open(os.path.join(out, 'blocks.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
