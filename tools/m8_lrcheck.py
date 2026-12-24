"""L1032936 Camera Standard export study. Run from repository root.
Compare fixed models and four spatial holdouts. No update or LUT output.
"""
import base64
import json
from pathlib import Path

import numpy as np
from PIL import Image

import m8_profilelab as lab

OUT = Path('build/lr-check')
H, W = 1312, 1968
KNOTS = np.array([0, 2, 4, 8, 16, 32, 64, 128, 256, 512, 768, 1024, 1536, 2047])


def references():
    pairs = [p for p in Path('LRExports').rglob('L1032936.RAW') if p.with_suffix('.jpg').is_file()]
    if len(pairs) != 1:
        raise SystemExit('Expected one private L1032936 export pair. See docs/RAW_PROFILES.md.')
    raw = pairs[0]
    original = Path('fromcameraimports') / raw.name
    assert raw.read_bytes() == original.read_bytes()
    export = Image.open(raw.with_suffix('.jpg'))
    xmp = export.info['xmp']
    assert b'crs:CameraProfile="Camera Standard"' in xmp
    assert b'crs:WhiteBalance="As Shot"' in xmp and b'crs:HasCrop="False"' in xmp
    assert b'sRGB' in export.info['icc_profile'] or export.getexif().get_ifd(34665)[40961] == 1
    jpeg = Image.open(original.with_suffix('.JPG'))
    assert jpeg.size == (W*2, H*2)
    # Phase correlation at three different positions before cropping.
    for x, y in [(300, 200), (1800, 1200), (3150, 2000)]:
        u, v = [np.fft.fft2(im.crop((x, y, x+512, y+512)).convert('L')) for im in (export, jpeg)]
        z = u*v.conj()
        corr = np.fft.ifft2(z/np.maximum(abs(z), 1e-8)).real
        assert np.unravel_index(corr.argmax(), corr.shape) == (6, 14)
    return original, export.crop((14, 6, 14+2*W, 6+2*H)), jpeg


def models(raw):
    gamma = lab.mp.stock_gamma('firmware/stock/m8-2_014.upd')
    lab.STOCK = np.frombuffer(gamma, '<i2', 18, 0x1d0+7*36).reshape(2, 3, 3)
    leica = np.array(lab.mp.curves_of(gamma)[7], dtype='uint8')
    film = lab.preview_curve(lab.FILM.read_bytes())
    lab.verify(film, lab.TONE_SHA, 'Film Standard')
    cam, _ = lab.camera(raw, np.frombuffer(film, 'uint8'))
    dcp = Path('profiles/adoberaw/M8 Digital Camera Camera Standard.dcp')
    tags = lab.fit.P.read_dcp(dcp.read_bytes())
    lab.fit.H, lab.fit.S, lab.fit.V = tags[50981]
    lab.fit.LT = np.array(tags[50982]).reshape(lab.fit.V, lab.fit.H, lab.fit.S, 3)
    lab.FORWARD = np.array(tags[50964]).reshape(3, 3)
    lab.TONE = np.array(tags[50940]).reshape(-1, 2).T
    tone = np.rint(255*lab.srgb(np.interp(lab.LEVELS, *lab.TONE))).astype('uint8')
    rgb = np.array(list(np.ndindex(13, 13, 13)))/12
    train = (rgb**2.2 @ lab.RGB_XYZ.T @ np.linalg.inv(lab.FORWARD).T).clip(0, 1)
    pair = lab.solve(train, lab.adobe, tone)
    return cam.reshape(-1, 3), leica, tone, pair


