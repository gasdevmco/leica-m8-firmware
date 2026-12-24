"""Desktop research for the M8. Simulate Q13 matrix pairs and 2048-entry curves.
Run from repo root with work/venv/bin/python tools/m8_profilelab.py.
No camera files or profile files are written. Keep the generated viewer private.
"""
import argparse
import base64
import json
from pathlib import Path

import numpy as np
from PIL import Image
import rawpy

import m8_curvesim as sim
import m8_profile as mp
import m8_profilefit as fit
from m8_standardtest import preview_curve, verify, TONE_SHA

OUT = Path('build/profile-lab')
FILM = Path('/Applications/Capture One.app/Contents/Frameworks/ImageProcessing.framework/'
            'Versions/A/Resources/FilmCurves/LeicaM8-Film Standard.fcrv')
XYZ_RGB = np.linalg.inv(sim.rgb_to_xyz(*sim.SPACES[1])) @ sim.BRADFORD_D50_D65
RGB_XYZ = np.linalg.inv(XYZ_RGB)
N = 2048
LEVELS = np.linspace(0, 1, N)


def srgb(x):
    x = x.clip(0, 1)
    return np.where(x <= .0031308, 12.92*x, 1.055*x**(1/2.4)-.055)


def lab(encoded):
    c = encoded.clip(0, 1)
    rgb = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
    v = rgb @ RGB_XYZ.T / fit.WP
    x, y, z = np.where(v > (6/29)**3, np.cbrt(v), v/(3*(6/29)**2)+4/29).T
    return np.column_stack((116*y-16, 500*(x-y), 200*(y-z)))


def adobe(c):
    # Approximate DCP processing. Interpolate the middle channel between
    # toned min and max in ProPhoto to preserve hue.
    pp = np.clip(c @ FORWARD.T @ fit.XYZ2PP.T, 0, 1)
    v = np.array([fit.look(x) for x in pp]).clip(0, 1)
    lo, hi = v.min(1, keepdims=True), v.max(1, keepdims=True)
    a, b = np.interp(lo, *TONE), np.interp(hi, *TONE)
    toned = a + (v-lo)*(b-a)/np.maximum(hi-lo, 1e-12)
    return srgb(toned @ fit.PP2XYZ.T @ XYZ_RGB.T)


def capture(path, curve):
    p = fit.load(path)
    fit.neutral_tone(p)

    def target(c):
        # Assume the ICC input is encoded by inverting its measured neutral axis.
        device = np.interp(c, p['tone'], np.linspace(0, 1, len(p['tone'])))
        values = [fit.lut_lab(p, v) for v in device]
        pp = np.array([fit.lab2rgb(*v) for v in values])
        return np.interp(pp @ fit.PP2XYZ.T @ XYZ_RGB.T, LEVELS, curve/255)
    return target


def pair(q):
    # Two planes share their red column and agree at B=G.
    r, g, extra = q.reshape(3, 3)
    return np.stack([np.column_stack((r, col, 1-r-col)) for col in (g, g+extra)])


def linear(c, matrices):
    return np.where((c[:, 2] >= c[:, 1])[:, None], c @ matrices[0].T, c @ matrices[1].T)


def solve(c, target, curve):
    wanted = lab(target(c))
    # Give moderate colors a stronger voice than the corners of the RGB cube.
    weight = 1 / (1 + (np.linalg.norm(wanted[:, 1:], axis=1)/30)**2)
    def residual(q):
        pred = np.interp(linear(c, pair(q)), LEVELS, curve/255)
        return ((lab(pred)-wanted)*weight[:, None]).ravel()
    initial = np.r_[STOCK[0, :, 0], STOCK[0, :, 1], STOCK[1, :, 1]-STOCK[0, :, 1]] / 8192
    result = fit.lm(residual, initial, steps=40)
    quant = np.rint(8192*pair(result)).astype(int)
    quant[:, :, 2] = 8192-quant[:, :, :2].sum(2)
    assert np.all((quant >= -32768) & (quant <= 32767))
    assert np.array_equal(quant[0, :, 0], quant[1, :, 0])
    return quant


def render(c, matrices, curve):
    x = np.rint(c.clip(0, 1)*2047).astype(np.int32)
    y = linear(x, matrices.astype(np.int32)) >> 13
    return curve[y.clip(0, 2047)]


