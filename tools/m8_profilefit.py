#!/usr/bin/env python3
"""
How close can a single 3x3 colour matrix (what the M8's JPG pipeline is known to have) get to a
raw converter's colour profile? Desktop research for docs/RAW_PROFILES.md; read-only, needs numpy.

    work/venv/bin/python tools/m8_profilefit.py look  "M8 Digital Camera Camera Standard.dcp"
        Adobe LookTable, applied as the DNG SDK does in linear ProPhoto RGB, vs the best matrix that
        keeps greys grey (and vs no look at all). Colour only: the profile's tone curve is left out.
    work/venv/bin/python tools/m8_profilefit.py icc   LeicaM8-Generic.icm [...]
        ICC lut16 (A2B0, RGB -> Lab) vs the best grey-preserving matrix. Tone is taken from the grid's
        own neutral axis, so greys match exactly and the remaining error is colour.

Errors are CIEDE2000 on the 24 ColorChecker patches (X-Rite Lab D50) and on a broad set of
everyday colours (L* 20-90/92, chroma <= 70). Prints numbers only, never profile tables.
"""
import math, struct, sys
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import m8_profileinfo as P

def de2000(l1, l2):
    L1, a1, b1 = l1; L2, a2, b2 = l2
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2); Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360; h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dL = L2 - L1; dC = C2p - C1p
    dh = 0 if C1p * C2p == 0 else (h2p - h1p if abs(h2p - h1p) <= 180 else h2p - h1p - 360 if h2p - h1p > 180 else h2p - h1p + 360)
    dH = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lb = (L1 + L2) / 2; Cbp = (C1p + C2p) / 2
    hb = h1p + h2p if C1p * C2p == 0 else ((h1p + h2p) / 2 if abs(h1p - h2p) <= 180 else (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2)
    T = 1 - .17 * math.cos(math.radians(hb - 30)) + .24 * math.cos(math.radians(2 * hb)) + .32 * math.cos(math.radians(3 * hb + 6)) - .2 * math.cos(math.radians(4 * hb - 63))
    SL = 1 + .015 * (Lb - 50) ** 2 / math.sqrt(20 + (Lb - 50) ** 2); SC = 1 + .045 * Cbp; SH = 1 + .015 * Cbp * T
    RT = -2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-((hb - 275) / 25) ** 2)))
    return math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))

# ColorChecker 24 (X-Rite, Lab D50)
CC = [('dark skin', 37.99, 13.56, 14.06), ('light skin', 65.71, 18.13, 17.81), ('blue sky', 49.93, -4.88, -21.93),
      ('foliage', 43.14, -13.10, 21.91), ('blue flower', 55.11, 8.84, -25.40), ('bluish green', 70.72, -33.40, -0.20),
      ('orange', 62.66, 36.07, 57.10), ('purplish blue', 40.02, 10.41, -45.96), ('moderate red', 51.12, 48.24, 16.25),
      ('purple', 30.33, 22.98, -21.59), ('yellow green', 72.53, -23.71, 57.26), ('orange yellow', 71.94, 19.36, 67.86),
      ('blue', 28.78, 14.18, -50.30), ('green', 55.26, -38.34, 31.37), ('red', 42.10, 53.38, 28.19),
      ('yellow', 81.73, 4.04, 79.82), ('magenta', 51.94, 49.99, -14.57), ('cyan', 51.04, -28.63, -28.64),
      ('white', 96.54, -0.43, 1.19), ('neutral 8', 81.26, -0.64, -0.34), ('neutral 6.5', 66.77, -0.73, -0.50),
      ('neutral 5', 50.87, -0.15, -0.27), ('neutral 3.5', 35.66, -0.42, -1.23), ('black', 20.46, -0.08, -0.97)]
PP2XYZ = np.array([[0.7976749, 0.1351917, 0.0313534], [0.2880402, 0.7118741, 0.0000857], [0.0, 0.0, 0.8252100]])
XYZ2PP = np.linalg.inv(PP2XYZ)
WP = np.array([0.9642, 1.0, 0.8249])

