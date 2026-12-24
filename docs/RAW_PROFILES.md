# Raw-converter colour profiles for the M8

What is inside the profiles that Adobe Camera Raw / Lightroom and Capture One use for the Leica M8,
how they work, and how they relate to this project's DNG files and in-camera JPG curves.

Educational research only. The profile files belong to Adobe and Phase One. They are **not** in
this repository and must not be added to it. To look at your own copies, use
`tools/m8_profileinfo.py`, which prints a file's structure and summaries but never dumps its tables:

    python3 tools/m8_profileinfo.py "M8 Digital Camera Camera Standard.dcp" "LeicaM8-Generic.icm"
    python3 tools/m8_profileinfo.py "LeicaM8-Generic.icm" "LeicaM8-Generic UV-IR.icm" --compare

Results below were taken from the copies on the author's computer (2026-12-11).

## Adobe: DNG Camera Profiles (`.dcp`)

A `.dcp` is a small TIFF-structured file (magic `IIRC`) holding only the profile tags of the DNG
specification (chapter 6). Lightroom and Camera Raw apply it in this order:

1. **ColorMatrix1 / ColorMatrix2:** XYZ → camera RGB, measured under two light sources (here Standard
   A = tungsten, and D65 = daylight). The converter interpolates between them for the shot's white
   balance.
2. **ForwardMatrix1 / 2:** white-balanced camera RGB → XYZ (D50), the working space.
3. **HueSatMap** (optional; none in the M8 profile): small colour corrections that are part of the
   calibration.
4. **LookTable:** the "look". A 3-D table indexed by hue × saturation × value. Each cell holds a hue
   shift in degrees, a saturation factor and a value (brightness) factor. Values between cells are
   interpolated.
5. **ToneCurve:** the contrast curve, as (input, output) points. It replaces Adobe's default curve.

A profile is only offered for a raw file whose `UniqueCameraModel` matches the profile's exactly.

### The M8 "Camera Standard" profile

- One profile, in four files that differ only in `UniqueCameraModel`: `Leica M8`, `Leica M8 Digital`,
  `Leica M8 Digital Camera` and `M8 Digital Camera`. The data is otherwise identical.
- Leica's own DNG and this project's in-camera DNG both write `M8 Digital Camera`, so only that copy
  ever applies to M8 files.
- `ProfileName` "Camera Standard", © 2008 Adobe, embed policy "embed if used". Adobe's "Camera …"
  profiles aim to match the camera maker's own JPG rendering.
- **Colour matrices:** Adobe's M8 matrices (tungsten, D65). The DNG writer in this project puts the
  same matrices into every file (they agree to within 0.0001), so a DNG from the camera and this profile agree on the colours.
  ForwardMatrix1 = ForwardMatrix2.
- **LookTable:** 36 hues × 16 saturations × 16 values (9,216 cells). The ranges are −56° to +30° hue
  shift, ×0.29 to ×1.74 saturation and ×0.37 to ×1.90 value. At mid brightness and fairly high
  saturation:

  | Hue (HSV) | Hue shift | Saturation | Value |
  |---|---|---|---|
  | 0° red | +1° | ×0.99 | ×0.62 |
  | 30° orange | +9° | ×1.07 | ×0.76 |
  | 60° yellow | +5° | ×1.12 | ×0.89 |
  | 120° green | −5° | ×1.20 | ×0.87 |
  | 150°–180° cyan | −20° to −27° | ×1.09 | ×0.96–1.07 |
  | 240° blue | −1° | ×1.02 | ×1.16 |
  | 270° violet | +8° | ×0.88 | ×0.81 |
  | 330° magenta | 0° | ×1.01 | ×0.76 |

  In short: cyans turn towards green, oranges towards yellow, greens gain saturation, and saturated
  reds and magentas are darkened. Cells are in DNG order (value outermost, then hue, then
  saturation); this table reads value 8 of 15 and saturation 10 of 15.
- **ToneCurve:** 60 points with a lifted midtone. 18 % grey comes out at 0.31, 0.5 → 0.59,
  0.9 → 0.92.

## Capture One: ICC input profiles (`.icm`)

