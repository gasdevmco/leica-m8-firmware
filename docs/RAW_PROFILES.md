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
