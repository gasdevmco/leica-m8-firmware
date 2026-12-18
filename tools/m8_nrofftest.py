"""Private Blackfin spatial NR-off trial. Verify in memory, or write with --build."""
import argparse
from hashlib import sha256
from pathlib import Path

import bf_split
from m8_dngpatch import find_lump

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'build/test-standard-v2/m8-2_014-info-dial-lens-standard-v2.upd'
OUT = ROOT / 'build/test-nr-off/m8-2_014-standard-v2-nr-off.upd'
BASE_SHA = '25f8501c80d449d7533404ed63f33b3fb0025d699d93443731e81311982b8491'
TEST_SHA = 'e0fac93100f70bd30355027e8e0a0016f2e579869cfafe669f628948bec9808b'
SITES = {'A': 0xFEB15414, 'B': 0xFEB1D2A8}


def check(ok, label):
    if not ok:
        raise SystemExit(f'Failed check: {label}')


def candidate(base):
    check(sha256(base).hexdigest() == BASE_SHA, 'exact Standard v2 required')
    start, size = find_lump(base, b'BF')
    bf = base[start:start + size]
    result = bytearray(base)
    seen = []
    for core, addr, count, flags, data in bf_split.blocks(bf):
        if flags & (bf_split.ZERO | bf_split.IGNORE):
            continue
        offset = SITES[core] - addr
        if not (0 <= offset < count):
            continue
        check(bf.count(data) == 1, 'unique boot block')
        pos = start + bf.index(data) + offset
        # Existing positive-mode path: load enable mask, set bit 9, store.
        check(base[pos-2:pos+4] == bytes.fromhex('18a0 484a 18b0'), 'mask update')
        result[pos+1] = 0x4c  # BITCLR (R0, 0x9), same instruction width
        seen.append(core)
    check(seen == ['A', 'B'], 'both cores')
    changes = [i for i, (a, b) in enumerate(zip(base, result)) if a != b]
    check(changes == [0x10640B, 0x1164B9] and len(result) == len(base), 'exact diff')
    check(sha256(result).hexdigest() == TEST_SHA, 'trial hash')
    return bytes(result)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build', action='store_true')
    args = ap.parse_args()
    result = candidate(BASE.read_bytes())
    print('Static verification only. Untested on camera.', TEST_SHA)
    if args.build:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        if not OUT.exists():
            with OUT.open('xb') as f:
                f.write(result)
        check(OUT.read_bytes() == result, 'output readback')
        print(OUT)


if __name__ == '__main__':
    main()