def blocks(rgb):
    # Average 16 x 16 native pixels in encoded sRGB before comparing Lab.
    return rgb.reshape(H//8, 8, W//8, 8, 3).mean((1, 3)).reshape(-1, 3)


def calibrate(c, target, tone, color):
    # Estimate a single shared monotone curve, optionally with a continuous
    # matrix pair. Use only training blocks, no per-region corrections.
    stock = lab.STOCK/8192
    init = np.r_[stock[0, :, 0], stock[0, :, 1], stock[1, :, 1]-stock[0, :, 1]]
    q0 = np.r_[tone[KNOTS[1:-1]]/255, init if color else []]
    def params(q):
        knots = np.maximum.accumulate(np.clip(np.r_[0, q[:len(KNOTS)-2], 1], 0, 1))
        return knots, lab.pair(q[-9:]) if color else stock

    def residual(q):
        knots, mat = params(q)
        pixels = np.interp(lab.linear(c, mat)*2047, KNOTS, knots)
        delta = pixels.reshape(-1, 16, 3).mean(1)-target
        return np.r_[delta.ravel(), (q-q0)*(.45 if color else .1)]
    knots, mat = params(lab.fit.lm(residual, q0, steps=18))
    curve = np.rint(255*np.interp(np.arange(2048), KNOTS, knots)).astype('uint8')
    matrix = np.rint(8192*mat).astype(int)
    if color:
        matrix[:, :, 2] = 8192-matrix[:, :, :2].sum(2)
    assert np.max(np.abs(matrix)) < 32768
    return matrix, curve


def main():
    raw, export, jpeg = references()
    cam, leica, tone, pair = models(raw)
    lr, actual = [np.asarray(x.resize((W, H), Image.Resampling.BOX)) for x in (export, jpeg)]
    ref = blocks(lr)/255
    yy, xx = np.indices((H//8, W//8))
    fold = ((yy >= H//16)*2 + (xx >= W//16)).ravel()
    # Subsample each training block on a 4x4 grid.
    grid = cam.reshape(H//8, 8, W//8, 8, 3).transpose(0, 2, 1, 3, 4)
    training = grid[:, :, 1::2, 1::2].reshape(-1, 16, 3).astype(float)
    results, previews = {}, {}

    def measure(name, rgb):
        x = blocks(rgb)/255
        ix = np.arange(len(x))
        e = lab.score(ref[ix], x[ix])
        bias = (lab.lab(x[ix])-lab.lab(ref[ix]))[:, 0]
        stats = [np.mean(e), np.median(e), np.percentile(e, 90), np.mean(bias)]
        results[name] = np.round(stats, 2).tolist()
        print(name, results[name], 'fold means', [round(float(e[fold[ix] == i].mean()), 2) for i in range(4)])

    def preview(name, rgb):
        a = rgb.reshape(H//2, 2, W//2, 2, 3).mean((1, 3)).round().astype('uint8')
        previews[name] = base64.b64encode(a).decode()

    preview('Lightroom', lr)
    measure('Camera JPEG · v2', actual)
    preview('Camera JPEG · v2', actual)
    for name, m, t in [('Leica stock', lab.STOCK, leica), ('Adobe tone', lab.STOCK, tone),
                       ('Adobe tone + color', pair, tone)]:
        rgb = lab.render(cam, m, t)
        measure(name, rgb)
        preview(name, rgb)

    # A single exposure offset baked into the stock curve as a baseline.
    for base, name in [(leica, 'Leica + gain'), (tone, 'Adobe tone + gain')]:
        held = np.empty_like(lr)
        offsets = []
        for i in [0, 1, 2, 3, None]:
            idx = np.arange(len(training)) if i is None else np.flatnonzero(fold != i)
            idx = np.random.default_rng(12).choice(idx, 1100, replace=False)
            x = lab.linear(training[idx].reshape(-1, 3), lab.STOCK/8192).clip(0, 1)
            def loss(ev):
                pred = np.interp(x*2**ev, lab.LEVELS, base/255).reshape(-1, 16, 3).mean(1)
                return np.mean((pred-ref[idx])**2)
            ev = min(np.arange(-.6, .61, .02), key=loss)
            offsets.append(round(float(ev), 2))
            t = np.rint(np.interp(lab.LEVELS*2**ev, lab.LEVELS, base)).astype('uint8')
            if i is None:
                preview(name, lab.render(cam, lab.STOCK, t))
            else:
                sl = np.s_[i//2*H//2:(i//2+1)*H//2, i%2*W//2:(i%2+1)*W//2]
                held[sl] = lab.render(cam.reshape(H, W, 3)[sl].reshape(-1, 3), lab.STOCK, t).reshape(H//2, W//2, 3)
        print('offsets', offsets)
        measure(name, held)

    for color, name in enumerate(('Fitted tone', 'Fitted tone + color')):
        held = np.empty_like(lr)
        for i in [0, 1, 2, 3, None]:
            idx = np.arange(len(training)) if i is None else np.flatnonzero(fold != i)
            idx = np.random.default_rng(12).choice(idx, 1100, replace=False)
            m, t = calibrate(training[idx].reshape(-1, 3), ref[idx], tone, color)
            if i is None:
                print(name, 'full-scene preview, knots', t[KNOTS])
                preview(name, lab.render(cam, m, t))
            else:
                sl = np.s_[i//2*H//2:(i//2+1)*H//2, i%2*W//2:(i%2+1)*W//2]
                held[sl] = lab.render(cam.reshape(H, W, 3)[sl].reshape(-1, 3), m, t).reshape(H//2, W//2, 3)
        measure(name, held)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'data.js').write_text('const scores='+json.dumps(results)+', frames='+json.dumps(previews))
    (OUT/'index.html').write_text(Path(__file__).with_suffix('.html').read_text())


if __name__ == '__main__':
    main()