Capture One describes a camera with an ICC profile of class "input" (`scnr`), mapping camera RGB to
Lab. It applies its own tone curve afterwards (for example "Film Standard"), so the profile holds
colour only, no contrast.

The M8 has two, both by Phase One:

| File | Name | Date |
|---|---|---|
| `LeicaM8-Generic.icm` | Leica M8 generic | 2006-07-17 |
| `LeicaM8-Generic UV-IR.icm` | Leica M8 generic UV-IR | 2007-06-28 |

Both have the same structure:
- **A2B0, a lut16:** per-channel input curves (256 entries, a strong lift: 0.25 → 0.59) → a
  **33 × 33 × 33 grid** (35,937 points) of Lab values → identity output curves. This is the profile
  that is actually used.
- **A matrix + curve fallback** (rXYZ/gXYZ/bXYZ and 256-entry TRCs), for software that can't use the
  grid. It is identical in both files.

**The two differ only in their grids.** The input curves are identical, and the neutral axis is
identical (largest difference ΔE 0.04). Saturated colours differ: on average ΔE76 6.3, and up to 39
for strong oranges and reds. There the generic profile reaches the edge of Lab (b\* ≈ 127), and the
UV-IR one is about a third less saturated.

The M8 has a weak infrared-blocking filter, and Leica supplied UV/IR-cut filters for its lenses. The
name suggests the UV-IR profile is meant for pictures taken through such a filter, where the red
channel responds differently. That is an inference from the name, not documented by Phase One here.

## How this relates to the camera

- **The camera's JPG** is made by the Blackfin image processor from a colour matrix and per-channel
  tone curves (the `GAMMA` table of the LUTS lump; see FINDINGS "JPG tone curves"). This project's
  `tools/m8_profile.py` can rewrite those curves as picture profiles (`.LUT`).
  - A `.dcp` tone curve is the same kind of object: it could become a `.LUT` curve through the tool's
    "x,y points" input.
  - Neither the Adobe LookTable nor the Capture One grid can be reproduced in camera: no 3-D colour
    stage has been found in the JPG pipeline, so they could only be approximated by a 3 × 3 matrix.
- **The DNG** written by this project carries Adobe's matrices but no look. Lightroom applies
  whichever profile the user picks (Adobe Color, Camera Standard …).
  - A DNG can embed a profile, but this LookTable alone is about 110 KB. The tag block written by the
    camera lives in a 7,952-byte unused sensor row.
  - So at most a tone curve and a profile name could ever be embedded by the camera.

## Can a camera matrix reproduce them? (desktop test, 2026-12-11)

The M8's JPG pipeline is known to have one 3 × 3 colour matrix and per-channel tone curves. So the
question is how close the best possible matrix gets to each profile's colour. Tone is left out on
purpose: curves can be copied separately.

Run it on your own copies with numpy:

    work/venv/bin/python tools/m8_profilefit.py look "M8 Digital Camera Camera Standard.dcp"
    work/venv/bin/python tools/m8_profilefit.py icc LeicaM8-Generic.icm "LeicaM8-Generic UV-IR.icm"

**Method**
- **Error measure:** CIEDE2000 (ΔE00) on the 24 ColorChecker patches (X-Rite Lab D50 values) and on a
  broad set of everyday colours (L\* 20–90, chroma up to 70). As a rough guide, about 1 is barely
  visible side by side, 2–3 is noticeable and 5 or more is obvious.
- **Greys stay grey:** the matrix is constrained to keep neutrals neutral, as a camera matrix must.
- **Adobe:** the LookTable is applied as the DNG SDK does (HSV in linear ProPhoto RGB, trilinear
  interpolation) and compared with the same colours through the best matrix. A matrix in ProPhoto
  corresponds to a matrix in any other linear RGB space, including the camera's.
- **Capture One:** the 33³ grid is compared with "tone + matrix". The tone is taken from the grid's own
  grey axis, so greys match exactly and what remains is colour. The ColorChecker patches are found in
  the grid by solving it backwards.

**Results (mean / worst ΔE00)**

