# leica-m8-firmware

> **Current version [v0.15.0](https://github.com/gasdevmco/leica-m8-firmware/releases/tag/v0.15.0)**
> The optional [JPEG noise reduction menu](#jpeg-noise-reduction) lets you switch spatial filtering
> between shots. The author tested this build on an M8 at ISO 640 on 2026-12-18.
> Open questions are listed under [Known limitations](#known-limitations).
> Forks are welcome under the [license](#license). Never add Leica firmware files to a fork.

Tools for patching the firmware of the **Leica M8** so it:

1. **Keeps "JPG fine+RAW" selected.** This hidden service-mode setting saves the sensor's full 14-bit
   data. Stock firmware hides it and resets it at every power-on; the patch makes it a normal SET menu
   choice that stays selected.
2. **Writes a 14-bit DNG in the camera.** In JPG fine+RAW mode, the camera saves a JPG plus a 14-bit
   DNG that Lightroom opens directly, with exposure time, ISO, capture date, **the camera's own
   white balance** (Lightroom's "As Shot" matches the JPG) and the Leica MakerNote. The camera's own
   DNG mode is 8-bit (companded); this keeps the full sensor data and needs no conversion step.

Optional add-ons:

- **INFO shows Camera stats** (`--info`, experimental): shutter count, battery, temperature and lens code.
- **Exposure compensation and ISO on the rear dial** (`--dial-ev`): turn the dial in shooting mode
  instead of going through the SET menu; UP/DOWN switch between the two.
- **Manual lens choice for uncoded lenses** (`--lens`, with `--dial-ev`): a third dial page to pick
  the mounted lens from Leica's own list, so the camera treats it as coded (lens in the files, JPG
  corner correction). With it, UP/DOWN on the D-pad also open the dial pages.

- **JPEG noise reduction** (`--nr-menu`, experimental) adds Off and On below Contrast.
  Use it with `--info --dial-ev --lens`.

> **Status: tested on the author's camera; the DNG writer also on a second M8.** Every part runs on
> the author's M8 with firmware 2.014, and the DNG writer with and without `--dial-ev` was tested
> independently on another M8. It is experimental, not affiliated with or endorsed by Leica, and
> flashing modified firmware is at your own risk. Read [Safety and recovery](#safety-and-recovery)
> before flashing anything.

**No Leica firmware is included in this repository**, and none should ever be added: the firmware is
Leica's copyright. You supply your own copy of the stock update file; every script checks its SHA-256
and refuses anything else.

## Contents

- [Why 14-bit?](#why-14-bit)
- [What you get](#what-you-get)
- [Requirements](#requirements)
- [Build your firmware file](#build-your-firmware-file)
- [Flash it](#flash-it)
- [Safety and recovery](#safety-and-recovery)
- [Known limitations](#known-limitations)
- [Research and Development](#research-and-development)
- [Work in progress: picture profiles](#work-in-progress-picture-profiles)
- [Work in progress: RAW-only shooting](#work-in-progress-raw-only-shooting)
- [How it works](#how-it-works)
- [For developers](#for-developers)
- [Testing without a camera](#testing-without-a-camera)
- [Repository layout](#repository-layout)
- [Credits](#credits)
- [License](#license)

## Why 14-bit?

The M8's own DNG mode doesn't store what the sensor recorded. Analysis of its files (details in
[`docs/FINDINGS.md`](docs/FINDINGS.md), "Camera's own 8-bit DNG") shows that before saving, the camera:

- **subtracts the black level and clips everything below it to zero.** In a test frame, about 6% of
  all pixels were exactly 0. The faint noise and detail just above and below black are thrown away.
- **compresses the remaining range to 8 bits (256 levels)** with a square-root curve.

Apart from that it's still raw data: no noise reduction, sharpening or demosaicing.

The 14-bit file keeps every sensor value: 16,384 levels, with black recorded as metadata instead of
cut off. In practice that means:

- **Better shadow recovery.** When you lift dark areas, the 14-bit file has real tonal data and
  natural noise there, instead of clipped, blotchy blacks.
- **Smoother gradients under heavy edits.** The 8-bit file's steps are about as large as the sensor
  noise at base ISO, which hides them in normal use. Strong curves or large exposure pushes can turn
  them into banding in skies and smooth surfaces; the 14-bit file has 64× finer steps.
- **More room for later processing.** Lightroom's denoise and black-level adjustments, or tools like
  m8raw2dng2's dark-frame corrections, work from the untouched data.

At normal exposure with moderate edits, the two look very similar: the difference shows when you
push a file. The cost is size. A 14-bit raw is about 21 MB, twice the camera's DNG, so cards fill
faster and each shot takes longer to save.

## What you get

After flashing, choose SET → Compression → **JPG fine+RAW** once; it stays selected. Each shot
then produces:

- `L10xxxxx.JPG`: the camera's normal JPG, used by in-camera review.
- `L10xxxxx.RAW`: 21,049,052 bytes. Its contents are a complete 14-bit DNG (uncompressed CFA, M8
  colour matrices, white level 16383, black level matched to the ISO) with, from the shot:
  - exposure time, exposure program, ISO, shutter value, exposure bias, max aperture, focal length
    and date;
  - **the white balance the camera used** (DNG AsShotNeutral). Lightroom's "As Shot" matches the
    JPG, with Auto as well as with a preset such as Tungsten. If the camera ever has no value ready,
    the file falls back to a daylight balance, so it always opens;
  - **the Leica MakerNote**, the same 18 entries as in the JPG: body serial, lens code, the light
    meter's readings, and so on. The lens code is only set when the body identified the lens (a
    6-bit coded lens with lens detection on);
  - **the body serial number** as the standard EXIF and DNG serial-number tags (BodySerialNumber,
    CameraSerialNumber), so Lightroom shows it as Serial Number. Leica's own DNG mode writes the second one.

Lightroom opens the `.RAW` file as is; for other software, rename the extension to `.DNG`. The
image data is the camera's own 14-bit RAW, untouched, so [m8raw2dng2](https://github.com/botrx555/m8raw2dng2)
still converts these files if you want its extras (dark-frame subtraction, defect-column repair,
lens names for uncoded lenses).

Long exposures also write the camera's dark frame as `L10xxxxx.BIA`, as stock does in this mode.
PLAY skips these files, as it skips `.RAW` files. Up to v0.10.0 PLAY could stop on the `.BIA` and hang the camera ([#8](https://github.com/gasdevmco/leica-m8-firmware/issues/8)).

The other Compression modes (JPG fine, JPG basic, DNG, DNG+JPG) are unchanged stock code. Switching
to one of them turns the new code off completely.

### Add-on: INFO Camera stats (`--info`, experimental)

On a stock M8 the INFO button does nothing in shooting mode; with `--info` it shows:

<p align="center"><img src="docs/assets/info-camera-stats.png" width="480"
alt="Camera stats screen: Shots taken, Battery, Temperature, Lens code, Firmware"></p>
<p align="center"><sub>The screen as drawn by the patch code, rendered in the emulator with the
camera's own drawing routines and fonts (<code>tools/m8_inforender.py</code>). Values are example
values, shown 2× size.</sub></p>

| Shots taken | Battery | Temperature | Lens code | Firmware |
|---|---|---|---|---|
| the body's shutter counter | Empty … Full | the body's reading, shown as °C | the code the body reads from the lens mount | 2.014 + INFO |

INFO or SET closes it; every other key is ignored while it is open. The values are the ones Leica's
hidden service page "Body Debug Data" shows; the screen asks the body controller for them the same
way that page does (a read-only request). Service mode is unchanged: after the service button
sequence, INFO still opens the service menu. The screen is in English only. Tested on the author's
camera.

### Add-on: Exposure compensation and ISO on the rear dial (`--dial-ev`)

On a stock M8, exposure compensation and ISO are only in the SET menu. With `--dial-ev`, the first
click of the rear dial in shooting mode opens the exposure compensation page; further clicks change
it by ⅓ EV (−3 to +3 EV). UP or DOWN switches to the ISO page and back; there the dial moves
through AUTO, 160, 320, 640, 1250 and 2500:

<p align="center"><img src="docs/assets/dial-ev.png" width="640"
alt="Exposure compensation page at +1 EV with a scale from -3 to +3, and the ISO page with six cells, 1250 highlighted"></p>
<p align="center"><sub>Rendered in the emulator with the camera's own drawing routines and fonts
(<code>tools/m8_evtest.py</code>), 2× size.</sub></p>

- The first click only opens the page, so a bumped dial changes nothing. On the page, every click
  changes the value straight away; exposure compensation shows in red when it isn't 0.
- The page closes 2 seconds after the last key, or at once with SET, INFO, any other button or
  the shutter. The values stay set, also after power-off, exactly like a SET-menu change: they are
  the same settings. Exposure compensation is changed by Leica's own (unused) dial routine found in
  the firmware; ISO the same way the SET menu changes it, and the viewfinder's shutter speed follows
  at once (A mode). The shot's EXIF shows both.
- Works in every shooting mode where the menu setting does. Service mode and Simple mode are
  unchanged (the dial does nothing there, as in stock).

It combines with `--info`. Tested on the author's camera and, with the DNG writer, on a second M8.

### Add-on: Manual lens choice (`--lens`, with `--dial-ev`)

The M8 reads a 6-bit code from the lens mount to know which lens is on. Uncoded lenses (older Leica
lenses, most other makers) report nothing, so the camera skips its JPG corner correction and writes
"no lens" in the files. Like the M9's manual lens menu, `--lens` adds a third page to the dial
overlay (DOWN from the ISO page): the dial walks through the lenses in Leica's own table, named as the
camera names them (focal length, aperture and Leica order numbers, e.g. `1.4/50; 11868/11856`).

<p align="center"><img src="docs/assets/lens.png" width="640"
alt="Lens page with 1.4/50 picked and in use, Lens detection Auto; the same page with Lens detection Off, in use None"></p>
<p align="center"><sub>Rendered in the emulator with the camera's own drawing routines and fonts
(<code>tools/m8_lenstest.py</code>), 2× size.</sub></p>

- **"In use"** shows the lens the next shot gets. The picked lens then goes through Leica's own code,
  as a coded lens would: it is written in the JPG's and the DNG's Leica MakerNote, so Lightroom picks
  its lens profile, and the JPG gets Leica's vignetting and cyan-corner correction for that lens
  (Lens Detection *Auto + UV/IR* selects Leica's set for a UV/IR filter). The DNG's pixels are never
  corrected, as in stock.
- It needs **Lens Detection** (SET menu) on *Auto* or *Auto + UV/IR*; with *Off* the pick has no
  effect and the page says so. A coded lens always wins over the pick. The camera still checks the
  mount's frame-line position: a picked lens with other frame lines than the mounted one is not used
  ("In use: None").
- The pick is kept until power-off (nothing is saved to the camera's settings) and starts at *None*.
- Lightroom shows the name of the lens you picked, not of the lens mounted: pick the Leica lens
  closest to yours. On the author's camera, a 7Artisans 35 mm with *Summicron 35 f/2* picked got
  10–25 % brighter JPG corners without the cyan cast.

**D-pad:** with `--lens`, UP or DOWN in shooting mode also opens the dial pages, on the exposure
compensation page, like the first click of the dial (nothing changes yet); on the page they switch
pages as before. LEFT and RIGHT keep their stock role: they are part of the camera's hidden
service-mode button sequence.

Tested on the author's camera (`--info --dial-ev --lens`, 2026-12-13).

### JPEG noise reduction

Open **MENU → Noise Reduction**, just below Contrast, and confirm your choice with SET.
The change applies to the next JPEG. The choice is held in RAM and defaults to **Off**
on a cold boot. The label is in English.

<img src="docs/assets/nr-menu.png" width="420" alt="Emulated M8 menu showing Noise Reduction with Off and On choices">

- **Off** skips Leica’s spatial noise filter. Expect more visible grain and larger JPEGs.
- **On** enables the original filter. Sharpening remains a separate setting.

The build keeps Leica’s stock tone curves, color tables and JPEG compression settings.
The switch leaves hot-pixel correction and long-exposure dark-frame processing alone.

At ISO 640 and 1/90 s, the three JPEGs measured 4.47, 2.37 and 4.48 MB in the planned
Off → On → Off sequence. Pixel-to-pixel variation in one dark wall patch fell 69% in the
middle JPEG, then returned to baseline. Variation in the corresponding RAW patch stayed
within 0.3%. These are measurements from one scene. See the
[measurements and method](docs/FINDINGS.md#iso-640-menu-trial-on-camera-2026-12-18).

## Requirements

- A Leica M8 running firmware **2.014**, the only version these patches are made and tested for.
- Leica's stock 2.014 update file, unmodified: `m8-2_014.upd`, SHA-256
  `99f5254847a92c68086f37b1a4140c359379801b479df12052136abb73f09ed0`. The same file is used to
  return to stock.
  - **Where to get it:** Leica's own download links for 2.014 are gone. The author's copy came from
    the French driver archive TousLesDrivers:
    [Leica M8/M8.2 firmware 2.014](https://www.touslesdrivers.com/index.php?v_page=23&v_code=38007&v_langue=en)
    (`m8-2_014.zip`, 2.1 MB; unzip it to get `m8-2_014.upd`). Softpedia also lists it. Any copy
    works as long as its SHA-256 matches the one above: `m8patch.py` checks this and refuses
    anything else, so a damaged or altered file can't get through.
  - **Coming from 2.024:** owners report downgrading 2.024 → 2.014 with this file (the updater
    accepts older versions; see [FINDINGS](docs/FINDINGS.md#updater-behaviour-pxa)). The author's
    camera was already on 2.014, so the downgrade itself hasn't been tested here.
    2.024 changes lens recognition and replaces the Blackfin image processor firmware.
    The JPEG tone curves are identical. The NR patch depends on 2.014-specific code
    locations. See the [firmware comparison](docs/FINDINGS.md#2024-follow-up-with-blackfin-disassembly-2026-12-22).
- Python 3 (any recent version; the one built into macOS works). Nothing else to install.

## Build your firmware file

Download or clone this repository, then run, with the path to your stock file:

```sh
python3 m8patch.py ~/Downloads/m8-2_014.upd                      # the build
python3 m8patch.py ~/Downloads/m8-2_014.upd --info --dial-ev     # with both add-ons
python3 m8patch.py ~/Downloads/m8-2_014.upd --info --dial-ev --lens   # + manual lens choice
python3 m8patch.py ~/Downloads/m8-2_014.upd --info --dial-ev --lens --nr-menu
```

`--info` and `--dial-ev` can be used alone or together; `--lens` needs `--dial-ev`. The experimental
`--nr-menu` requires all three options above so the output matches the camera-tested file.
The script follows these checks.

- only reads your stock file and never changes it;
- refuses anything that isn't Leica's unmodified 2.014 file;
- writes the result to `build/m8-2_014-patched.upd` (with add-ons: `…-patched-info.upd`,
  `…-patched-dial.upd`, `…-patched-info-dial.upd`, `…-patched-dial-lens.upd`,
  `…-patched-info-dial-lens.upd`, `…-patched-info-dial-lens-nr-menu.upd`). It never overwrites an existing file;
  `--out-dir DIR` writes somewhere else;
- writes it only if it is byte-identical to one of the builds below, and prints its SHA-256, whether
  that exact file was tested on a camera, and the next steps.

### Builds

Each build is made of pieces: the RAW patch with the DNG writer (with the serial number) and the `.BIA` fix
(always), Camera stats, the dial and the Lens page.
**Every piece has been tested on a camera.** The pieces live in separate parts of the firmware and
don't touch each other, so a build contains each piece's code byte for byte as it was tested;
`tools/m8_combotest.py` checks the six original builds and separately verifies the exact NR menu
image and its stock color tables.
Builds marked *exact* were also flashed as that exact file.

| Build (2.014) | SHA-256 | On a camera |
|---|---|---|
| the build | `cde20bdb5545db8ed57a423026cebfe9bfe4f93beca70cdcec02f7deb642d75f` | pieces |
| + `--info` | `a13c79b5b4a884849325296cdfa181a1336746699a8025cef73217fe49343890` | pieces |
| + `--dial-ev` | `e3e8d213bc27a1d089bed2f3e18b68133d31d4ee0554b5a5e45d569f383d4591` | pieces |
| + `--info --dial-ev` | `b84e42a32c0e774918602e1caf1b466329129f0566726c7af16a0627702b51ed` | exact (2026-12-11) |
| + `--dial-ev --lens` | `cbd50d1c17f32624600ab1f9601cf724aab37a0163483dff9bfd7ff339845274` | pieces |
| + `--info --dial-ev --lens` | `da3377a6ef5fdac453e5a531407b664b9cb9e4bdec98a75f01eae96ba3e965f9` | exact (2026-12-13) |
| + `--info --dial-ev --lens --nr-menu` | `afc504f70ac6f19bda175762de352e51efc22445e676da6748564ef9d6880973` | exact (2026-12-18) |

*Pieces*: each piece was flashed and tested on a camera inside an earlier build: the DNG writer
with white balance in `4359b04b…` (2026-11-05/06) and with the serial number in `b84e42a3…` (2026-12-11), Camera stats in `32e6854e…` (2026-10-23), the
dial (EV + ISO) in `796ecbc6…` (2026-11-06), its Leica-red colour in `4cefacf1…` (2026-12-05) and the
`.BIA` fix in `107ee469…` (2026-12-11), the dial with the Lens page and the D-pad in `da3377a6…`
(2026-12-13), see [CHANGELOG](CHANGELOG.md). `afc504f7…` (with `--nr-menu`) is the build on the
author's camera.
If you flash one of these builds, please report how it went
(add-ons, SHA-256) in an issue.

Earlier versions offered more combinations (Option 1 without the DNG writer, the DNG writer without
white balance, the picture-profile picker). Their hashes stay in the [CHANGELOG](CHANGELOG.md), so a
file built with an earlier version can still be checked.

## Flash it

1. **Fully charged battery.**
2. Keep a **second card holding only the stock `m8-2_014.upd`**, ready to roll back.
3. Format a card in the camera and copy the built file from `build/` onto it. **On the card, rename
   it to `M8-2_014.UPD`**: the updater only looks for `M8.UPD` or `M8-x_yyy.UPD`. Rename the copy on the card, not your stock file.
4. Run the camera's normal firmware update, the same as for Leica's own file. The progress bar
   usually pauses around 60% before completing. **Don't touch the battery or card while it runs.**
5. After the restart: SET → Compression → **JPG fine+RAW**. Take a test shot and open its `.RAW` in
   Lightroom: White Balance "As Shot" should look like the JPG. With `--info`, press INFO in
   shooting mode: Camera stats appears, INFO or SET closes it. With `--dial-ev`, turn the rear dial
   in shooting mode (first click opens the page), then UP/DOWN for ISO. With `--lens`, DOWN twice
   opens the Lens page, and UP/DOWN also open the dial pages.

## Safety and recovery

**What the patches change, and what they don't.** The RAW patch changes three instructions: one in
the settings loader, which runs at every start-up (it keeps JPG fine+RAW instead of resetting it),
and two in the SET-menu loader (they list it in Compression). The DNG writer adds its code, reached
from the RAW writer's last block, plus one changed branch in the file-save routine: in JPG fine+RAW
mode the RAW asks the image processor for the white balance first, as a DNG does in stock DNG+JPG
mode. `--info` adds the INFO screen (reached through one changed branch), and `--dial-ev` adds the
dial code (two changed branches in the key handler plus one entry of the screen's event table, for
its 2-second close). `--lens` adds the Lens page to the dial code, sends the camera's four
calls of its lens-resolve routine through a small wrapper, and points the key table's UP entry at
the dial code (DOWN already reaches it).
Only `--nr-menu` also changes both Blackfin DSP cores, the main menu and the per-shot
JPEG settings packet. A fault could affect menu operation or image processing. Recovery
by SD card depends on the camera still reaching its updater.
Unchanged components include the bootloader (RedBoot, not in the update file at all), the
SD-card updater, the rest of the startup code and other update components (FPGA, body controller, fonts, lens table). The patch scripts check this
automatically on every build (details: [docs/FINDINGS.md](docs/FINDINGS.md)). The new DNG code runs
only while a JPG fine+RAW shot is being saved, never at startup or during an update. It writes only
into the unused last sensor row of the image buffer, and it range-checks every write. The `--info`
code runs only when INFO is pressed in shooting mode; it opens the screen the way the camera's own
service menu does, draws with the camera's own drawing routines, and changes no settings. The `--dial-ev` code runs only when the dial is turned in shooting mode (and for the
keys while its page is open); it changes exposure compensation with the camera's own routine for it
and ISO with the same three steps the SET menu uses, so both settings update the same way as from
the menu (and like the menu, the camera saves them at power-off), and shows them with the same
screen mechanism as `--info`. The `--lens` wrapper is the only new code that also runs at
start-up (the body controller reports the lens then): with no lens picked, which is always the
case after power-on, it passes the camera's own values through unchanged (emulator-checked for
every possible lens byte); with a pick it only replaces the "uncoded" code. The Lens page writes
only its own pick, which is lost at power-off, and asks the body controller for the same (read-only)
data the Camera stats screen shows, so that the camera applies the pick at once.

**Rolling back.** The updater accepts the same or an older version, so flashing the stock
`m8-2_014.upd` from the card returns the camera to stock. This relies on the patched firmware
starting up: the SD-card updater is part of the same program, so a build that failed to start
would also block recovery from the card (it would then need Leica service). That is why every
build is emulator-tested before it is published and the start-up changes are kept to the one
instruction above. The author has done patched → stock → patched on hardware. Before sending the
camera to Leica for service, reflash stock.

**If something looks wrong while shooting** (freeze, error, odd behaviour):

1. **Pull the battery first.** Not the power switch, and don't remove the card. Power-state changes
   and card insert/remove make the camera save its settings; a battery pull saves nothing.
2. Power on, set Compression to **JPG fine** (the new code never runs then), and reflash stock.

## Known limitations

- **Tested on two cameras so far** (the author's, and the DNG writer with and without the dial on a
  second M8). Single shots, long exposures, power cycles, and continuous shooting until the buffer
  fills (without the DNG writer) are tested; the DNG writer hasn't had the full burst test yet.
- **The files are named `.RAW`, not `.DNG`.** A build that names them `.DNG` exists (stage 5,
  for developers), but on the camera, review of a JPG + `.DNG` pair then shows only the DNG's file
  name and can't reach the JPG, because these DNGs have no embedded preview. Keeping `.RAW` keeps
  in-camera review working normally.
- **Black level** follows the ISO (92 at ISO 160, doubling per step to 1472 at ISO 2500, the rule
  from Arvid Kuehl's m8raw2dng, confirmed on the author's camera). One value for all four colour
  channels; whether green needs a slightly higher value is still open.
- **Not included yet:** an embedded preview. The lens is in the Leica MakerNote only (no EXIF LensModel).
- **`.BIA` dark frames** (written for long exposures) also get the TIFF header bytes, but no DNG tags.
  Converters that skip the header, such as m8raw2dng2, aren't affected.
- **Firmware 2.014 only.** Other versions haven't been tested, and the scripts refuse them.
- **`--info`:** the screen is English only, and the temperature is the body's own reading, shown as
  °C. If the camera is switched off while Camera stats is open, the service page "Body Debug Data"
  shows Camera stats instead until the next restart (no effect outside service mode).
- **`--dial-ev`:** the values show on the rear screen only, not in the viewfinder (Leica's own,
  unfinished version of this feature would have used the viewfinder display, but the body controller
  never enables it). The page always opens on exposure compensation.
- **`--lens`:** EXIF FocalLength stays 0 for a picked lens (no stock code writing it was found; untested
  with coded lenses, which the author doesn't have). The list holds only the lenses in Leica's 2.014
  table, in table order.
- **The NR menu build (`afc504f7…`), `--info --dial-ev` (`b84e42a3…`, v0.12.0) and `--info --dial-ev --lens`
  (`da3377a6…`) have been flashed as those exact files.** The others are made of the same camera-tested
  pieces (see [Builds](#builds)).

## Research and Development

These studies are separate from the released patcher. They do not change
the firmware you build with `m8patch.py`.

- [2.014 and 2.024 compared](docs/FINDINGS.md#2024-follow-up-with-blackfin-disassembly-2026-12-22).
  Both Blackfin cores changed. The main processor’s file-saving and card
  routines match byte for byte. The cause of the reported save failure remains open.
- [ISO 100 feasibility](docs/ISO100.md). The emulator can request ISO 100
  from the meter. Analog gain is a separate control. The camera’s actual
  gain range and highlight headroom still need hardware measurements.
- [JPEG colour profiles](docs/RAW_PROFILES.md#four-profile-desktop-study-2026-12-18).
  Desktop simulations compare Leica Standard with Adobe Camera Standard
  and two Capture One profiles. The [first Lightroom comparison](docs/RAW_PROFILES.md#first-matched-lightroom-export-l1032936-2026-12-18)
  tests one photograph. Validation on additional scenes is pending.

## Work in progress: picture profiles

Up to v0.7.0 an add-on (`--profiles`) let the camera load other JPG tone curves from the SD card,
for example film looks from Nikon Picture Control files: INFO → UP opened a list, SET loaded one
until power-off. It worked on the camera, but how it works isn't good enough yet, so it is not
offered for now and will come back reworked.

The research and tools stay in the repository: `tools/m8_profile.py` (turns Nikon `.ncp` files or
curve points into card files), `tools/m8_curvesim.py` (previews a curve on your own RAW), and the
notes in [FINDINGS "JPG tone curves"](docs/FINDINGS.md#jpg-tone-curves-and-picture-profiles-from-the-card-static-2026-10-23-research-only).
The `.LUT` files these tools make contain Leica data taken from your stock file, so keep them for
yourself, like the firmware.

## Work in progress: RAW-only shooting

Someone asked for saving only the RAW file (no JPG), to write faster. For that the camera's PLAY
button would have to show our DNGs. The research showed PLAY reads a DNG's raw data itself, and a
test build in the layout PLAY expects got that far: PLAY opened the files, but drew horizontal lines
and a washed-out purple image instead of the picture. The camera's display code seems to expect its
own raw format (smaller frame, 8-bit, black level removed), which our untouched 14-bit data isn't.
So RAW-only isn't offered; the builds keep writing the JPG next to the DNG. The notes are in
[FINDINGS "How PLAY reads a DNG"](docs/FINDINGS.md#how-play-reads-a-dng-static-2026-11-06-research-for-raw-only).

## How it works

The M8's update file is an uncompressed container ("PWAD") with no overall checksum. Its `PXA` part is
the main ARM program (Intel XScale, ARMv5TE, loaded at `0x20000`). Everything was found by static
analysis with Capstone and Ghidra, then checked in an emulator and on the camera.

- **Persistent RAW:** two branches that reset Compression 5 (JPG fine+RAW) to 1 are removed, at boot
  and when the SET menu opens. One constant makes the menu list six entries instead of five.
- **In-camera DNG:** the RAW file is already uncompressed 14-bit data with a 108-byte header,
  2,646 rows × 3,976 samples, and one unused trailing row. TIFF lets the tag directory sit anywhere,
  so the build:
  1. rewrites the header code so the first 8 bytes become a TIFF header pointing at the trailing row
     (same number of instructions, in place);
  2. adds a `bl` in the RAW writer's last-block branch to a small routine. The routine sits where the
     unused `writejpgipp` debug command used to be; its tables sit in the unused `ldimg` command.
  3. The routine copies a 1,224-byte DNG tag block (with the Leica MakerNote laid out as the JPG's)
     into the trailing row and fills the per-shot values from the shot's metadata, which the camera
     already holds for the JPG. The white balance is copied only when it has the form the image
     processor gives it.
  4. A short step after the white balance writes the body serial number (which the camera keeps
     for the MakerNote) as 7 digits into the serial-number tags; any other value leaves them empty.
  5. One more branch in the file-save routine makes the RAW ask the image processor for the white
     balance (and the review image) before its data, as a DNG does in stock DNG+JPG mode.

  The pixels are never touched or copied, and the file size and write path stay as in stock RAW
  mode; the white-balance request adds a short step before the RAW is written.
- **`.BIA` in PLAY:** files saved while the camera is on join PLAY's picture list whatever their type.
  PLAY skips names ending in `RAW` in five places: its four list-stepping routines and the picture
  counter. Each of those calls now goes to a 56-byte helper (in the space of the unused `bufstat`
  debug command) that also skips names ending in `BIA`. PLAY then treats a `.BIA` like a `.RAW`.
- **INFO Camera stats (`--info`):** one branch in the GUI's key handler sends INFO (outside service
  mode, where stock ignores it) to new code in the space of two unused Blackfin-test debug commands.
  It opens the service menu's Body Debug Data dialog the way the service menu does, with its own
  drawing and key methods while open, and restores the dialog's methods on close.
- **Dial EV + ISO (`--dial-ev`):** the rear dial sends two keys (`c`/`w`) that stock ignores in shooting
  mode. The firmware already contains Leica's EV step routine for them (part of an unused "EV fast
  access" window); two branches in the key handler send the dial keys to new code (in the space of
  four adjacent unused debug commands, `bf_dmatest` to `setting`), which opens the same borrowed
  dialog as INFO. While it is open, UP/DOWN swap its methods between the EV and ISO pages; the dial
  calls Leica's EV step, or for ISO does what the SET menu does (working profile, store the value,
  post "settings changed", which sends it to the body). The dialog's own timer, re-aimed through one
  entry of the screen's event table, closes it after 2 seconds.
- **Manual lens (`--lens`):** the four calls of the firmware's lens-resolve routine (mount byte →
  lens used) go to a wrapper that substitutes the picked lens only when the mount reports code 0;
  Leica's routine then does the rest (Lens Detection Off, frame-line check, notifying the image
  pipeline). The Lens page is a third page of the dial dialog; its code sits in two more unused
  debug commands (`bf_ldrcomp`, `bf_checktrans`). Details: [`docs/LENS_PLAN.md`](docs/LENS_PLAN.md). Its
  D-pad part: UP's entry in the key handler's switch table, and DOWN (outside that table), go to the
  same code as the dial keys, which opens the EV page.

Every address, offset and decision, with the evidence for it, is in
[`docs/FINDINGS.md`](docs/FINDINGS.md). The design, staging and risk assessment are in
[`docs/DNG_PLAN.md`](docs/DNG_PLAN.md). What Adobe's and Capture One's M8 colour profiles contain, and how
they relate to the camera's JPG curves, is in [`docs/RAW_PROFILES.md`](docs/RAW_PROFILES.md).

## For developers

`m8patch.py` is a thin front end. The builds come from the tools in `tools/`:

- `tools/m8_rawpatch.py` builds the RAW patch alone (Option 1 of earlier versions). `--no-menu`
  keeps the hidden button sequence for selecting RAW but still makes the choice stick.
- `tools/m8_dngpatch.py` builds from pieces: the offered base combinations as `dng --meta --serial [--info] [--dial-ev --red [--lens --pad]] --bia`,
  and every earlier combination (`raw-menu`, `dng` without `--meta`, `--profiles`). It prints every
  changed instruction and checks that nothing outside the pieces' declared regions changed. Each
  piece's camera test is recorded in `TESTED_PIECES`.
- `tools/m8_nrmenu.py` applies the optional menu and Blackfin changes to the verified
  `da3377a6…` base and checks the final hash. The public patcher needs only Python.
- Builds used to be numbered "stages". The diagnostic builds keep their numbers (`--stage N`): 1 =
  header canary, 2 = new code present but not hooked in, 3 = metadata dump, 5 = `.DNG` names, plus
  6, 7, 11, 12 (early INFO and tone-curve experiments). The old numbers of the regular builds (4, 8,
  10, 13–20) still work as aliases, so the notes in `docs/FINDINGS.md` resolve.

```sh
python3 -m venv work/venv && work/venv/bin/pip install -r requirements.txt   # Capstone, Unicorn, …
work/venv/bin/python tools/m8_dngpatch.py firmware/stock/m8-2_014.upd work/m8.upd dng --meta --info --dial-ev
```

## Testing without a camera

Unicorn-based emulator suites run the real firmware code from the stock file:

```sh
work/venv/bin/python tools/m8_emutest.py              # settings loader + SET menu, stock vs RAW patch
work/venv/bin/python tools/m8_savetest.py --build dng --meta   # a simulated shot through the real save path
work/venv/bin/python tools/m8_savetest.py                       # the same for every base build
```

How long they take (Apple M4 Max; expect longer on slower machines). Each prints `N passed, 0 failed`
at the end and prints little before that, so a long silence is normal.

| Command | What it covers | Time |
|---|---|---|
| `m8_emutest.py` | the RAW patch: settings loader and SET menu | ~1 s |
| `m8_savetest.py --build dng --meta` | one build through the save path | ~2.5 min |
| `m8_savetest.py` | the 6 base builds + the diagnostic builds, all variants | ~15 min |
| `m8_infotest.py` | INFO builds: key handling, every key in every GUI state | ~10 s |
| `m8_inforender.py` | INFO screens: rendered with the camera's drawing code (PNG) | ~2 s |
| `m8_evtest.py` | `--dial-ev` builds (EV, wake, EV + ISO): key handling in every GUI state, page keys, ISO step, close timer, Leica's EV step, screens | ~50 s |
| `m8_lenstest.py [--pad]` | `--lens` (`--pad`: with the D-pad, the offered version): the wrapper on Leica's real resolve routine (every lens byte), key handling, Lens page keys and steps, timer, screens | ~17 s |
| `m8_combotest.py` | six base builds plus the exact NR release, stock LUTS and flag restrictions | ~7 s |
| `m8_nrmenutest.py` | ARM menu emulation, 90 shot packets, assembly checks with ARM clang and GNU bfin-elf tools (no DSP emulation) | ~6 s |
| `m8_metacheck.py` | camera files: DNG white balance and MakerNote vs the JPG (plain Python) | ~1 s |

`m8_savetest.py` runs the real store routine, DMA handler, ring buffer and RAW writer. It models the
DMA controller and the card-writer task. For each build it compares the file that reaches the "card"
byte for byte with an independently computed expectation, logs every write the new code makes, and
checks that boot and update code are untouched. The stock build reproduces real camera files exactly.

The save-path test needs camera files, which aren't in the repository: `sampleraws/L1031902.RAW` +
`L1031902.JPG` (a JPG fine+RAW pair) and `sampleraws/L1031901.RAW`. Use your own files under those
names. `m8_emutest.py` needs the RAW-patch build at `firmware/patched/m8-2_014.upd`.

## Repository layout

| Path | Contents |
|---|---|
| `m8patch.py` | Build your firmware file, with or without the add-ons, from your stock file (start here) |
| `CHANGELOG.md` | Versions of this project, with the hash of every build ever offered |
| `tools/m8_rawpatch.py` | Persistent-RAW patch (2.014) |
| `tools/m8_dngpatch.py` | Builds from pieces (same flags as `m8patch.py`; diagnostic builds via `--stage N`), with region and hash checks |
| `tools/asm/` | Assembly source of the new code (DNG: `m8_header.s`, `m8_dngmeta.s`, earlier `m8_dnghook.s`; INFO and dial: `m8_info*.s`; lens: `m8_lens.s`, `m8_lenspage.s`) |
| `tools/m8_profile.py`, `tools/ncp.py`, `tools/m8_curvesim.py` | Picture profiles (work in progress): .LUT builder, Nikon .NCP reader, curve preview |
| `tools/m8_asm.py` | Assembles one source with clang and checks it against the frozen bytes |
| `tools/m8_wrapdng.py` | Desktop RAW → DNG wrapper; the reference for the in-camera file and its tag template |
| `tools/m8_metacheck.py` | Checks camera files: DNG white balance and MakerNote against the JPG |
| `tools/m8_emutest.py`, `tools/m8_savetest.py`, `tools/m8_infotest.py`, `tools/m8_inforender.py`, `tools/m8_evtest.py`, `tools/m8_combotest.py` | Emulator and build tests (durations under [Testing](#testing-without-a-camera)) |
| `tools/m8_font.py` | Decodes and renders the camera's GUI fonts |
| `tools/m8_reclaim.py` | Ranks unused debug commands as space for new code |
| `tools/m8_profileinfo.py` | Describes Adobe `.dcp` / ICC (Capture One) colour profiles; see [docs/RAW_PROFILES.md](docs/RAW_PROFILES.md) |
| `tools/m8_profilefit.py` | How close a single camera colour matrix gets to those profiles (needs numpy) |
| `tools/armtools.py`, `tools/split_upd.py`, `tools/ghidra/` | Analysis helpers |
| `docs/FINDINGS.md` | Reverse-engineering notes: addresses, formats, hardware test log |
| `docs/DNG_PLAN.md` | Design and staged plan for the in-camera DNG |
| `firmware/`, `build/`, `sampleraws/`, `work/` | Local only (git-ignored): firmware files, build output, camera samples, scratch |

## Credits

- **Arvid Kuehl** — the original m8raw2dng (m8raw2dng.de), who discovered how to unlock the M8's
  uncompressed RAW mode and turn its dumps into DNGs.
- **romanvail** — first surfaced the uncompressed-RAW mode on the Leica User Forum.
- **botrx555** — [m8raw2dng2](https://github.com/botrx555/m8raw2dng2), whose documentation of the RAW
  format and converter settings this work builds on.
- **Alex Hude** — "How to Hack an Expensive Camera…", the write-up on Leica's update-file format.

Leica and M8 are trademarks of Leica Camera AG. This project isn't affiliated with Leica Camera AG.

## License

The scripts, assembly sources and documentation in this repository are released under the
[MIT License](LICENSE). The license covers only this project's own work, not Leica's firmware, which
is not included and must not be added.
