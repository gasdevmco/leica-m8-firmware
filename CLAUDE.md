# Leica M8 firmware project

**Project reopened 2026-12-01 (closed 2026-11-08 when the owner sold the camera); camera back 2026-12-05.
v0.11.0 (`.BIA` PLAY fix, issue #8) and v0.12.0 (body serial in the DNG) released 2026-12-11; v0.12.0
`--info --dial-ev` (`b84e42a3…`) flashed and camera-tested that day. v0.13.0 (`--lens`, manual lens for
uncoded lenses) released 2026-12-13; `--info --dial-ev --lens` (`bf802d12…`) camera-tested. v0.14.0 (`--lens` also
gets the D-pad: UP/DOWN open the dial pages) released 2026-12-13; `--info --dial-ev --lens` = `da3377a6…`
camera-tested. The v0.15.0 JPEG NR menu is on hold pending further testing (2026-12-29).**

Personal reverse-engineering project on the author's own Leica M8 (running patched 2.014).
Goal 1: make the service-mode "JPG fine+RAW" (14-bit) setting persist — DONE, patched 2.014 flashed and
working on the camera (2026-10-19).
Goal 2: have the camera write 14-bit DNG directly — DONE (2026-10-20): Option 2 (`dng`, `55264b11…`,
BlackLevel per ISO): JPG fine+RAW writes JPG + 14-bit DNG content named `.RAW`; Lightroom opens it as
is. `.DNG` names (old stage 5) broke in-camera review, so the files stay `.RAW`.

**Builds = option + add-ons (since 2026-11-03; no more stage numbers).** Pieces, each camera-tested
(`m8_dngpatch.TESTED_PIECES`, the flashed build and date):
- `raw-menu` (Option 1, RAW patch, `f6589c41…`, 2026-10-19); `dng` (Option 2, `55264b11…`, 2026-10-21);
- `--info`: INFO in shooting mode shows Camera stats (`32e6854e…`, 2026-10-23);
- `--profiles`: Camera stats + picture-profile picker, UP → `\PROFILES\*.LUT`, SET loads until
  power-off (`d7a17ef2…`, 2026-10-27);
- `--dial-ev`: rear dial sets exposure compensation (Leica's dormant ⅓ EV step, shown on the rear
  screen, closes after 2 s or any key; `1254b743…` = `dng --profiles --dial-ev`, 2026-11-02).
- `--meta` (with `dng`): per-shot white balance + Leica MakerNote; code in `writejpgipp`
  (0x26D98), tables in `ldimg`. First version flashed 2026-11-05: MakerNote OK, WB not (the neutral
  isn't in the job yet at the RAW). Now with piece `meta fetch` (0x3CB98: a RAW asks for the neutral
  first, as a DNG does): **camera-tested 2026-11-05** as `dng --meta --profiles --dial-ev`
  (`4359b04b…`, WB + MakerNote == the JPG; `TESTED_PIECES['meta']`; .BIA long exposure 2026-11-06).
**Offered builds (owner's decision 2026-11-06): one base = `dng --meta` (RAW menu + DNG + WB/MakerNote),
add-ons `--info`, `--dial-ev` → 4 builds (`m8_dngpatch.BUILDS`); since v0.13.0 also `--dial-ev --lens`
with and without `--info` → 6 builds; since v0.14.0 the offered `--lens` = `--lens --pad` (D-pad, dial 'lenspad'). Since v0.11.0 every build also has `--bia`
(PLAY skips `.BIA` like `.RAW`; pieces in `bufstat` 0x2A488 + 5 call sites; camera-tested 2026-12-11), and since
v0.12.0 `--serial` (meta = 'serial': body serial in CameraSerialNumber/BodySerialNumber; camera-tested 2026-12-11).
Never put the owner's real body serial in repo text (public).** `raw-menu`, `dng` without `--meta` and
`--profiles` are no longer offered (the picker is a work in progress: owner doesn't like how it works);
they stay buildable for history (`ALL_BUILDS`, 18 earlier combinations). **RAW-only / PLAY of our DNG
(`dng --play`, `352964b7…`) = work in progress**: flashed 2026-11-06, PLAY drew lines / a purple image,
rolled back (owner: our original approach works; FINDINGS "`dng --play` test build"). **Owner's decision 2026-11-02:
a build may ship when every piece is camera-tested**, pieces byte-identical to those builds and regions disjoint (`tools/m8_combotest.py`).
A new or changed piece needs its own camera test. **Use `--info --dial-ev --lens`
(v0.14.0, `da3377a6…`) as the baseline. JPEG NR changes are on hold pending further testing.
The patcher rejects `--nr-menu`. Keep both Blackfin cores stock.**
The historical NR experiment changed PXA menu and shot hooks and both Blackfin cores.
`tools/m8_nrmenu.py` pins input and output hashes. Run
`work/venv/bin/python tools/m8_nrmenutest.py` for ARM menu emulation,
90 packet checks and reassembly of both sources (no Blackfin emulation).
`--dial-ev` = EV + ISO pages since v0.9.0 (piece `dial iso`; first click only opens, UP/DOWN switch pages).
Since v0.10.0 the offered `--dial-ev` is `--dial-ev --red` (Leica-red highlight; 4 words differ from `dial iso`);
shipped 2026-11-07 under the owner's waiver, camera-tested 2026-12-05 (`TESTED_PIECES['dial red']`; `WAIVED_PIECES` empty).
Owner's decisions: no histogram / image screens (PLAY has one); INFO = Camera stats (an M10-style
overview was built and rejected 2026-11-03); stock tone curves stay the default (a built-in MODERN
curve, old stage 12, was flashed and rolled back 2026-10-27).
History: builds used to be numbered stages. Diagnostic / one-off builds keep their numbers
(`m8_dngpatch.HISTORY`, `--stage N`: 1 canary, 2 idle, 3 dump, 5 .DNG names, 6 INFO → Body Debug Data,
7 histogram screens, 11 `\PROFILE.LUT` test, 12 MODERN default); old numbers of builds are aliases
(`OLD_NUMBERS`: 4 dng, 8 dng --info, 10 raw-menu --info, 13 dng --profiles, 14 raw-menu --profiles,
15-20 the --dial-ev builds) so FINDINGS and old hashes still resolve. Don't add new numbers.

Read `docs/FINDINGS.md` first — it holds every address, offset, hash and conclusion so far.
For Goal 2, read `docs/DNG_PLAN.md` — the agreed approach, tag list, constraints, firmware leads and step-by-step work plan.

## Layout
- `firmware/stock/` — untouched Leica .upd files. Never modify; verify SHA-256 against FINDINGS.
- `firmware/patched/` — generated by `tools/m8_rawpatch.py`. Regenerate rather than hand-edit.
- `m8patch.py` — user front end: `python3 m8patch.py stock.upd [--info] [--dial-ev [--lens]] [--out-dir DIR]`
  → `build/m8-2_014-patched[-info][-dial[-lens]].upd` (via `m8_dngpatch.build_file(stock, 'dng', info, dial, True)`).
  Writes the exact NR image or results matching `TESTED` (6 hashes, each "exact" or "pieces" camera-tested; `PENDING` =
  built but refused until camera-tested); never overwrites. The old option words and `profiles` are refused
  with a hint; .LUT files are made with `tools/m8_profile.py` directly (dev tool).
- `tools/split_upd.py` — `python3 tools/split_upd.py firmware/stock/m8-2_014.upd work/split-2.014`
- `tools/armtools.py` — Capstone helpers (dis, xrefs, callers); defaults to `work/split-2.014/PXA.bin`
- `tools/m8_rawpatch.py` — `python3 tools/m8_rawpatch.py firmware/stock/m8-2_014.upd firmware/patched/m8-2_014.upd`
- `tools/m8_emutest.py` — Unicorn test of the RAW patch (~1 s): `work/venv/bin/python tools/m8_emutest.py [-v]`
- `tools/m8_dngpatch.py` — builds from pieces, with region / original-byte checks and disassembly of every change:
  `work/venv/bin/python tools/m8_dngpatch.py firmware/stock/m8-2_014.upd OUT.upd dng --meta [--info] [--dial-ev]` (offered builds;
  also `raw-menu|dng [--meta] [--info|--profiles] [--dial-ev]` for earlier ones)
  (or `--stage N` for a HISTORY / old number)
- `tools/m8_infotest.py` — INFO builds (old numbers 6-8, 10, 11, 13, 14) vs `dng` / Option 1: real key handler, all keys and GUI states (~10 s):
  `work/venv/bin/python tools/m8_infotest.py [-v]`
- `tools/m8_inforender.py` — INFO screens (old number 8 = `dng --info`; `--stage 7`/`10`/`11`/`13`/`14`): runs the real GUI paint code, writes PNGs + checks (~2 s):
  `work/venv/bin/python tools/m8_inforender.py [image.JPG] [--stage 7|8|10] [--out DIR] [-v]`
- `tools/asm/` — assembly sources of the new code (`m8_header.s`, `m8_dnghook.s`, `m8_dngmeta.s`, `m8_info.s`, `m8_infoscreens.s`, `m8_infostats.s`, `m8_infoprofile.s`, `m8_infopicker.s`, `m8_infoev.s`, `m8_lens.s`, `m8_lenspage.s`); `tools/m8_asm.py X.s`
  assembles one and prints bytes + SHA-256 (the patch script carries the frozen bytes; `m8_asm.symbols()` gives label offsets).
- `tools/m8_combotest.py` — the NR build plus 6 base builds: hash, == build_file, each piece byte-identical to its
  camera-tested build, changes only in the pieces' regions (~5 s): `work/venv/bin/python tools/m8_combotest.py`
- `tools/m8_evtest.py` — the 2 offered `--dial-ev` builds vs the same build without it: key handler (all keys, 12 GUI states),
  page keys, timer, Leica's EV step run for real, paint PNGs `work/ev-*.png` (~30 s): `work/venv/bin/python tools/m8_evtest.py [-v]`
- `tools/m8_lenstest.py` — `--lens` (manual lens for uncoded lenses, docs/LENS_PLAN.md): resolve wrapper on Leica's real
  resolve, key paths, three dial pages, lens step, timer, paint PNGs `work/lens-*.png` (~17 s):
  `work/venv/bin/python tools/m8_lenstest.py [-v] [--pad]` (`--pad`: the D-pad test build, UP / DOWN open the EV page)
- `tools/m8_savetest.py` — emulated RAW save path, tests the 4 builds + diagnostic builds 1/2/3/5 against the camera
  samples (M4 Max: ~10 min all, ~2.5 min one build; `--build` takes any earlier build too):
  `work/venv/bin/python tools/m8_savetest.py [--build dng --profiles --dial-ev | --stage N] [--quick] [-v]`
- `tools/m8_reclaim.py` — ranks debug-command handlers as reclaimable space: `work/venv/bin/python tools/m8_reclaim.py`
- `tools/m8_font.py` — decodes the GUI fonts, renders text or a glyph sheet (read-only):
  `work/venv/bin/python tools/m8_font.py work/split-2.014/GUI_FONT1.bin text "ISO 640" out.png`
- `tools/m8_profile.py` — tone curve → `build/profiles/NAME.LUT` (stock GAMMA with 15 new curves: one
  tone, Leica's 5 Contrast steps, encoded for Adobe RGB / sRGB / ECI RGB; contains Leica data, private).
  Source: Nikon .NCP or "x,y" points (on `--base srgb|modern|leica`), or built-in `modern`, `moderndr`,
  `srgb`, `leica`, `stock` (exact copy). `--preview X.RAW` renders it from your RAW (FINDINGS "JPG tone curves"):
  `work/venv/bin/python tools/m8_profile.py firmware/stock/m8-2_014.upd X.NCP|modern [--preview X.RAW]`
- `tools/ncp.py` — Nikon Picture Control (.NCP) reader (no M8 knowledge).
- `tools/m8_profileinfo.py` — read-only summary of Adobe .dcp / ICC (Capture One) profiles; research in
  `docs/RAW_PROFILES.md`. `profiles/` holds the owner's Adobe/Phase One files: gitignored, never commit them.
- `tools/m8_profilefit.py` — best 3x3 matrix vs a .dcp LookTable (`look`) or ICC grid (`icc`), dE2000 (numpy).
- `tools/m8_curvesim.py` — renders .LUT curves from a RAW + its camera JPG (fits the camera's colour from
  the JPG; checks itself against the JPG, ~2 levels): `… m8_curvesim.py STOCK.upd X.RAW A.LUT [B.LUT]` → `build/curves/`
- `tools/m8_curvetest.py` — curve checks (~1 s): Leica rebuild, valid tables, stage 12 vs 11 only in GAMMA curves.
- `tools/ghidra/` — headless Ghidra scripts (M8Pre seed/options, M8Xrefs refs into ranges, M8Coverage).
  Ghidra 12.1.4 + Temurin JDK 21 unpacked in `work/ghidra/` (re-download if work/ is wiped). Run:
  `JAVA_HOME=work/ghidra/jdk-21.0.12.1+1/Contents/Home work/ghidra/ghidra_12.1.4_PUBLIC/support/analyzeHeadless work/ghidra/proj m8 -import work/split-2.014/PXA.bin -overwrite -loader BinaryLoader -loader-baseAddr 0x20000 -processor ARM:LE:32:v5t -scriptPath tools/ghidra -preScript M8Pre.java -postScript M8Xrefs.java name:lo:hi ...`
- `tools/bf_split.py` — BF lump (Blackfin boot stream, both cores) → memory blocks:
  `python3 tools/bf_split.py work/split-2.014/BF.bin work/bf-2.014`
- `tools/bf_dis.py` — Blackfin disassembly helper (needs `bfin-elf-objdump`: GNU binutils 2.47 built with
  `--target=bfin-elf` into `work/bfin/install/`; rebuild if work/ is wiped):
  `python3 tools/bf_dis.py funcs|dis ADDR [N]|func ADDR|callers ADDR|xref LO [HI]|find REGEX` (FINDINGS "Blackfin code")
- `tools/m16c_srec.py` — M16C lump (S-records) → flash image at 0xC0000 (read-only research; never patch
  the M16C): `python3 tools/m16c_srec.py work/split-2.014/M16C.bin work/m16c-2.014.bin`, then Ghidra
  (`-processor M16C/60:LE:16:default -loader-baseAddr 0xC0000 -preScript M16CPre.java -postScript
  M8Listing.java OUT.lst`; `M8Seed.java ADDR…` for jump-table targets) (FINDINGS "M16C body controller")
- `tools/m8_wrapdng.py` — desktop prototype of the in-camera RAW→DNG wrap: `python3 tools/m8_wrapdng.py sampleraws/X.RAW` [--meta]
- `tools/m8_metacheck.py` — `--meta` camera files: DNG MakerNote / AsShotNeutral vs the JPG, job dump:
  `python3 tools/m8_metacheck.py fromcameraimports/L*.RAW`
- `fromcameraimports/` — staging area for files copied off the camera card (test shots of each build). Keep.
- `luttests/` — camera JPGs of the tone-curve tests (stage 11). Keep.
- `sampleraws/` — camera samples (RAW, JPG, lens-cap frames) and DNGs generated from them. Keep.
- `work/` — scratch output (split lumps etc.), safe to delete.
- Sibling repo `../m8raw2dng2` — botrx555's RAW→DNG converter; `docs/PROCESSING.md` documents the RAW format.

## Rules
- Safety first: never touch RedBoot, FSL, M16C, FPGA, or PXA boot/update paths.
- PXA image cannot grow (.bss starts at image end 0xF1BB0). New code goes in reclaimed space.
- Every patch: minimal, verified by disassembly and a byte diff against stock, documented in FINDINGS.
- New code must target ARMv5TE ARM mode (XScale), no VFP/Thumb-2.
- DNG work (details and reasons: `docs/DNG_PLAN.md` §6):
  - Hook only the JPG fine+RAW save path; JPG / DNG / DNG+JPG modes stay stock (they are the kill switch).
  - New code never writes flash or EEPROM and never calls settings-save, flash or update routines.
    It only writes inside the image DMA buffer (bounds-checked in the code; skip the write if out of
    range) and its own stack; the emulator test fails on any other write.
  - Each build may differ from Option 1 only in its pieces' declared regions; checked automatically.
    New features are new pieces (flags), never new stage numbers.
  - New code stays out of startup. Before each flash, confirm the boot/update code is byte-identical
    and unreachable from the changed regions (done for stage 4, FINDINGS "Staged DNG builds").
    Stage 2 (hook off, idle test) is optional since 2026-10-20 (owner's decision): its reclaimed
    space is byte-identical to stages 4-5, so it adds diagnosis, not recoverability.
  - After any anomaly on a test build: pull the battery first — not the power switch, not the card
    (power-state changes and card insert/remove save settings to EEPROM; a battery pull saves nothing).
  - Before any new flash: rollback drill done once (patched → stock → patched), full battery,
    scratch card for shooting, separate recovery card holding only the stock .upd.
- INFO / GUI work (stage 6+, FINDINGS "GUI"): same rules as DNG work, plus
  - Hook only the application key handler's INFO case outside service mode (0x44F68); service mode
    and the `lensinfo` case stay stock. New code runs only when INFO is pressed, never at startup.
  - New code may call only existing GUI routines with the arguments the firmware itself uses for the
    same page (drawing: fill / line / text routines, FINDINGS "GUI"), and may write only: the GUI flag
    bytes the firmware's own path writes (app+0x2548F, camInfoMenu+0x99), the borrowed dialog's
    method-table pointer (restored on close), the framebuffer, and its stack. Body link: only
    command 0x33 (debug data, a read) via 0x3E238. `tools/m8_infotest.py` (key path) and
    `tools/m8_inforender.py` (paint) fail on any other call or write.
  - Never open other service pages (Production Test, EEPROM Check, Hardware ID's, …) from new code.
  - Stage 11 only (tone-curve test, owner's OK 2026-10-23; FINDINGS "JPG tone curves"): UP on the
    Camera stats screen may also take the shared file buffer without waiting (0x20F18; busy -> do
    nothing) and release it (0x20F64), read one card file `\PROFILE.LUT` with the emFile calls
    open/size/read/close (0xA6428 / 0xA4F6C / 0xA6A84 / 0xA6498), and send it to the Blackfin as
    LUT 1 (GAMMA) with 0x906C4 -- only if it is 31,760 bytes with the stock GAMMA header. Never
    write, rename or delete card files; never call the update / LUT-boot routines (0x23104,
    0x23BC4, 0x22004 …). Test curves must rise steadily (no inverted curves).
  - Stage 13 (picker) may in addition read the `\PROFILES` directory with the emFile calls OpenDir /
    ReadDir / GetName / GetAttr / GetSize / CloseDir (0xA479C / 0xA4804 / 0xA4898 / 0xA4864 / 0xA48D8 /
    0xA47D0; always closed), and keep its state in 16 bytes at 0x1531FC (the `ldimg` debug command's
    filename buffer, .bss, zero at every start-up) — no other new writes. Loads only files of 31,760 bytes
    with the stock GAMMA header, as stage 11.
  - Dial EV (stages 15-18, owner's OK 2026-10-31): new code lives in the reclaimed `setting` debug
    command (0x2C44C-0x2C9F4) and is reached only from the application key handler's switch default
    (0x44EDC) and its "`a` held" exit (0x44E9C) for the dial keys `c`/`w`, and from the GUI event
    table's handler word for event 0x271E (0xEF2B4; anything not ours goes on to 0x43B64). It may in
    addition call Leica's dial step 0x65954 (changes exposure compensation + working-profile index
    exactly as the SET menu, posts event 0x2715) and arm the dialog's own timer (0x8BD10(dialog+0x60,
    0x271E, 2000, 1, 0, 0, 0)). Never in service mode or Simple mode (settings override 5); every other
    key returns with all registers as stock. `tools/m8_evtest.py` fails on any other call or write.
    D-pad (`--pad`, owner's OK 2026-12-13, `da3377a6…` camera-tested 2026-12-13; offered with `--lens` since v0.14.0): UP / DOWN also reach ev_key / ev_held (`d` via the
    switch default, `u` via its switch-table word 0x44F10) and open the EV page like the first dial click.
    LEFT / RIGHT stay stock (they build the service-mode button sequence, 0x44C64).
  - Dial ISO (`--dial-ev --iso`, owner's OK 2026-11-06): as Dial EV, code over the adjacent reclaimed
    debug commands `bf_dmatest`, `mgs`, `stress`, `setting` (0x2C038-0x2C9F4, stubs at the four entries).
    While the page is open UP/DOWN switch EV / ISO page (dialog+0 = vt_ev / vt_iso); on the ISO page the
    dial may in addition write the active profile's ISO (+0x20), call 0x219D4(settings, 4) and post
    0x2715 with the SET menu's 0x35208([0xD421C], [0xD4220]), in the order of Leica's 0x65954.
  - Manual lens (`--lens`, owner's OK 2026-12-11, plan `docs/LENS_PLAN.md`): the 4 calls of
    `resolve` 0x3E56C (0x3F088, 0x3F274, 0x3FB5C, 0x401C4) may go to a wrapper that substitutes the
    picked lens byte only when the raw code is 0 and a lens is picked, then tail-calls 0x3E56C. **The
    only new code allowed to run at startup:** with pick = 0 it passes every register through as stock.
    State: 4 bytes at 0x1531FC (never with `--profiles`), lost at power-off; no settings/EEPROM writes.
    The Lens page is a third dial page (same GUI-call rules as Dial EV / ISO); code in `bf_ldrcomp`
    (0x2BAE4) and `bf_checktrans` (0x2B4B0). It may also read the resolved lens byte [[0xD421C]+0x95EC],
    and a Lens-page dial step that changes the pick makes Camera stats' body request (command 0x33 via
    0x3E238, reply into its own stack) so that Leica's resolve applies the pick at once.
    Test build 1 `44b1bf32…` (`build/test-lens/`) flashed 2026-12-11 (pick lagged until INFO); test build 2
    `bf802d12…` (`build/test-lens2/m8-2_014-lens2-info-dial.upd`), camera-tested (owner, 2026-12-13), offered since v0.13.0 (piece `dial lens`); `tools/m8_lenstest.py`
    fails on any other call or write.
  - Built-in curves (stage 12, rolled back): a build may change the LUTS lump only inside GAMMA's 15 curves
    (file span from `gamma_curves_span`), never its header/colour data, size, the LUTS directory or
    any other LUTS entry; curves rise from 0; generated bytes must match the frozen SHA-256.
- Firmware is Leica's copyright: keep private; never publish .upd files or push them to a public remote.
- Python deps: `python3 -m venv work/venv && work/venv/bin/pip install -r requirements.txt`.
- New code: assemble with Apple clang `--target=armv5te-none-eabi -march=armv5te -marm`, write it in
  assembly, freeze the resulting bytes in the patch script, verify by Capstone disassembly at the real
  address + emulator. ARMv5 rotates unaligned LDR (Unicorn doesn't model this; the harness fails any
  misaligned access instead).