| Target | ColorChecker | Broad set |
|---|---|---|
| Adobe Camera Standard look: no look at all | 3.7 / 8.2 | 5.6 / 17.8 |
| Adobe Camera Standard look: best matrix | 2.7–2.9 / 6.1–6.5 | 4.8 / 18.7 |
| Capture One generic: best matrix | 2.5 / 5.3 | 3.5 / 9.3 |
| Capture One generic UV-IR: best matrix | 2.4 / 5.1 | 3.5 / 11.2 |

**What this means**
- **Adobe:** a matrix closes only about a quarter of the gap. It helps for oranges and blues
  (orange 7.0 → 4.2, blue 3.5 → 2.1). It barely helps for skin, reds and yellows (light skin 5.8 → 6.1,
  moderate red 8.2 → 6.0), where the look changes brightness and hue per region.
- **Capture One:** the grid is a calibration rather than a stylised look, so it is closer to a matrix.
  The best matrix still misses by about 2.5 on average, most on bluish green, skin and reds (4–5).
  Capture One's own tone curve is not part of the profile, so its full look cannot be read from these
  files.
- **So:** in the camera, a profile could copy the tone curve and get part of the way on colour.

## The camera's colour stage is a pair of matrices (Blackfin research, 2026-12-11)

A search of the image processor's code for anything beyond a matrix found **no 3-D colour stage**.
It did find that the colour step is a little richer than one matrix:

- For each colour space and Saturation step, Leica stores **two 3 × 3 matrices**.
- Each pixel uses the first matrix if its blue is at least its green (blues, cyans, purples) and the
  second otherwise (reds, yellows, greens), in white-balanced camera RGB.
- The two differ only in how they use green and blue, by equal and opposite amounts. They therefore
  agree exactly where blue = green, so there is no visible seam.

This is a simple hue-dependent transform, with two regions instead of one. Fitting such a pair
instead of a single matrix (`tools/m8_profilefit.py` prints both):

| Target | Single matrix | Leica-style pair |
|---|---|---|
| Adobe Camera Standard look | 2.9 / 4.8 | 2.4 / 4.4 |
| Capture One generic | 2.5 / 3.5 | 2.2 / 2.9 |
| Capture One generic UV-IR | 2.4 / 3.5 | 2.1 / 3.1 |

(mean ΔE00, ColorChecker / broad set)

- **Where it helps:** mostly the warm colours. Against Adobe's look, orange improves from 4.2 to 1.8,
  orange-yellow from 5.9 to 1.9 and light skin from 6.1 to 4.4.
- **What remains:** the rest needs finer, region-by-region control, which the camera does not have.
- **Caveat on the split:** it was computed in a camera space derived from Adobe's daylight matrix, an
  approximation of the M8's own.

The matrices live in the same table as the JPG tone curves. The camera appears to re-read them for
every shot from the copy that a loaded picture profile replaces. If so, a picture profile could
carry its own matrix pair as well as its curves. That is static evidence; it has not been tested on
a camera yet.

## sRGB Standard v2 trial (2026-12-17)

The owner installed the trial on the M8. Daylight photographs and image quality
review are pending. The public v0.14.0 builds remain unchanged.

Version 2 was selected from 23 local RAW simulations. It keeps Leica's colour
matrices and changes only the sRGB Standard contrast curve. The simulation
interprets the first seven points in the M8 Film Standard file as a linear-light
response, interpolates them and applies sRGB encoding. This approximation has
yet to be compared with actual Capture One exports. No ICC profile is needed.

With a local stock update in `firmware/stock/m8-2_014.upd` and the developer
environment, verify the trial in memory from the repository root.

    work/venv/bin/python tools/m8_standardtest.py "/path/to/LeicaM8-Film Standard.fcrv"

Add `--build` to write or verify the file in `build/test-standard-v2/`.
Keep the source curve, photos and generated firmware local.

- Base v0.14.0 with `--info --dial-ev --lens` has SHA-256
  `da3377a6ef5fdac453e5a531407b664b9cb9e4bdec98a75f01eae96ba3e965f9`.
- Trial SHA-256 is `25f8501c80d449d7533404ed63f33b3fb0025d699d93443731e81311982b8491`.
- All 1,786 changed bytes lie in GAMMA slot 7 (zero-based), file offsets
  `[0x48f4, 0x50f4)`. Restoring that 2,048-byte curve recovers the base exactly.

