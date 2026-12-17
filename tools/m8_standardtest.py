"""Reproduce the private sRGB Standard v2 trial from a local M8 Film Standard file.

Run with the developer Python environment. See docs/RAW_PROFILES.md for usage.
"""
import argparse
import hashlib
from pathlib import Path
import struct

import numpy as np

import m8_dngpatch as d
import m8_profile as mp

ROOT = Path(__file__).resolve().parents[1]
BASE_SHA = 'da3377a6ef5fdac453e5a531407b664b9cb9e4bdec98a75f01eae96ba3e965f9'
TONE_SHA = '188092d11810cdecd1dd47b168a0d090f7ba61c192938a1a978ae63f05a603d9'
TRIAL_SHA = '25f8501c80d449d7533404ed63f33b3fb0025d699d93443731e81311982b8491'
OUTPUT = ROOT / 'build/test-standard-v2/m8-2_014-info-dial-lens-standard-v2.upd'


def check(ok, label):
    if not ok:
        raise SystemExit(f'Failed check: {label}')


def verify(data, expected, label):
    check(hashlib.sha256(data).hexdigest() == expected, label)


def preview_curve(data):
    """Approximate the first knot set in linear light, then encode as sRGB."""
    check(len(data) >= 66 and struct.unpack_from('>2sII', data) == (b'MM', 6, 7),
          'expected M8 Film Standard format')
    x, y = (np.array(struct.unpack_from('>14I', data, 10)).reshape(-1, 2) / 0xffffffff).T
    check(np.all(np.diff(x) > 0) and np.all(np.diff(y) > 0)
          and x[0] == y[0] == 0 and x[-1] == y[-1] == 1, 'curve knots')

    # Cubic Hermite interpolation with harmonic mean slopes at interior knots.
    slopes = np.diff(y) / np.diff(x)
    m = np.r_[slopes[0], 2 / (1 / slopes[:-1] + 1 / slopes[1:]), slopes[-1]]
    v = np.linspace(0, 1, mp.N)
    i = np.maximum(0, np.searchsorted(x, v) - 1)
    h = x[i + 1] - x[i]
    u = (v - x[i]) / h
    t = (y[i] + (y[i + 1] - y[i]) * u**2 * (3 - 2*u)
         + h * u * (1 - u) * ((1 - u) * m[i] - u * m[i + 1]))
    check(np.all(np.diff(t) >= 0), 'monotone response')
    encoded = np.where(t <= .0031308, 12.92*t, 1.055*t**(1/2.4) - .055)
    return np.rint(255 * encoded).astype('uint8').tobytes()


def candidate(stock, tone):
    verify(tone, TONE_SHA, 'version 2 preview curve')
    _, base = d.build_file(stock, 'dng', 'info', 'lenspad', 'serial', True)
    verify(base, BASE_SHA, 'v0.14.0 INFO + dial + lens')
    lo, hi = d.gamma_curves_span(base)
    verify(base[lo:hi], d.GAMMA_CURVES_STOCK_SHA, 'original curves')
    start = lo + (5 + mp.STD) * mp.N
    end = start + mp.N
    result = base[:start] + tone + base[end:]
    check(len(result) == len(base) and result[:start] + stock[start:end] + result[end:] == base,
          'only sRGB Standard changed')
    verify(result, TRIAL_SHA, 'installed trial')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('curve', type=Path, help='local LeicaM8-Film Standard.fcrv')
    parser.add_argument('--build', action='store_true', help='write the verified trial if absent')
    args = parser.parse_args()
    stock = (ROOT / 'firmware/stock/m8-2_014.upd').read_bytes()
    result = candidate(stock, preview_curve(args.curve.read_bytes()))
    print('Verified sRGB Standard v2', TRIAL_SHA)
    if args.build:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        if not OUTPUT.exists():
            with OUTPUT.open('xb') as f:
                f.write(result)
        check(OUTPUT.read_bytes() == result, 'existing output or disk readback')
        print('Verified', OUTPUT)


if __name__ == '__main__':
    main()
