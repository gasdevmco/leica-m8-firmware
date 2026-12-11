#!/usr/bin/env python3
"""
Describe raw-converter colour profiles: Adobe DNG Camera Profiles (.dcp) and ICC profiles (.icc/.icm,
e.g. Capture One's). Read-only; prints structure and summaries, never the tables themselves.
Background and results for the M8: docs/RAW_PROFILES.md.

    python3 tools/m8_profileinfo.py FILE.dcp|FILE.icm [...]
    python3 tools/m8_profileinfo.py A.icm B.icm --compare      colour-grid difference (Lab dE76) of two ICC profiles

.dcp = TIFF structure with magic "IIRC": DNG profile tags (DNG spec 1.6, chapter 6). Applied in order:
ColorMatrix (per illuminant, white balance) -> ForwardMatrix (to XYZ D50) -> HueSatMap -> LookTable
(hue shift in degrees, saturation and value factors, per hue x saturation x value cell) -> ToneCurve.
.icm = ICC v2/v4: an input ("scnr") profile maps camera RGB to the PCS (Lab or XYZ), here through a
lut16 (mft2): input curves -> 3-D grid -> output curves.
"""
import math, struct, sys

DCP_TAGS = {
    50708: 'UniqueCameraModel', 50721: 'ColorMatrix1', 50722: 'ColorMatrix2', 50723: 'CameraCalibration1',
    50724: 'CameraCalibration2', 50778: 'CalibrationIlluminant1', 50779: 'CalibrationIlluminant2',
    50931: 'CameraCalibrationSignature', 50932: 'ProfileCalibrationSignature', 50936: 'ProfileName',
    50937: 'ProfileHueSatMapDims', 50938: 'ProfileHueSatMapData1', 50939: 'ProfileHueSatMapData2',
    50940: 'ProfileToneCurve', 50941: 'ProfileEmbedPolicy', 50942: 'ProfileCopyright', 50964: 'ForwardMatrix1',
    50965: 'ForwardMatrix2', 50981: 'ProfileLookTableDims', 50982: 'ProfileLookTableData',
    51107: 'ProfileHueSatMapEncoding', 51108: 'ProfileLookTableEncoding', 51109: 'BaselineExposureOffset',
    51110: 'DefaultBlackRender'}
ILLUMINANTS = {17: 'Standard A (tungsten)', 20: 'D55', 21: 'D65', 23: 'D50'}
EMBED = {0: 'allow copying', 1: 'embed if used', 2: 'never embed', 3: 'no restrictions'}
TIFF_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8, 11: 4, 12: 8}


def read_dcp(data):
    bo = '<' if data[:2] == b'II' else '>'
    if data[2:4] not in (b'RC', b'CR'):
        raise SystemExit('not a DNG camera profile (magic IIRC / MMCR)')
    off = struct.unpack(bo + 'I', data[4:8])[0]
    tags = {}
    for i in range(struct.unpack(bo + 'H', data[off:off + 2])[0]):
        tag, typ, cnt, vo = struct.unpack(bo + 'HHII', data[off + 2 + 12 * i:off + 14 + 12 * i])
        size = TIFF_SIZE.get(typ, 1) * cnt
        raw = data[off + 10 + 12 * i:off + 14 + 12 * i] if size <= 4 else data[vo:vo + size]
        if typ == 2:
            v = raw.rstrip(b'\0').decode('latin1')
        elif typ == 3:
            v = list(struct.unpack(bo + 'H' * cnt, raw[:2 * cnt]))
        elif typ == 4:
            v = list(struct.unpack(bo + 'I' * cnt, raw[:4 * cnt]))
        elif typ in (5, 10):
            w = struct.unpack(bo + ('I' if typ == 5 else 'i') * 2 * cnt, raw)
            v = [a / b if b else 0.0 for a, b in zip(w[0::2], w[1::2])]
        elif typ == 11:
            v = list(struct.unpack(bo + 'f' * cnt, raw))
        else:
            v = raw
        tags[tag] = v
    return tags


def curve_at(points, x):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0) if x1 > x0 else y1
    return points[-1][1]