For daylight evaluation, use sRGB, Standard contrast and JPG fine+RAW. Record
whether a UV/IR filter was fitted. Keep paired files for comparing shadow detail,
midtones and bright textured highlights with the simulation.

## Four-profile desktop study (2026-12-18)

The current focus is **Adobe Camera Standard**. The first modeled Adobe
color fit made daylight matching worse. The matched Lightroom study below
tests a new fit. Capture One validation awaits actual exports. The two C1
views are subtle variations with identical tone. Their mean separation
was 1.21 ΔE00 in daylight and 0.69 in the lightbox. No physical filter
comparison was made. Filter use on these samples is unknown.

### Reproduction

These scripts record the experiment on the author’s own files. The seven
capture pairs, Lightroom export and commercial profile files are private
and excluded from Git. A clean checkout alone cannot reproduce the scores.
The scripts expect the filenames listed below and the Film Standard path
in `tools/m8_profilelab.py`. Use the analysis environment with Pillow and
run Python with assertions enabled.

From the repository root, run `work/venv/bin/python tools/m8_profilelab.py`
and open `build/profile-lab/index.html` locally. Select **Compare two** for
a movable split, including curve-only versions. Keep the generated data
private. The run uses the local 2.014 update, M8 Adobe DCP and both C1
input profiles in `profiles/`, the installed macOS M8 Film Standard file
and paired captures in `fromcameraimports/`. Add `--check-transfer` to run
the historical picker with Unicorn and ARM assembly tools. No firmware
image or card profile is generated.

The targets are modeled from profile data. **There are no matched
Lightroom or Capture One exports in the test.** The numbers measure
model approximation error, with each target compared against the same
three approaches. They do not rate the attractiveness of a look or
identify the correct physical filter. They differ from the earlier
color-only chart estimates because they include tone, clipping and
quantization and use sampled sensor colors.

| Scene and modeled target | Stock Leica | Tone only | Tone and matrices |
|---|---:|---:|---:|
| Daylight, Camera Standard | 2.60 | **2.22** | 2.70 |
| Daylight, C1 Generic | 3.12 | 2.42 | **1.74** |
| Daylight, C1 Generic UV-IR | 3.29 | 2.28 | **1.57** |
| Blue lightbox, Camera Standard | 3.07 | 2.54 | **2.11** |
| Blue lightbox, C1 Generic | 5.51 | **1.94** | 2.05 |
| Blue lightbox, C1 Generic UV-IR | 4.87 | **1.56** | 2.46 |

Mean ΔE00 on rendered sRGB, lower is closer. The viewer includes 90th
percentiles. Four ISO 160 captures L1032936–39 and three ISO 640 repeats
L1032948–50, 1,200 samples each with peak linear channel between 0.01
and 0.99. The second set is a single scene. Scene, light and ISO change
together. No claims about skin tones, tungsten or high ISO in general.

### Model checks

- Each frame uses one average of the Bayer greens, recorded white balance,
  measured black level, aligned sensor crop and one global gain estimated
  from its camera JPEG. A separate pixel grid checks reconstruction with
  the actual shooting curve (v2 outdoors and stock indoors). Gains were
  1.00–1.02. Absolute channel differences had medians of 2–4 and 90th
  percentiles of 11–21 on a 0–255 scale. The four views always use a
  stock Leica baseline. Fine detail, NR and sharpening are outside the model.
