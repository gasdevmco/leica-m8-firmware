#!/usr/bin/env python3
"""
Build a patched Leica M8 firmware file from your own copy of Leica's stock update file.

  The build   "JPG fine+RAW" (14-bit) listed in SET -> Compression and kept after power-off; in
              that mode the camera writes a JPG plus a 14-bit DNG (the file keeps the .RAW name;
              Lightroom opens it) with the shot's exposure, ISO, date, the camera's own white
              balance (Lightroom's "As Shot" matches the JPG), the Leica MakerNote and the body
              serial number (Lightroom's Serial Number). PLAY skips the .BIA dark frames of
              long exposures (they used to hang the camera, issue #8).
  --info      add-on (experimental): INFO in shooting mode shows a Camera stats screen (shots
              taken, battery, temperature, lens code).
  --dial-ev   add-on: the rear dial sets exposure compensation and ISO in shooting mode. The
              first click opens the EV page; then the dial changes it (1/3 EV per click), UP/DOWN
              switch to the ISO page (AUTO, 160 ... 2500) and back; closes after 2 s or with SET.
  --lens      add-on to --dial-ev: a third dial page (after ISO) to pick the mounted lens from
              Leica's list for uncoded lenses, as the M9 can. The camera then treats it as coded:
              the lens in the files (Lightroom's lens profile) and Leica's JPG corner correction.
              A coded lens always wins; Lens Detection Off ignores the pick; power-off clears it.
              With --lens, UP / DOWN in shooting mode also open the dial pages (on the EV page).
  --nr-menu   MENU -> Noise Reduction toggles JPEG spatial filtering. Off on cold boot.
              Use with --info --dial-ev --lens. Changes both Blackfin cores.
Needs Leica's stock firmware 2.014 (the only version tested); other files are refused.

Usage:  python3 m8patch.py path/to/m8-2_014.upd [--info] [--dial-ev [--lens]] [--nr-menu] [--out-dir DIR]

Your stock file is only read, never changed. The result is written to DIR (default: build/ next
to this script) as m8-<version>-patched[-info][-dial[-lens]][-nr-menu].upd. An existing file is never overwritten,
and only one of the known results below is written (TESTED plus the exact NR menu build): every build is made of pieces each
tested on a camera, and checked as a whole in the emulator (tools/m8_combotest.py); the status
line says whether that exact file was also flashed. Then copy it to an SD card and rename it
there, as the script explains (README "Flash it").

Earlier versions offered more combinations (Option 1 alone, the DNG without white balance, the
picture-profile picker); their hashes are in CHANGELOG.md. Needs only Python 3 (standard library).
"""
import hashlib, os, sys

VERSION = '0.15.0'                   # project version (CHANGELOG.md), not a Leica firmware version
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
from m8_rawpatch import KNOWN_INPUTS
import m8_dngpatch
import m8_nrmenu

# Status texts: the exact file was flashed and used on a camera, or only its pieces were.
EXACT = 'this exact build tested on a camera ({})'
PIECES = 'each piece tested on a camera; this combination tested in the emulator'
# (firmware, INFO add-on, dial) -> (SHA-256 of the result, status). Only these exact results are
# written. Pieces: RAW patch + DNG writer with white balance and MakerNote (m8_dngpatch `dng --meta`),
# serial number (`--serial`, since v0.12.0), PLAY skips .BIA (`--bia`, since v0.11.0), INFO Camera stats, dial EV + ISO (since v0.9.0; Leica red
# since v0.10.0), manual lens (`--lens`, since v0.13.0; dial 'lenspad' = with the D-pad since v0.14.0) -- see README "Builds".
TESTED = {
    ('2.014', None, False): ('cde20bdb5545db8ed57a423026cebfe9bfe4f93beca70cdcec02f7deb642d75f', PIECES),
    ('2.014', 'info', False): ('a13c79b5b4a884849325296cdfa181a1336746699a8025cef73217fe49343890', PIECES),
    ('2.014', None, 'red'): ('e3e8d213bc27a1d089bed2f3e18b68133d31d4ee0554b5a5e45d569f383d4591', PIECES),
    ('2.014', 'info', 'red'): ('b84e42a32c0e774918602e1caf1b466329129f0566726c7af16a0627702b51ed', EXACT.format('2026-12-11')),
    ('2.014', None, 'lenspad'): ('cbd50d1c17f32624600ab1f9601cf724aab37a0163483dff9bfd7ff339845274', PIECES),
    ('2.014', 'info', 'lenspad'): ('da3377a6ef5fdac453e5a531407b664b9cb9e4bdec98a75f01eae96ba3e965f9', EXACT.format('2026-12-13')),
}
# Built, waiting for a camera test of a new piece: refused until then.
PENDING = {}
BASE_TEXT = 'JPG fine+RAW in the menu + 14-bit DNG with the camera\'s white balance'
INFO_TEXT = ' + INFO Camera stats (experimental)'
DIAL_TEXT = ' + exposure compensation and ISO on the rear dial'
LENS_TEXT = ' + manual lens choice + D-pad opens the dial pages'
CARD_NAME = {'2.014': 'M8-2_014.UPD'}


def fail(msg):
    raise SystemExit('error: ' + msg)


