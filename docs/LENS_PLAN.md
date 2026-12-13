# Manual lens selection for uncoded lenses — plan (2026-12-11; test build 2 `bf802d12…` camera-tested, reported 2026-12-13)

Like the M9's manual lens choice: pick a lens from Leica's own list on the camera, so an uncoded lens
gets what a coded one gets. Static research: FINDINGS "Lens detection and lens corrections" and
"Lens byte path in the PXA".

## What a picked lens gets

| | Stock, uncoded | Picked lens |
|---|---|---|
| MakerNote 0x310 (lens type; Lightroom's lens-profile choice) | 0 | the picked lens |
| JPG vignetting / cyan-corner correction (Blackfin OBJ) | off | Leica's set for that lens and the estimated aperture |
| Auto + UV/IR | no effect | the UV/IR set (Blackfin reads the menu setting itself) |
| `.RAW` / our DNG pixels | uncorrected | uncorrected (OBJ never runs on `.RAW`) |
| EXIF FocalLength | 0 | probably still 0 (no stock writer found) |
| Data sent to the body controller (M16C) | from the raw mount byte | **unchanged** (computed from the raw byte) |

## How it works

- **Hook:** the 4 calls of `resolve(L, raw)` 0x3E56C (0x3F088, 0x3F274, 0x3FB5C, 0x401C4) go to a wrapper.
  If the raw code is 0 (uncoded) and a lens is picked, the wrapper passes `pick_code × 4 | (raw & 3)`;
  otherwise it passes `raw` unchanged. Then it tail-calls 0x3E56C, so everything after is Leica's code:
  - **Lens Detection Off:** `resolve` returns 0, as stock. The pick has no effect.
  - **Coded lens:** never replaced.
  - **Frame lines:** `resolve` accepts a fixed-focal lens only when the mount's frame-line bits match
    the lens's pair, so a pick stops applying if a lens with other frame lines is mounted. Whether an
    uncoded lens reports its frame-line bits is unknown: the Lens page shows them (first test).
  - The re-resolve on each status message (0x3F15C) picks up a new or cleared pick by itself.
- **The wrapper during startup:** the body controller sends the lens message at power-up, so the wrapper
  runs then. The pick is 0 after every start (zeroed .bss), so at startup it is a pure pass-through: 3
  instructions, then Leica's call with every register as stock. **This needs an exception to the rule
  "new code stays out of startup" (owner's decision).**
- **State:** 4 bytes at 0x1531FC (`ldimg`'s filename buffer, zeroed at start-up; used by the
  `--profiles` picker, which is not offered and will not combine with this). The pick lasts until
  power-off. Nothing is written to settings or EEPROM.
- **Lens page:** a third page in the dial overlay (DOWN: EV -> ISO -> **Lens** -> EV, UP the other way;
  the dial walks Leica's list in table order, "None" first). It shows:
  - the picked lens on a red bar ("None" on grey), the previous and next lens in grey;
  - **"In use: <lens>"**: the lens byte the firmware resolved (what the next shot gets). With an uncoded
    lens and a pick this shows the pick, or "None" if Leica's frame-line check refused it. This answers
    the frame-line question on the camera; a coded lens shows its own name;
  - the active profile's Lens Detection (red "Lens detection off: no effect" when Off).

  Drawing uses the dial pages' existing GUI calls.
- **Code space:**
  - `tools/asm/m8_lens.s` in `bf_ldrcomp` (0x2BAE4, 476 of 828 bytes): stub, wrapper, `vt_lens`, list
    logic;
  - `tools/asm/m8_lenspage.s` in `bf_checktrans` (0x2B4B0, 560 of 568 bytes): stub, the page content;
  - `tools/asm/m8_infoeviso_lens.s`, which is m8_infoeviso.s with `LENS = 1`, in the dial region (2,428 of
    2,492 bytes): the third page; `ev_key` / `ev_held` unchanged, `ev_timer` moves to 0x2C658.

  With LENS = 0 the shared source still assembles to the shipped red bytes.
- **Build:** add-on `--lens` (needs `--dial-ev --red`, not with `--profiles`): `dial = 'lens'` in
  m8_dngpatch (`DIAL_LENS_PIECES`). Test build `dng --meta --serial --info --dial-ev --red --lens --bia`
  = `44b1bf32…` (test build 1, flashed 2026-12-11), then `bf802d12…` (test build 2: a Lens-page step that
  changes the pick sends Camera stats' body request, command 0x33, so the pick applies at once; build 1
  applied a first pick only at the next resolve, e.g. after INFO). It needs its own camera test before it is offered (owner's
  rule 2026-11-02).

## Test plan

**Desktop (before any flash)**
1. **Unicorn test of the wrapper on Leica's real `resolve`:**
   - uncoded + pick → the picked byte;
   - coded → unchanged;
   - Detection Off → 0;
   - frame-line mismatch → 0;
   - pick 0 → stock result, with registers and memory writes identical to stock.
2. **`tools/m8_lenstest.py` (62 checks, about 17 s):** the above, plus
   - the key handler, every key in every GUI state, as v0.12.0;
   - the three pages' keys;
   - the real lens step;
   - the timer;
   - paint PNGs `work/lens-*.png`;
   - fixed cross-region addresses = the symbols;
   - changes only in the declared regions;
   - references into the new code.
3. **`m8_savetest --build … --lens` 77/0, `m8_combotest` 59/0, `m8_evtest` 260/0** (shipped builds unchanged).

**Camera results so far (2026-12-11):** step 1 startup normal; step 2 frame lines as designed;
step 3: 0x310 = 0x7A (Summicron 35 f/2) in JPG and DNG of 14 pairs, Lightroom shows it (the mounted lens
was an uncoded 7Artisans 35 mm); step 4: the pick brightens the JPG corners 10-25 % and removes the cyan
(L1032788/789). Bug found: a first pick lagged until INFO was opened (fixed in test build 2, `bf802d12…`).
Test build 2: owner reported 2026-12-13 that everything works (pick applies at once, steps 5-6).

**Camera** (scratch card, full battery, recovery card with the stock `.upd`; roll back to v0.12.0
`b84e42a3…`)
1. **Startup:** power on with no pick. The camera behaves exactly as v0.12.0; the Lens page shows "None"
   and "In use: None".
2. **Frame lines:** with each of your lenses mounted, pick that lens, and then a lens with *other* frame lines.
   If "In use" follows the matching pick but stays "None" for the other one, the mount reports frame-line
   bits for uncoded lenses. If it follows both, it doesn't, and the fallback applies.
3. **Pick a lens, take a JPG fine+RAW shot:** `m8_metacheck` shows the picked lens in MakerNote 0x310 in
   the JPG and in our DNG, and Lightroom offers or applies that lens's profile.
4. **Corners:** with a wide lens, shoot an evenly lit wall twice, with no pick and with a pick. The JPG
   corners are brighter and less cyan with the pick; the RAWs are identical in the corners.
5. **Lens Detection settings:** Auto + UV/IR changes the JPG corners again (only for wide lenses), and Off
   gives the no-pick result.
6. **Power off and on:** the pick is gone ("None").

## Owner's decisions (2026-12-11)

1. **Startup exception allowed** for the pass-through wrapper on the lens path, which runs at power-up.
   Only for this wrapper: with pick = 0 it must pass Leica's values through unchanged (emulator-checked).
2. **The pick lasts until power-off.** No EEPROM or settings writes. Keeping it across power-off would
   need Leica's settings code: a separate question, not part of this piece.
3. **The frame-line check stays on** (Leica's own check in `resolve`). If uncoded lenses turn out not to
   report frame-line bits, the wrapper falls back to the lens's own bits.