- The [Adobe Camera Matching](https://helpx.adobe.com/camera-raw/desktop/edit-and-enhance-images/tone-and-color/adjust-color-rendering-camera-camera.html)
  target uses Camera Standard, the common forward matrix, linear ProPhoto
  LookTable and a hue-preserving tone approximation using the DCP knots.
  See the [SDK reference implementation](https://android.googlesource.com/platform/external/dng_sdk.git/+/master/source/dng_reference.cpp).
- Both Capture One targets use the ICC A2B0 grid, assuming inverse neutral-axis
  encoding of linear camera RGB, then the earlier approximation of Film
  Standard on linear sRGB. Capture One treats [film curve and ICC choice
  separately](https://support.captureone.com/hc/en-us/articles/360002424317-What-is-the-Curve-section-of-the-Base-Characteristics-tool).
  The input encoding and curve application are assumptions. These can
  only be calibrated against real exports.
- Fit on a synthetic 13³ grid, independent of the photographed colors,
  with weighted Lab residuals favoring moderate chroma. Enforce neutral
  row sums, continuity at B=G, signed Q13 coefficients and 11-bit input
  to the 2,048-entry 8-bit tone table. An unweighted sensitivity run
  produced the same ordering within each row.

### Switching and remaining tests

The historical stage 13 picker sent Leica → Camera Standard → Generic →
UV-IR → Leica in one emulated session. The simulated card and send routine
were stubs. At 0x906C4 the ARM code supplied LUT 1, flag 1 and 31,760
matching bytes each time. Only the sRGB Standard matrix pair (36 bytes
at GAMMA+0x2CC) and curve (2,048 bytes at +0x3C10) were eligible to change.
The last payload matched stock in full. No Blackfin code changes required
for this transfer test. The old picker state overlaps the current manual
lens selection at 0x1531FC. Do not reuse that address.

A native menu should default to Leica, keep independent state, reject
unverified table contents, apply only while idle and confirm a successful
transfer before displaying a new choice. The historical loader checks
size and 24 header bytes only. Verify the DSP response on both frame
halves with a matrix-only change and a stock restore. This first model
covers full-size sRGB and Standard Contrast and Saturation only. Other
steps select different slots and would need separate calibration or an
explicit fallback. For converter validation, compare matched, unedited
sRGB exports of the same RAWs, fixed white balance, no auto adjustments,
both ICC choices with Film Standard and Adobe Camera Standard.

## First matched Lightroom export (L1032936, 2026-12-18)

Run `work/venv/bin/python tools/m8_lrcheck.py` from the repository root
with the local inputs used in the preceding study and the L1032936 pair
under `LRExports/`. Open `build/lr-check/index.html`. This comparison
supersedes the modeled Adobe target for this photograph only.

The exported RAW matches the earlier RAW byte for byte. Lightroom Classic
16.1 recorded Camera Standard, As Shot (5600 K, +11), zero exposure and
basic tone adjustments, linear point curve, sharpening 40, luminance NR
0 and color NR 25. The sRGB export is 3964 × 2642 with no user crop.
Three phase-correlation checks agreed on the 3936 × 2624 camera frame
starting at (14, 6). The physical camera JPEG used the earlier v2 curve.

| Rendering | Mean ΔE00 | Median | P90 | Mean ΔL* |
|---|---:|---:|---:|---:|
| Camera JPEG, v2 | 3.60 | 3.72 | 4.77 | +3.52 |
| Simulated Leica stock | 3.17 | 3.13 | 4.68 | +2.59 |
| Prior Adobe tone | 3.59 | 3.45 | 4.91 | +2.75 |
| Prior Adobe tone and matrices | 4.39 | 4.19 | 6.29 | +3.46 |
| Leica with fitted gain | 2.26 | 2.03 | 3.70 | −0.08 |
| Prior Adobe tone with fitted gain | 2.68 | 2.24 | 4.76 | −0.07 |
| Fitted tone | 2.05 | 1.74 | 3.46 | −0.32 |
| Fitted tone and matrices | 1.70 | 1.34 | 3.24 | −0.23 |

Scores compare all 40,344 aligned 16 × 16 block averages in encoded sRGB
against the export, including shadows and highlights. Positive ΔL* means
brighter than Lightroom. As before, the simulation uses a common 1.02
sensor scale estimated from the camera JPEG. Gain, tone and color fits
hold out one quadrant at a time, sampling 1,100 blocks from the other
three. The fitted curve uses 14 monotone knots, the color model uses
two neutral-preserving Q13 matrices continuous at B=G. Viewer previews
use a single fit across the scene. Scores use held-out quadrants.

The fitted stock-curve input adjustment was −0.16 to −0.18 EV. This is a
rendering adjustment, not a proposed change to metering. Color improved
the fitted curve in all four quadrants. The full-scene tone-only fit
flattened the lowest input codes, so check deep shadows in particular
before adopting any curve. A single outdoor scene cannot establish
performance on skin, indoor light, highlights or other exposures. Freeze
a candidate before testing separate RAW/export pairs. No firmware change.
