"""Exact 2.014 NR menu add-on. Regenerate and verify with m8_nrmenutest.py."""
from hashlib import sha256
import struct

import bf_split
import m8_dngpatch as d

CODE = 0x2a4c0
BASE_SHA = 'da3377a6ef5fdac453e5a531407b664b9cb9e4bdec98a75f01eae96ba3e965f9'

TRIAL_SHA = 'afc504f70ac6f19bda175762de352e51efc22445e676da6748564ef9d6880973'

ENTRY = {'nr_shot': 0, 'nr_commit': 12, 'nr_load': 52}
ARM = bytes.fromhex(
    '68319fe50430d3e51eff2fe15cc19fe500209ce5000052e354f19f05010052e14cf19f15443091e5010053e3'
    '0430cc951eff2fe19920c7e5ff412de92c419fe5005094e5756e87e2086086e20080a0e3000055e32900001a'
    '200096e5200010e33400001a3c8096e5000058e33100000a400098e5060050e12e00001ae000a0e30fe0a0e1'
    'ecf09fe5000050e32900000a0050a0e10010a0e3e020a0e3042052e2021085e7fcffff1a0100a0e3b015d6e1'
    '0020a0e30030a0e30f002de90500a0e198108fe20720a0e184308fe20fe0a0e1a4f09fe510d08de2400095e5'
    '0010a0e33c1080e53c5086e5406085e5580085e23c8080e5400088e5005084e52080a0e30400d4e5440085e5'
    '200096e5201095e5012020e0028088e1300000e23010c1e3001081e1201085e5200018e30100000a00e08fe2'
    '000000eaff81bde80dc0a0e170d82de904b04ce20750a0e1276ba0e328f09fe5a8f60d00a0f60d0000000000'
    '4e6f69736520526564756374696f6e0010321500ac08050080880b001c630500f8330500'
)

# Two cores, identical snippets. GNU bfin-elf-as, little endian.
# Read sharpening and NR separately. For a JPEG, use 5 + 256*NR as
# transient cfg+34. Review and DNG keep their old mode 0.
# Save that value in callee-saved R4 after the setup loop's last R4 use.
# Restore the low byte before geometry setup, then test R4 >> 8 for bit 9.
BF = [
    (0xfeb169a0, 0xfeb1e65c,
     'a8e41b00 a9e41a00 404f 0856 8042 3f0c d8b3 0060 0418 170c 2960 0106',
     'a9e41b00 a8e41a00 414f 2964 0000 3f0c d8b3 0060 0418 170c 0000 0106'),
    (0xfeb15256, 0xfeb1d0ea, '68a3 000d 0e18 0000 0000 0000', '6ca3 040d 0e18 0000 6043 68b3'),
    (0xfeb15618, 0xfeb1d4ac, '0060 e8b3 68b3', '0460 ecb3 6cb3'),
    (0xfeb1540a, 0xfeb1d29e, '18e49d01', '82c6c401'),
]


def check(ok, label):
    if not ok:
        raise SystemExit(f'Failed check: {label}')


def apply(base):
    check(sha256(base).hexdigest() == BASE_SHA, 'v0.14.0 INFO + dial + lens base')
    out = bytearray(base)
    start, size = d.find_lump(base, b'BF')
    bf = base[start:start+size]
    sites = set()
    for core, addr, count, flags, data in bf_split.blocks(bf):
        if flags & (bf_split.ZERO | bf_split.IGNORE):
            continue
        for a, b, old, new in BF:
            site = a if core == 'A' else b
            old, new = bytes.fromhex(old), bytes.fromhex(new)
            if addr <= site < addr + count:
                check(bf.count(data) == 1 and len(old) == len(new), 'unique BF block')
                i = start + bf.index(data) + site - addr
                check(out[i:i+len(old)] == old, hex(site))
                out[i:i+len(old)] = new
                sites.add(site)
    check(len(sites) == 2 * len(BF), 'dual core sites')
    p, _ = d.find_lump(base, b'PXA')
    code = ARM
    i = p + CODE - d.PXA_BASE
    check(CODE + len(code) <= 0x2a75c and out[i:i+len(code)] == d.UDF*(len(code)//4), 'PXA padding')
    out[i:i+len(code)] = code
    for va, name, orig in [(0x214a0, 'nr_shot', 0xe1a03421),
                           (0x524b0, 'nr_commit', int.from_bytes(d.bl(0x524b0, 0x508ac), 'little')),
                           (0x52fd0, 'nr_load', 0xe5c72099)]:
        i = p + va - d.PXA_BASE
        check(struct.unpack_from('<I', out, i)[0] == orig, hex(va))
        out[i:i+4] = d.bl(va, CODE + ENTRY[name])
    check(sha256(out).hexdigest() == TRIAL_SHA, 'camera-tested NR menu hash')
    return bytes(out)