def stock_version(stock):
    version = KNOWN_INPUTS.get(hashlib.sha256(stock).hexdigest())
    if not version:
        fail('this is not Leica\'s stock M8 2.014 update file (SHA-256 does not match).\n'
             '       Only 2.014 is supported. Use the unmodified file; see README "Requirements".')
    return version


def build(stock, info=None, dial=False, nr_menu=False):
    version = stock_version(stock)
    key = (version, info, dial)
    if key in PENDING:
        fail('this combination is built but not yet tested on a camera; nothing was written.')
    _, out = m8_dngpatch.build_file(stock, 'dng', info, dial, 'serial', True)   # stock -> RAW patch -> pieces; region-checked
    want, status = TESTED[key]
    if hashlib.sha256(out).hexdigest() != want:
        fail('the result does not match the tested build; nothing was written. Please report this.')
    if nr_menu:
        if (info, dial) != ('info', 'lenspad'):
            fail('--nr-menu requires --info --dial-ev --lens (the camera-tested combination).')
        out = m8_nrmenu.apply(out)
        status = EXACT.format('2026-12-18')
    return version, out, status


def main():
    args = sys.argv[1:]
    out_dir = os.path.join(HERE, 'build')
    if '--out-dir' in args:
        i = args.index('--out-dir')
        if i + 1 >= len(args):
            fail('--out-dir needs a value')
        out_dir = args[i + 1]
        del args[i:i + 2]
    if args in (['--version'], ['-V']):
        raise SystemExit(f'm8patch v{VERSION}')
    if args and args[0] in ('raw-menu', 'dng', 'profiles'):
        fail(f'"{args[0]}" is gone since v0.8.0: there is one build now (README "Build your firmware file").\n'
             '       Run: python3 m8patch.py path/to/m8-2_014.upd [--info] [--dial-ev]')
    info = 'info' if '--info' in args else None
    dial = 'red' if '--dial-ev' in args else False     # m8_dngpatch's EV + ISO version, Leica red (v0.10.0)
    if '--lens' in args:
        if not dial:
            fail('--lens is a page of the rear-dial overlay: use it with --dial-ev.')
        dial = 'lenspad'                                # red dial pages + Lens page (v0.13.0) + D-pad (v0.14.0)
    nr_menu = '--nr-menu' in args
    args = [a for a in args if a not in ('--info', '--dial-ev', '--lens', '--nr-menu')]
    if len(args) != 1 or args[0].startswith('-'):
        raise SystemExit(f'm8patch v{VERSION}\n' + __doc__)
    src = args[0]
    if not os.path.isfile(src):
        fail(f'{src}: no such file')
    version, out, status = build(open(src, 'rb').read(), info, dial, nr_menu)

    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, f'm8-{version.replace(".", "_")}-patched'
                                f'{"-info" if info else ""}{"-dial" if dial else ""}{"-lens" if dial == "lenspad" else ""}{"-nr-menu" if nr_menu else ""}.upd')
    if os.path.exists(dst):
        fail(f'{dst} already exists; not overwriting it. Move or delete it first.')
    with open(dst, 'xb') as f:                      # 'x' = create only, never replace a file
        f.write(out)
    sha = hashlib.sha256(out).hexdigest()
    card = CARD_NAME[version]
    step = 7
    after = ''
    if info:
        after += f'\n  {step}. INFO in shooting mode shows Camera stats; INFO or SET closes it.'
        step += 1
    if dial:
        after += (f'\n  {step}. In shooting mode, turn the rear dial: the first click opens the exposure compensation'
                  '\n     page, further clicks change it by 1/3 EV. UP/DOWN switch to the ISO page (AUTO, 160 ... 2500)'
                  '\n     and back; the dial changes the page shown. It closes after 2 s or with SET; the values stay set.')
        step += 1
    if dial == 'lenspad':
        after += (f'\n  {step}. Lens page (dial, then DOWN twice): turn the dial to your lens; "In use" shows what the next shot'
                  '\n     gets (needs Lens Detection Auto or Auto + UV/IR; a coded lens always wins). Cleared at power-off.'
                  '\n     UP or DOWN in shooting mode also opens the dial pages (EV page first).')
    if nr_menu:
        after += f'\n  {step + 1}. MENU -> Noise Reduction below Contrast. Off on cold boot. On restores JPEG spatial filtering.'
    print(f"""m8patch v{VERSION} -- {BASE_TEXT}{INFO_TEXT if info else ''}{DIAL_TEXT if dial else ''}{LENS_TEXT if dial == 'lenspad' else ''}{' + JPEG NR menu' if nr_menu else ''}
  input:   {src}  (stock {version}, unchanged)
  output:  {dst}
  SHA-256: {sha}
  status:  matches the author's build: {status}

Next (README "Flash it" and "Safety and recovery"):
  1. Charge the battery fully. Keep a separate card holding only your stock {version} file.
  2. Format an SD card in the camera, then copy the output file onto it.
  3. On the card, rename it to exactly {card}  (the camera only looks for M8.UPD / M8-x_yyy.UPD).
     Rename the copy on the card, not your stock file.
  4. Run the camera's normal firmware update; don't touch the battery or card until it finishes.
  5. After the restart: SET -> Compression -> JPG fine+RAW.
  6. Open a test shot's .RAW in Lightroom: White Balance "As Shot" should look like the JPG.""" + after)


if __name__ == '__main__':
    main()