def rgb2hsv(c):
    r, g, b = c; mx = max(c); mn = min(c)
    if mx <= 0: return 0.0, 0.0, 0.0
    d = mx - mn; s = d / mx
    if d == 0: h = 0.0
    elif mx == r: h = ((g - b) / d) % 6
    elif mx == g: h = (b - r) / d + 2
    else: h = (r - g) / d + 4
    return h, s, mx            # h in [0,6)

def hsv2rgb(h, s, v):
    h %= 6; i = int(h); f = h - i
    p, q, tt = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    return [(v, tt, p), (q, v, p), (p, v, tt), (p, q, v), (tt, p, v), (v, p, q)][i % 6]

def look(c):
    """dng_hue_sat_map applied as in the DNG SDK (RefBaselineHueSatMap), linear value encoding."""
    h, s, v = rgb2hsv(c)
    hs = h * H / 6.0; h0 = int(hs) % H; h1 = (h0 + 1) % H; fh = hs - int(hs)
    ss = s * (S - 1); s0 = min(int(ss), S - 2); fs = ss - s0
    vs = min(v, 1.0) * (V - 1); v0 = min(int(vs), V - 2); fv = vs - v0
    acc = np.zeros(3)
    for vi, wv in ((v0, 1 - fv), (v0 + 1, fv)):
        for hi, wh in ((h0, 1 - fh), (h1, fh)):
            for si, ws in ((s0, 1 - fs), (s0 + 1, fs)):
                acc += wv * wh * ws * LT[vi, hi, si]
    dh, sm, vm = acc
    return np.array(hsv2rgb(h + dh * 6 / 360.0, min(s * sm, 1.0), v * vm))

def lab(rgb):
    x = (PP2XYZ @ rgb) / WP
    f = np.where(x > (6 / 29) ** 3, np.cbrt(np.maximum(x, 0)), x / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])

def lab2rgb(L, a, b):
    fy = (L + 16) / 116; fx = fy + a / 500; fz = fy - b / 200
    finv = lambda f: f ** 3 if f > 6 / 29 else 3 * (6 / 29) ** 2 * (f - 4 / 29)
    return XYZ2PP @ (np.array([finv(fx), finv(fy), finv(fz)]) * WP)


BRADFORD = np.array([[0.8951, 0.2664, -0.1614], [-0.7502, 1.7135, 0.0367], [0.0389, -0.0685, 1.0296]])


def adapt(src_white, dst_white):
    """Bradford chromatic adaptation matrix (XYZ under src_white -> XYZ under dst_white)"""
    s, d = BRADFORD @ src_white, BRADFORD @ dst_white
    return np.linalg.inv(BRADFORD) @ np.diag(d / s) @ BRADFORD


def lm(res, p, steps=80):
    """Levenberg-Marquardt on a residual vector function"""
    r = res(p); lam = 1e-2
    for _ in range(steps):
        J = np.array([(res(p + dp) - r) / 1e-6 for dp in np.eye(len(p)) * 1e-6]).T
        A = J.T @ J; g = J.T @ r; ok = False
        while lam < 1e8:
            st = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-12), -g); r2 = res(p + st)
            if r2 @ r2 < r @ r: p, r, lam, ok = p + st, r2, lam / 3, True; break
            lam *= 4
        if not ok or np.linalg.norm(st) < 1e-9: break
    return p


def pair(base, d):
    """Leica's JPG colour stage (FINDINGS "Blackfin"): two matrices, the first for B >= G, the second
    for B < G in white-balanced camera RGB. They differ only in the G and B columns, by equal and
    opposite amounts (d per row), so they agree on the B = G plane."""
    return base, base + np.column_stack([np.zeros(3), d, -d])