def show_dcp(path, data):
    t = read_dcp(data)
    name = lambda k: DCP_TAGS.get(k, str(k))
    for k in sorted(t):
        v = t[k]
        if k in (50938, 50939, 50982, 50940):
            continue
        if k in (50778, 50779):
            v = f'{v[0]} = {ILLUMINANTS.get(v[0], "?")}'
        elif k == 50941:
            v = f'{v[0]} = {EMBED.get(v[0], "?")}'
        elif isinstance(v, list) and len(v) == 9:
            v = ' '.join(f'{x:+.4f}' for x in v)
        print(f'  {name(k)}: {v}')
    if 50940 in t:
        c = t[50940]
        pts = list(zip(c[0::2], c[1::2]))
        print(f'  ProfileToneCurve: {len(pts)} points; in -> out: ' +
              ', '.join(f'{x:g} -> {curve_at(pts, x):.3f}' for x in (0.05, 0.1, 0.18, 0.25, 0.5, 0.75, 0.9)))
    for dims_tag, data_tag in ((50937, 50938), (50937, 50939), (50981, 50982)):
        if data_tag not in t:
            continue
        hues, sats, vals = t[dims_tag]
        e = t[data_tag]
        cells = [e[i:i + 3] for i in range(0, len(e), 3)]
        print(f'  {name(data_tag)}: {hues} hues x {sats} saturations x {vals} values = {len(cells)} cells '
              f'(hue shift deg, saturation x, value x); ranges {min(c[0] for c in cells):+.1f}..{max(c[0] for c in cells):+.1f} deg, '
              f'x{min(c[1] for c in cells):.2f}..{max(c[1] for c in cells):.2f}, x{min(c[2] for c in cells):.2f}..{max(c[2] for c in cells):.2f}')
        # DNG order: value outermost, then hue, then saturation (dng_hue_sat_map)
        v, s = vals // 2, sats * 2 // 3
        print(f'    at value {v}/{vals - 1}, saturation {s}/{sats - 1}, by hue:')
        for h in range(0, hues, max(1, hues // 12)):
            c = cells[(v * hues + h) * sats + s]
            print(f'      {h * 360 // hues:3d} deg: hue {c[0]:+5.1f} deg, saturation x{c[1]:.2f}, value x{c[2]:.2f}')


def s15(b):
    return struct.unpack('>i', b)[0] / 65536


def icc_tags(data):
    n = struct.unpack('>I', data[128:132])[0]
    return {data[132 + 12 * i:136 + 12 * i]: struct.unpack('>II', data[136 + 12 * i:144 + 12 * i]) for i in range(n)}


def icc_text(data, off, size):
    typ = data[off:off + 4]
    if typ == b'desc':
        n = struct.unpack('>I', data[off + 8:off + 12])[0]
        return data[off + 12:off + 12 + n].rstrip(b'\0').decode('latin1')
    if typ == b'text':
        return data[off + 8:off + size].rstrip(b'\0').decode('latin1')
    if typ == b'mluc':
        n, rs = struct.unpack('>II', data[off + 8:off + 16])
        out = []
        for i in range(n):
            ln, lo = struct.unpack('>II', data[off + 20 + i * rs:off + 28 + i * rs])
            out.append(data[off + lo:off + lo + ln].decode('utf-16-be'))
        return ' | '.join(out)
    return None


def icc_lut16(data):
    """A2B0 lut16 -> (grid points per axis, input curves, grid as flat list, PCS)"""
    off, _ = icc_tags(data)[b'A2B0']
    if data[off:off + 4] != b'mft2':
        raise SystemExit('A2B0 is not a lut16 (mft2); only lut16 comparison is implemented')
    g = data[off + 10]
    ni, no = struct.unpack('>HH', data[off + 48:off + 52])
    p = off + 52
    curves = [struct.unpack('>%dH' % ni, data[p + 2 * ni * c:p + 2 * ni * (c + 1)]) for c in range(3)]
    p += 6 * ni
    grid = struct.unpack('>%dH' % (3 * g ** 3), data[p:p + 6 * g ** 3])
    return g, curves, grid, data[20:24]


def show_icc(path, data):
    size, _, ver, cls, cs, pcs = struct.unpack('>I4sI4s4s4s', data[:24])
    print(f'  ICC {ver >> 24}.{(ver >> 20) & 15}, class {cls.decode()}, {cs.decode().strip()} -> {pcs.decode().strip()}, '
          f'created {"-".join(str(x) for x in struct.unpack(">3H", data[24:30]))}, maker {data[48:52].decode("latin1")}')
    for sig, (off, sz) in icc_tags(data).items():
        typ = data[off:off + 4]
        line = f'  {sig.decode("latin1")} ({typ.decode("latin1")}, {sz} bytes)'
        txt = icc_text(data, off, sz)
        if txt is not None:
            line += f': {txt}'
        elif typ == b'XYZ ':
            line += ': ' + ' '.join(f'{s15(data[off + 8 + 4 * k:off + 12 + 4 * k]):.4f}' for k in range(3))
        elif typ == b'curv':
            line += f': {struct.unpack(">I", data[off + 8:off + 12])[0]} entries'
        elif typ in (b'mft2', b'mft1'):
            ni, no = struct.unpack('>HH', data[off + 48:off + 52]) if typ == b'mft2' else (256, 256)
            line += (f': {data[off + 8]} in -> {data[off + 9]} out, grid {data[off + 10]}^{data[off + 8]}, '
                     f'input curves {ni} entries, output curves {no} entries')
        print(line)
    if b'A2B0' in icc_tags(data) and data[icc_tags(data)[b'A2B0'][0]:][:4] == b'mft2':
        g, curves, _, _ = icc_lut16(data)
        c = curves[0]
        print('  A2B0 input curve (R) in -> out: ' + ', '.join(
            f'{i / (len(c) - 1):.2f} -> {c[i] / 65535:.3f}' for i in (len(c) // 16, len(c) // 4, len(c) // 2, len(c) * 3 // 4)))


def lab16(v):
    return v[0] / 65280 * 100, v[1] / 256 - 128, v[2] / 256 - 128


def compare_icc(a_path, b_path):
    A = icc_lut16(open(a_path, 'rb').read())
    B = icc_lut16(open(b_path, 'rb').read())
    if A[0] != B[0] or A[3] != B[3] or A[3] != b'Lab ':
        raise SystemExit('comparison needs two Lab lut16 profiles with the same grid')
    g = A[0]
    print(f'compare {a_path}\n    vs  {b_path}\n  input curves identical: {A[1] == B[1]}')
    diffs = []
    for i in range(g ** 3):
        a, b = lab16(A[2][3 * i:3 * i + 3]), lab16(B[2][3 * i:3 * i + 3])
        diffs.append((math.dist(a, b), i, a, b))
    d = sorted(x[0] for x in diffs)
    print(f'  grid {g}^3: dE76 mean {sum(d) / len(d):.2f}, median {d[len(d) // 2]:.2f}, max {d[-1]:.1f}; '
          f'{sum(x > 3 for x in d)} of {len(d)} points differ by more than 3')
    neutral = [diffs[(k * g + k) * g + k] for k in range(0, g, max(1, g // 4))]
    print('  neutral axis max dE76: %.2f' % max(x[0] for x in neutral))
    for dist, i, a, b in sorted(diffs, reverse=True)[:5]:
        r, gg, bb = i // (g * g), (i // g) % g, i % g
        rgb = tuple(round(v * 255 / (g - 1)) for v in (r, gg, bb))
        print(f'  grid RGB{rgb}: Lab {tuple(round(v, 1) for v in a)} vs {tuple(round(v, 1) for v in b)} (dE {dist:.1f})')


def main():
    args = [a for a in sys.argv[1:] if a != '--compare']
    if not args:
        raise SystemExit(__doc__)
    if '--compare' in sys.argv:
        if len(args) != 2:
            raise SystemExit(__doc__)
        return compare_icc(*args)
    for path in args:
        data = open(path, 'rb').read()
        print(f'== {path} ({len(data)} bytes)')
        if data[2:4] in (b'RC', b'CR'):
            show_dcp(path, data)
        elif data[36:40] == b'acsp':
            show_icc(path, data)
        else:
            print('  not a .dcp or ICC profile')


if __name__ == '__main__':
    main()
