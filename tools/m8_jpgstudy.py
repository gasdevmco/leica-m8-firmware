"""Read-only M8 2.014 JPEG table audit and Blackfin threshold model.

    work/venv/bin/python tools/m8_jpgstudy.py firmware/stock/m8-2_014.upd fromcameraimports/*.JPG

The JPEG headers give actual quantization and sampling. Noise thresholds are
model examples with unity white balance, not measurements of the photographs.
"""
import argparse
from collections import Counter
from pathlib import Path
import struct

from PIL import Image, JpegImagePlugin

import m8_dngpatch as d
import m8_profile as mp


def quant_tables(base, quality):
    """PXA 0x756AC, 0x75644 for quality 1..100 and 8-bit quantizers."""
    scale = 5000 // quality if quality < 50 else 200 - 2 * quality
    return tuple(tuple(max(1, min(255, (x * scale + 50) // 100)) for x in table)
                 for table in base)


def threshold(seed, exponent, gain=16384):
    """Model 0xFEB10846..0xFEB1095A for positive fixed-point gains."""
    value = (seed << exponent) * gain // 16384
    shift = max(1, (value - 1).bit_length())
    return 1 << shift


def audit(path, base):
    with Image.open(path) as im:
        if not isinstance(im, JpegImagePlugin.JpegImageFile):
            raise ValueError(f'Expected JPEG: {path}')
        iso = im.getexif().get_ifd(0x8769).get(0x8827)
        sampling = {0: '4:4:4', 1: '4:2:2', 2: '4:2:0'}.get(
            JpegImagePlugin.get_sampling(im), 'other')
        matches = []
        if set(im.quantization) == {0, 1} and [c[3] for c in im.layer] == [0, 1, 1]:
            tables = tuple(tuple(im.quantization[k]) for k in (0, 1))
            matches = [q for q in range(1, 101) if quant_tables(base, q) == tables]
        return im.size, sampling, tuple(matches), str(iso)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock', type=Path)
    parser.add_argument('photos', nargs='+', type=Path)
    args = parser.parse_args()
    gamma = mp.stock_gamma(args.stock)  # checks stock SHA-256 before using offsets
    pxa = d.pxa_of(args.stock.read_bytes())
    base = [pxa[addr-d.PXA_BASE:addr-d.PXA_BASE+64] for addr in (0xE1744, 0xE1704)]
    groups = Counter(audit(path, base) for path in args.photos)
    for (size, sampling, quality, iso), count in sorted(groups.items()):
        print(f'{count:3} JPEGs  {size}  ISO {iso}  {sampling}  matching Q {list(quality)}')

    seed, = struct.unpack_from('<I', gamma, 0x1CC)
    print('GAMMA +0x1CC =', seed)
    print('Model only, unity gain, exponent 0 through 4')
    for value in (seed, 36, 32, 20):
        print(value, [threshold(value, e) for e in range(5)])


if __name__ == '__main__':
    main()