def camera(path, curve):
    # Estimate only global gain and integer alignment. Use
    # both red/blue samples per Bayer block, averaging the two greens.
    with rawpy.imread(str(path)) as r:
        assert r.raw_pattern.tolist() == [[0, 1], [3, 2]]
        raw = r.raw_image_visible.astype('float32')
        black = r.black_level_per_channel[0]
        raw = (raw-black)/(r.white_level-black)
        cam = np.stack([raw[::2, ::2], (raw[::2, 1::2]+raw[1::2, ::2])/2,
                        raw[1::2, 1::2]], axis=-1)
        wb = np.array(r.camera_whitebalance[:3])
        cam *= wb/wb[1]
    im = Image.open(path.with_suffix('.JPG'))
    assert sim.row_of(im.info.get('icc_profile')) == 1 and im.size == (3936, 2624)
    ref = np.asarray(im.resize((1968, 1312), Image.Resampling.BOX))
    h, w = ref.shape[:2]
    g = np.sqrt(cam[:, :, 1].clip(0, 1))
    _, dy, dx = max((np.corrcoef(g[y:y+h:10, x:x+w:10].ravel(), ref[::10, ::10, 1].ravel())[0, 1], y, x)
                    for y in range(g.shape[0]-h+1) for x in range(g.shape[1]-w+1))
    cam = cam[dy:dy+h, dx:dx+w]
    def pixels(offset):
        return [a[offset::10, offset::10].reshape(-1, 3) for a in (cam, ref)]
    c, j = pixels(0)
    mask = ((j > 24) & (j < 230)).all(1)
    gains = np.exp(np.linspace(-1.2, 1.2, 121))
    gain = min(gains, key=lambda k: np.mean(abs(render(c[mask]*k, STOCK, curve).astype(float)-j[mask])))
    c, j = pixels(5)
    diff = abs(render(c*gain, STOCK, curve).astype(float)-j)
    err = np.percentile(diff, [50, 90])
    print(path.stem, 'gain', round(gain, 3), 'check median/p90', err, 'shift', dy, dx)
    return (cam*gain).clip(0, 1), err.tolist()


def score(a, b):
    return np.array([fit.de2000(x, y) for x, y in zip(lab(a), lab(b))])


def main():
    global STOCK, FORWARD, TONE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-transfer', action='store_true', help='also emulate the old ARM profile loader')
    args = parser.parse_args()
    frameset = (2936, 2937, 2938, 2939, 2948, 2949, 2950)
    paths = [Path(f'fromcameraimports/L103{n}.RAW') for n in frameset]
    if not all(p.is_file() and p.with_suffix('.JPG').is_file() for p in paths):
        parser.error('This study requires all seven private capture pairs. See docs/RAW_PROFILES.md.')
    gamma = mp.stock_gamma('firmware/stock/m8-2_014.upd')
    STOCK = np.frombuffer(gamma, '<i2', 18, 0x1d0+7*36).reshape(2, 3, 3)
    leica = np.array(mp.curves_of(gamma)[7], dtype='uint8')
    film = preview_curve(FILM.read_bytes())
    verify(film, TONE_SHA, 'Film Standard')
    film = np.frombuffer(film, 'uint8')
    tags = fit.P.read_dcp(Path('profiles/adoberaw/M8 Digital Camera Camera Standard.dcp').read_bytes())
    fit.H, fit.S, fit.V = tags[50981]
    fit.LT = np.array(tags[50982]).reshape(fit.V, fit.H, fit.S, 3)
    FORWARD = np.array(tags[50964]).reshape(3, 3)
    TONE = np.array(tags[50940]).reshape(-1, 2).T
    adobe_curve = np.rint(255*srgb(np.interp(LEVELS, *TONE))).astype('uint8')
    icc = Path('profiles/captureone')
    targets = [(adobe, adobe_curve), (capture(icc/'LeicaM8-Generic.icm', film), film),
               (capture(icc/'LeicaM8-Generic UV-IR.icm', film), film)]
    rgb = np.array(list(np.ndindex(13, 13, 13)))/12
    train = (rgb**2.2 @ RGB_XYZ.T @ np.linalg.inv(FORWARD).T).clip(0, 1)
    models = [(STOCK, leica)] + [(solve(train, t, curve), curve) for t, curve in targets]
    if args.check_transfer:
        from m8_profiletransfer import check_transfer
        check_transfer(gamma, models)
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(8)
    samples, frames = [], []
    for num, path in zip(frameset, paths):
        cam, err = camera(path, film if num < 2948 else leica)
        c = cam.reshape(-1, 3)
        valid = np.flatnonzero((c.max(1) < .99) & (c.max(1) > .01))
        samples.append(c[rng.choice(valid, 1200, replace=False)])
        frames.append([num, err])
        # Lossless numeric simulation output for canvas, averaged at preview size.
        with (OUT/f'{num}.js').open('w') as file:
            arrays = []
            for matrices, curve in models + [(STOCK, adobe_curve), (STOCK, film)]:
                a = render(c, matrices, curve).reshape(656, 2, 984, 2, 3)
                a = ((a.sum((1, 3), dtype=np.uint16)+2)//4).astype('uint8')
                arrays.append(base64.b64encode(a).decode())
            file.write('draw('+str(num)+','+json.dumps(arrays)+')')
    metrics = {}
    for label, sample in [('Daylight', samples[:4]), ('Lightbox', samples[4:])]:
        c = np.concatenate(sample).astype(float)
        metrics[label] = []
        variants = [render(c, m, t)/255 for m,t in models]
        distance = score(variants[2], variants[3])
        print('C1 difference mean, p90', np.mean(distance), np.percentile(distance, 90))
        for (target, curve), (mat, _) in zip(targets, models[1:]):
            ref = target(c)
            details = []
            for m, t in [(STOCK, leica), (STOCK, curve), (mat, curve)]:
                e = score(ref, render(c, m, t)/255)
                details.append([round(float(v), 2) for v in (np.mean(e), np.percentile(e, 90))])
            print('per frame', np.round(e.reshape(-1, 1200).mean(1), 2))
            metrics[label].append(details)
        print(label, metrics[label])
    (OUT/'results.js').write_text('const results='+json.dumps(dict(frames=frames, metrics=metrics)))
    (OUT/'index.html').write_text(Path(__file__).with_suffix('.html').read_text())


if __name__ == '__main__':
    main()