def run_look(path):
    global H, S, V, LT
    t = P.read_dcp(open(path, "rb").read())
    H, S, V = t[50981]
    LT = np.array(t[50982], dtype=float).reshape(V, H, S, 3)
    cc_in = [lab2rgb(*x[1:]) for x in CC]
    broad = []
    for L in range(20, 96, 10):
        for a in range(-70, 71, 10):
            for b in range(-70, 71, 10):
                if math.hypot(a, b) > 70: continue
                c = lab2rgb(L, a, b)
                if c.min() >= 0 and c.max() <= 1: broad.append(c)

    def errors(M, ins):
        return [de2000(lab(look(c)), lab(M @ c)) for c in ins]

    def matrix(p):
        m = np.zeros((3, 3)); m[:, :2] = p.reshape(3, 2); m[:, 2] = 1 - m[:, 0] - m[:, 1]   # rows sum to 1: greys stay grey
        return m

    def fit(ins):
        tgt = [lab(look(c)) for c in ins]
        def res(p):
            M = matrix(p); return np.array([de2000(tt, lab(M @ c)) for tt, c in zip(tgt, ins)])
        p = np.array([1, 0, 0, 1, 0, 0], float); lam = 1e-2
        r = res(p)
        for _ in range(60):
            J = np.array([(res(p + dp) - r) / 1e-5 for dp in np.eye(6) * 1e-5]).T
            A = J.T @ J; g = J.T @ r
            while True:
                step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g)
                r2 = res(p + step)
                if r2 @ r2 < r @ r: p, r, lam = p + step, r2, lam / 3; break
                lam *= 4
                if lam > 1e8: break
            if lam > 1e8 or np.linalg.norm(step) < 1e-7: break
        return matrix(p)

    # camera RGB (white-balanced to D65, white = 1,1,1) from linear ProPhoto via the profile's D65 matrix
    CM2 = np.array(t[50722]).reshape(3, 3)
    D65 = np.array([0.95047, 1.0, 1.08883])
    to_cam = CM2 @ adapt(WP, D65) @ PP2XYZ
    to_cam = np.diag(1 / (to_cam @ np.ones(3))) @ to_cam          # white -> (1, 1, 1)
    from_cam = np.linalg.inv(to_cam)

    def fit_pair(ins):
        """cam -> ProPhoto by Leica-style pair; rows sum to 1 (greys stay grey): 6 + 3 parameters"""
        cams = [to_cam @ c for c in ins]; tgt = [lab(look(c)) for c in ins]
        def mats(p):
            base = np.zeros((3, 3)); base[:, :2] = p[:6].reshape(3, 2); base[:, 2] = 1 - base[:, 0] - base[:, 1]
            return pair(base, p[6:9])
        def res(p):
            A, B = mats(p)
            return np.array([de2000(tt, lab((A if k[2] >= k[1] else B) @ k)) for tt, k in zip(tgt, cams)])
        p0 = np.concatenate([from_cam[:, :2].flatten(), np.zeros(3)])
        return mats(lm(res, p0)), cams

    def pair_errors(AB, ins):
        A, B = AB
        return [de2000(lab(look(c)), lab((A if k[2] >= k[1] else B) @ k)) for c, k in ((c, to_cam @ c) for c in ins)]

    I = np.eye(3)
    stats = lambda e: f'mean {np.mean(e):.2f}, median {np.median(e):.2f}, 90% {np.percentile(e, 90):.2f}, max {np.max(e):.2f}'
    M_cc = fit(cc_in); M_br = fit(broad)
    P_br, _ = fit_pair(broad)
    print(f'broad set: {sum((to_cam @ c)[2] >= (to_cam @ c)[1] for c in broad)} of {len(broad)} colours have B >= G in camera RGB')
    print(f'samples: ColorChecker 24, broad set {len(broad)} colours (L 20-90, chroma <= 70, in ProPhoto gamut)')
    for name, ins in (('ColorChecker', cc_in), ('broad', broad)):
        print(f'\n{name}: dE2000 against Adobe look')
        print(f'  no look at all (identity):   {stats(errors(I, ins))}')
        print(f'  best matrix (fit on CC):     {stats(errors(M_cc, ins))}')
        print(f'  best matrix (fit on broad):  {stats(errors(M_br, ins))}')
        print(f'  best Leica-style pair (broad): {stats(pair_errors(P_br, ins))}')
    print('\nbest matrix (broad fit), linear ProPhoto:'); print(np.round(M_br, 4))
    print('\nColorChecker per patch, dE2000: look vs none | best matrix | best pair')
    pe = pair_errors(P_br, cc_in)
    for (n, *_), c, e in zip(CC, cc_in, pe):
        print(f'  {n:14} {de2000(lab(look(c)), lab(c)):5.2f} | {de2000(lab(look(c)), lab(M_br @ c)):5.2f} | {e:5.2f}')


