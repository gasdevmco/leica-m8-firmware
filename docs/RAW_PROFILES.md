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