def load(path):
    d = open(path, 'rb').read()
    g, curves, grid, pcs = P.icc_lut16(d)
    tags = P.icc_tags(d)
    xyz = lambda s: np.array([P.s15(d[tags[s][0] + 8 + 4 * k:tags[s][0] + 12 + 4 * k]) for k in range(3)])
    M = np.column_stack([xyz(b'rXYZ'), xyz(b'gXYZ'), xyz(b'bXYZ')])   # Phase One's matrix: start of the fit
    G = np.array(grid, float).reshape(g, g, g, 3)
    return dict(g=g, curves=[np.array(c) / 65535 for c in curves], G=G, M=M)

def interp1(tab, x):
    x = min(max(x, 0.0), 1.0) * (len(tab) - 1); i = min(int(x), len(tab) - 2); f = x - i
    return tab[i] * (1 - f) + tab[i + 1] * f

def lut_lab(p, rgb):
    u = [interp1(p['curves'][c], rgb[c]) * (p['g'] - 1) for c in range(3)]
    i = [min(int(x), p['g'] - 2) for x in u]; f = [x - j for x, j in zip(u, i)]
    acc = np.zeros(3)
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = (f[0] if dr else 1 - f[0]) * (f[1] if dg else 1 - f[1]) * (f[2] if db else 1 - f[2])
                acc += w * p['G'][i[0] + dr, i[1] + dg, i[2] + db]
    return np.array([acc[0] / 65280 * 100, acc[1] / 256 - 128, acc[2] / 256 - 128])

D50 = np.array([0.9642, 1.0, 0.8249])
def xyz2lab(x):
    x = x / D50
    f = np.where(x > (6 / 29) ** 3, np.cbrt(np.maximum(x, 0)), x / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])

def neutral_tone(p):
    """device value -> linear Y along the grid's own grey axis, so the matrix model matches greys exactly"""
    ks = np.linspace(0, 1, 257)
    Ls = [lut_lab(p, np.array([k, k, k]))[0] for k in ks]
    Y = [((L + 16) / 116) ** 3 if L > 8 else L / 903.3 for L in Ls]
    p['tone'] = np.maximum.accumulate(np.array(Y))
def lin(p, rgb):
    if 'tone' not in p: neutral_tone(p)
    return np.array([interp1(p['tone'], rgb[c]) for c in range(3)])
def mat_lab(p, M, rgb): return xyz2lab(M @ lin(p, rgb))

def invert(p, target):
    """device RGB whose LUT output is target Lab (Gauss-Newton from grey)"""
    x = np.array([0.5, 0.5, 0.5])
    for _ in range(60):
        r = lut_lab(p, x) - target
        J = np.column_stack([(lut_lab(p, np.clip(x + dx, 0, 1)) - lut_lab(p, x)) / 1e-4 for dx in np.eye(3) * 1e-4])
        step = np.linalg.lstsq(J, -r, rcond=None)[0]
        x = np.clip(x + step, 0, 1)
        if np.linalg.norm(step) < 1e-7: break
    return x, de2000(lut_lab(p, x), target)

def fit(p, ins, M0):
    tgt = [lut_lab(p, c) for c in ins]; L = [lin(p, c) for c in ins]
    mk = lambda m: np.column_stack([m[0:3], m[3:6], D50 - m[0:3] - m[3:6]])
    def res(m):
        M = mk(m); return np.array([de2000(t, xyz2lab(M @ l)) for t, l in zip(tgt, L)])
    M0 = M0 * (D50 / M0.sum(1))[:, None]
    m = np.concatenate([M0[:, 0], M0[:, 1]]); r = res(m); lam = 1e-2
    for _ in range(60):
        J = np.array([(res(m + d) - r) / 1e-6 for d in np.eye(6) * 1e-6]).T
        A = J.T @ J; gr = J.T @ r; ok = False
        while lam < 1e8:
            st = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-12), -gr); r2 = res(m + st)
            if r2 @ r2 < r @ r: m, r, lam, ok = m + st, r2, lam / 3, True; break
            lam *= 4
        if not ok or np.linalg.norm(st) < 1e-8: break
    return mk(m)


stats = lambda e: f'mean {np.mean(e):.2f}, median {np.median(e):.2f}, 90% {np.percentile(e, 90):.2f}, max {np.max(e):.2f}'
def fit_pair_icc(p, ins, M):
    """lin -> XYZ by a Leica-style pair (split on device B vs G), rows sum to D50: 6 + 3 parameters"""
    tgt = [lut_lab(p, c) for c in ins]; L = [lin(p, c) for c in ins]
    def mats(q):
        base = np.column_stack([q[0:3], q[3:6], D50 - q[0:3] - q[3:6]])
        return pair(base, q[6:9])
    def res(q):
        A, B = mats(q)
        return np.array([de2000(t, xyz2lab((A if l[2] >= l[1] else B) @ l)) for t, l in zip(tgt, L)])
    return mats(lm(res, np.concatenate([M[:, 0], M[:, 1], np.zeros(3)])))


def pair_lab(p, AB, c):
    l = lin(p, c); A, B = AB
    return xyz2lab((A if l[2] >= l[1] else B) @ l)


def run_icc(paths):
    for path in paths:
        p = load(path)
        print(f'== {path.rsplit("/", 1)[-1]}')
        cc = []
        for name, *labv in CC:
            x, err = invert(p, np.array(labv))
            if err < 0.5: cc.append((name, x))
        vals = np.linspace(0, 1, 13)
        broad = []
        for r in vals:
            for g in vals:
                for b in vals:
                    lab = lut_lab(p, np.array([r, g, b]))
                    if 20 <= lab[0] <= 92 and math.hypot(lab[1], lab[2]) <= 70: broad.append(np.array([r, g, b]))
        print(f'  ColorChecker patches reachable: {len(cc)}/24; broad set {len(broad)} device colours (L 20-92, chroma <= 70)')
        M_fit = fit(p, broad, p['M'])
        P_fit = fit_pair_icc(p, broad, M_fit)
        for label, ins in (('ColorChecker', [x for _, x in cc]), ('broad', broad)):
            print(f'  {label}: best grey-preserving matrix vs grid: {stats([de2000(lut_lab(p, c), mat_lab(p, M_fit, c)) for c in ins])}')
            print(f'  {label}: best Leica-style pair vs grid:       {stats([de2000(lut_lab(p, c), pair_lab(p, P_fit, c)) for c in ins])}')
        worst = sorted(((de2000(lut_lab(p, x), pair_lab(p, P_fit, x)), n) for n, x in cc), reverse=True)[:6]
        print('  worst ColorChecker patches (best pair): ' + ', '.join(f'{n} {e:.1f}' for e, n in worst))
        worst = sorted(((de2000(lut_lab(p, x), mat_lab(p, M_fit, x)), n) for n, x in cc), reverse=True)[:6]
        print('  worst ColorChecker patches (best matrix): ' + ', '.join(f'{n} {e:.1f}' for e, n in worst))


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('look', 'icc'):
        raise SystemExit(__doc__)
    if sys.argv[1] == 'look':
        run_look(sys.argv[2])
    else:
        run_icc(sys.argv[2:])
