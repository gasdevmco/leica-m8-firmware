# Leica M8 firmware — findings

Everything below was found by static analysis of the stock update files. Hardware results
are marked **[tested]**.

## Hardware results

- **2026-11-06 [tested]** `m8patch.py --info --dial-ev` = `dng --meta --info --dial-ev`
  (`4382b20c1e36e8c1b0fba0a4871e4391154b789f584f23785924690adc86bbe7`) flashed on the author's M8
  (was `4359b04b…`). This is the first exact-tested build of the simplified set: 1 base + `--info` / `--dial-ev`.
  - L1032101–02 (ISO 320): AsShotNeutral and 18/18 MakerNote tags == the JPG; 35 IFD0 tags; image
    data normal.
  - Owner report: INFO Camera stats and the dial work as expected.
- **2026-11-05/06 [tested]** `dng --meta --profiles --dial-ev` (`4359b04b…`): per-shot white balance +
  MakerNote, auto / Tungsten / long exposure with .BIA (details: "`--meta` with the fetch").
- **2026-11-04 [independent camera test]** Option 2 `dng` build
  (`55264b11f86dd66e61f1412c5c341afdaa8553ce0d10ade270e52de1f24c944c`) flashed
  successfully on another M8. `JPG fine+RAW` appeared in SET → Compression and persisted
  after a power cycle. A JPG+raw capture produced a 21,049,052-byte DNG copy with 35 IFD0
  tags; LibRaw decoded it at 3976 × 2646, and its date, ISO and exposure matched the JPG.
- **2026-11-04 [independent camera test]** Option 2 `dng --dial-ev` build
  (`31c1ac63b7aa332dcad0c430f3f575a3b8bf717327f156ad8ca135fb9ec2b074`) flashed
  successfully on another M8. The rear-dial exposure compensation worked. Three JPG+RAW
  pairs at −2, 0 and +2 EV were saved. Each `.RAW` decoded as a 3976 × 2646 DNG with 35
  IFD0 tags; capture date, ISO, exposure time and exposure bias matched its JPG.
- **2026-10-19 [tested]** Patched 2.014 (`f6589c41…`) flashed on the author's M8 (was stock 2.014).
  Update ran normally (progress bar paused around 60%, then completed) and asked for a restart.
  Camera boots normally; SET → Compression lists JPG fine+RAW; selection survives power-off
  and sleep/wake; RAW + JPG files are written and convert with m8raw2dng2.
- **2026-10-20 [tested]** **Stage 4 (`3b451b4d…`) flashed: the camera writes a 14-bit DNG.**
  Update and boot normal. `fromcameraimports/L1031916.RAW` (JPG fine+RAW): header `4949 2a00 cc0f
  4101`; m8_wrapdng.check passes (35 tags); the 902-byte template arrived intact; LibRaw decodes it
  (RGGB, white 16383, black 92); bottom image rows clean (no cache artefact). Per-shot slots vs the
  JPG: ExposureTime 2777/1000000, ExposureProgram 3, ISO 160, ShutterSpeedValue, ExposureBias,
  MaxAperture, FocalLength **all match → those S offsets are confirmed**. **Date wrong**:
  `:10:21 08:58:15` + 4 stray bytes — the date string is at **job+0x20 (S+0x1C)**, not S+0x20.
  Fixed in m8_wrapdng.SHOT_FIELDS (3 bytes of the slot table). DNG-mode (L1031918) and JPG files
  normal.
  **Lightroom opened the camera-written file** (copy named L1031916.DNG). Burst test on stage 4 not
  done yet. Corrected builds: stage 4 `59aff4a3…`, stage 5 `d9a94feb…` (differ from the flashed
  stage 4 only in the three date-slot source bytes 0x24 → 0x20 at 0x28C9A/0x28CBA/0x28CC2).
- **2026-10-21 [tested]** **Stage 4 with BlackLevel per ISO (`55264b11…`) flashed — current build.**
  ISO series L1031949–53: BlackLevel 92/184/368/736/1472 as intended, all files valid (35 tags);
  Lightroom: blacks correct at every ISO (previously lifted/washed out at high ISO). White balance
  still opens at the fixed daylight value (known, parked).
- **2026-10-20 [tested]** **Stage 5 playback problem → back to stage 4.** In-camera review of a
  camera-written stage-5 pair (JPG + our `.DNG`) shows the DNG's filename in the centre and does not
  navigate to the JPG — unlike the earlier test with Mac-copied files. Our DNG has no embedded
  preview. Decision: run stage 4 (`59aff4a3…`, date-fixed; same content, `.RAW` name). **Lightroom
  opens the `.RAW` file directly** (no rename needed). Recovery check on `59aff4a3` repeated: pass.
- **2026-10-20 [tested]** **Stage 5 (`d9a94feb…`) flashed — goal reached.** JPG fine+RAW writes
  `L1031919.JPG` + `L1031919.DNG` (21,049,052 bytes, 14-bit). Structure check passes (35 tags),
  LibRaw decodes it, every per-shot slot equals the JPG's EXIF **including the date** (2026:10:20
  21:13:45; date fix confirmed), ExposureTime 1333/1000000, ISO 160. **Lightroom imports it
  directly.** DNG-mode (L1031921) and JPG-only (L1031920) frames normal. Not yet checked: on-camera
  playback/delete of a stage-5 pair, burst, long exposure (.BIA).
- **2026-10-20 [tested]** Continuous-shooting test in JPG fine+RAW until the buffer filled
  (scratch card, on the stage-1 build): passed. Burst files not kept.
- **2026-10-20 [tested]** Rollback drill, first half: from the patched 2.014 build, flashing stock
  `firmware/stock/m8-2_014.upd` worked without issue; reflashing patched `f6589c41…` also worked,
  RAW setting back and working. **Round trip complete.**
- **2026-10-20 [tested]** Stage-1 canary build (`3f84b34a…`) flashed; updated and booted normally.
  Files in `fromcameraimports/`: L1031903 JPG fine+RAW pair, L1031904 DNG mode, L1031905 JPG fine.
  RAW header `ffff 0c00 3600 a500` — u16[3] = 0xA5 is the only header change vs stock, exactly as
  emulated; size 21,049,052, pixels 122–16383. RAW converts with m8_wrapdng.py and m8raw2dng2
  (both decode in LibRaw); DNG-mode and JPG files normal. **The camera runs our header code: we
  control the RAW file contents.** Camera clock reads 2026-10-21 08:17 (a day ahead of the Mac).

## Stock files

| File | Version | Build date | SHA-256 |
|---|---|---|---|
| `firmware/stock/m8-2_014.upd` | 2.014 | 30 May 2011 | `99f5254847a92c68086f37b1a4140c359379801b479df12052136abb73f09ed0` |
| `firmware/stock/m8-2_024.upd` | 2.024 | 23 Jul 2014 | `95dbb319ba6b2d675437853402a8bbabe8e96796b74a52ed325fa5c8b3f68acb` |

2.014 came from TousLesDrivers (a mirror). It was checked against 2.024: same container
layout and rules, byte-identical FPGA, M16C, FSL, fonts, frame-line images and
translations. Of the 859 KB PXA image only 531 bytes differ: build dates, version
strings, lens identification and aperture records, and one ~400-byte code change at 0xAE8BC.
Re-checked 2026-10-27, lump by lump: BF replaced (134,522 → 128,348 bytes); LUTS: GAMMA, GAIN,
LEICA, BLEMISH, WREF identical, OBJ (lens table) 2 bytes, VERSION string; everything else
identical. So the JPG tone curves are the same in both versions.

## Update file format (`.upd`)

- A Doom-style **PWAD** container: `"PWAD"`, lump count, directory offset; 16-byte directory
  entries (offset, size, 8-byte name). Names may carry junk after the NUL.
- Unencrypted and uncompressed. **No checksum over the file**; it ends exactly at the last lump.
- Lumps: `RULES` (XML board-ID rules), `LUTS` (nested PWAD: GAMMA, GAIN, LEICA, BLEMISH,
  WREF, OBJ = lens table, VERSION), `PXA` (main ARM code), `BF` (Blackfin DSP),
  `GUI` (nested: TRANS, IMAGES = JPEG frame lines, FONT1, FONT2), `M16C` (body controller,
  S-records), `FPGA` (Xilinx), `FSL` (first-stage loader).
- Not in the file: **RedBoot** (main bootloader), per-camera calibration (CCD calib,
  TWOCHAN, AWB, WREF, BLEMISH, CCDSNR stored in flash with their own CRC32), user settings.

## Updater behaviour (PXA)

- Scans the SD card for `M8.UPD` or `M8-x_yyy.UPD`; if several, picks the highest number.
- Reads the version string from the file's PXA lump; only rejects 0.0.
- **No comparison with the installed version** — same-version reinstall and downgrades are allowed
  (matches owner reports of 2.024 → 2.014 downgrades).
- Gates: RULES board IDs (ccd 0, ccdboard 0–2, ctrlboard 0, m16c 0), battery level, user confirmation.
- The SD updater lives in the PXA app → **a PXA that crashes early in boot blocks SD recovery**
  (RedBoot serial / Leica service would then be needed). Never touch boot/update paths.

## PXA image layout

- Intel XScale (ARMv5TE), ARM mode, load base **0x20000**, image ends at **0xF1BB0**.
- `.bss` (zeroed) starts at exactly 0xF1BB0 and runs to 0x1837E0; stacks at 0xF1C30–0xF2CB0.
  → **The image cannot grow.** New code must go into existing space (e.g. unused debug commands).
- eCos + RedBoot FIS flash filesystem ("fisfs"). Lots of debug strings and a debug shell.
- Settings: profile records of 0x50 bytes; field base +0x1C; **compression at +0x2C (u16)**.
  Values: 0 DNG, 1 JPG fine, 2 JPG basic, 3 DNG+JPG fine, 4 DNG+JPG basic, **5 JPG fine+RAW**.
  Name table at 0xEF5A8.
- Settings are saved to EEPROM as one 0x400-byte block with a checksum (writer 0x2105C,
  reader in 0x2184C); no per-field filtering.

## Service mode ("button dance")

- Service flag = RAM word at `[[0xD4220]] + 0x254A0` whose low 24 bits equal **0x010304**,
  built byte by byte by the key handler at 0x44C68 / 0x44E34; cleared by 0x40410 on a wrong key.
- Gate function **0x403F0** returns 0 when service mode is active. Its only callers:
  timing log (0x3D564), the dance handlers (0x44C84, 0x44EB8, 0x44F50, 0x44F60),
  SET-menu loader (0x4EEC8, 0x4F0C0). **Capture/save code never checks it.**
- `+0x2548F` byte = "debug menu open" (blocks normal key handling); unrelated to capture. (Was noted
  as +0x2558F until 2026-10-23: a typo; 0x44F7C-0x44F88 and camInfoMenu 0x654E4 use 0x25400 + 0x8F.)

## Why RAW resets

1. **Boot/wake** — settings loader (0x2184C, after "Could not load Settings from eeprom"):
   `if compression == 5 → set 1` at 0x21914–0x21978. No service check. *This is the observed reset.*
2. **SET menu load** (0x4ED94): entry count = 5 normally, 6 in service mode (0x4EED4);
   case 5 without service mode writes 1 back to the profile (0x4F0C8 → 0x4F104).
- Menu save routine (0x4E4D4): selecting entry 5 writes 5 (0x4E8C0), no service check.

## Persistent-RAW patch (`tools/m8_rawpatch.py`) — 2.014 build [tested]

Identical code at identical addresses in 2.014 and 2.024 (file offsets differ by 4).

| | Address | Stock | Patched | Effect |
|---|---|---|---|---|
| P1 | 0x2191C | `0800000a` beq | `0000a0e1` nop | boot no longer resets RAW |
| P2 | 0x4F0C8 | `beffff0a` beq | `beffffea` b | SET menu no longer resets RAW |
| P3 | 0x4EED4 | `0530a013` movne #5 | `0630a013` movne #6 | RAW always listed (no dance) |

`--no-menu` applies P1+P2 only. Output differs from stock in exactly 5 bytes of the PXA lump.

| Patched file | SHA-256 |
|---|---|
| `firmware/patched/m8-2_014.upd` | `f6589c41a583d1a44fbce77c4acda707640d255acec97a0d2e1ac829c2e70396` |
| `firmware/patched/m8-2_024.upd` | `6c411873891a965d03ad83f1bcb9b2030329595a4d00848cf369eaec45a9c94e` (historical; never camera-tested) |

**2026-10-21: 2.024 is no longer supported.** It was never tested on a camera, so the user script
(`m8patch.py`) and `tools/m8_rawpatch.py` accept only the stock 2.014 file. The 2.024 notes in this
file are research (version comparison, known issue), not a statement of support.

Test plan: full battery, card formatted in camera, only the patched file on it. Select
JPG fine+RAW, shoot, power-cycle, confirm SET still shows it, convert with m8raw2dng2.
Once, on a scratch card, test continuous shooting until the buffer fills. Rollback = flash stock.

## Emulator test (`tools/m8_emutest.py`) — 2026-10-19

Unicorn harness that runs the real settings loader (0x21848) and SET-menu loader (0x4ED94)
from the PXA lump of stock, patched and an in-memory `--no-menu` build of 2.014. Only the
listed firmware functions execute (defaults 0x20F9C/0x21724–0x21848, crc32 0xBD0B4, gate
0x403F0, the two loaders); EEPROM read, printf, 0x4568C, OS calls 0xB485C/0xB48A0/0xB48BC,
menu items 0x9AF4C/0x9AF84 and two menu vtable calls (+0x1C, +0x48) are stubs; any other
call fails the run. EEPROM blocks are built with the firmware's own defaults and crc32.
Result: **126 passed, 0 failed**. Swapping stock/patched makes 24 checks fail (sanity check).

- Loader: stock turns compression 5 → 1 (store at 0x21978 executes); patched and no-menu keep 5.
  Values 0–4 unchanged in all builds. Stock vs patched settings block differs only in the
  compression byte, with identical call traces (no extra EEPROM writes).
- Bad CRC or failed read → factory defaults (profile 0, JPG fine) in all builds;
  read failure prints "Could not load Settings from eeprom".
- Menu (entries, selected, profile compression after), compression 5:
  stock (5, 1, 1) / service (6, 5, 5); patched (6, 5, 5) either way; no-menu (5, 5, 5) / service (6, 5, 5).
- Settings block layout: u16 [0] = profile index, u16 [2] = override index (0xFFFF = use [0]),
  +8 version (0xC), +0xC crc32 (init 0, no final xor, computed with the field zeroed),
  +0x10 size (0x1FC), six 0x50-byte profiles at +0x1C. Factory default: [0]=0, [2]=0xFFFF.
- **Profile 0 is rebuilt from defaults (0x20F9C at 0x21898) on every boot, patched or not**,
  so RAW (and every other setting) only persists in profiles 1–5. The test camera keeps RAW,
  so it is presumably not on profile 0; which menu profile maps to index 0 is not yet known.

CPU model: PXA270 (`ctl_set_cpu_model`, MIDR 0x69054110, Intel XScale). Unicorn/QEMU does
**not** model ARMv5 rotated unaligned LDR (default and PXA270 both return v7-style results), so the
harness fails any misaligned 2/4/8-byte access instead (stricter than hardware; verified it fires).
Stock code paths: 126/126 pass, no misaligned accesses.

Run: `work/venv/bin/python tools/m8_emutest.py [-v]` (venv: `python3 -m venv work/venv &&
work/venv/bin/pip install unicorn capstone`). The same harness is the base for testing DNG code.

## Image save path (static analysis, 2026-10-19) — DNG work Phase 1, in progress

- **0x3CA5C = store routine for every image file** (only reference: pointer at 0xEF110).
  r7 = capture context, job struct = `[ctx+0x4634]`. File type chosen from job flags:
  `+0x21A` byte → "BIA", `+0x150`==1 → "DNG" (type 2), `+0x14C`==1 → "JPG" (type 1),
  `+0x154`==1 → "RAW" (type 0); type stored at `ctx+0x4638`. Extension strings: "RAW" = 0xD6590
  (tail of `\DCIM\100LEICA\L1000001.RAW`), "BIA" 0xD7CD8, "DNG" 0xD6570, "JPG" 0xD6638.
  0x8817C builds the file name; 0x90F9C(out, type, size) **returns the image geometry** for the
  type (8 bytes from a cached table; RAW = 3976 samples × 2647 rows → header u16 14/15, 10/11) —
  corrected 2026-10-20, it does not create the file. The file is opened via the vtable call at
  0x3CC20 (`[ctx+0x4210]` +8), returning 0 on success. Size args from job: RAW +0x16C, DNG +0x164,
  JPG +0x168. 0xCACB0 = unsigned modulo (ring wrap).
- **The 108-byte RAW header is written by PXA CPU code**, 0x3CE48–0x3CF0C, into the output ring
  buffer: u16 [0]=0xFFFF (`mvn r0,#0` at 0x3CE80 / `strh` 0x3CE94), [1]=0x0C (0x3CE9C), [2]=0x36
  (0x3CE98), [3]=7 (0x3CEA0), [10]/[11] and [14]/[15] from ctx+0x422C / 0x4228 bytes, [16..18] from
  job+0x210, bytes 0x2C–0x6B = 64-byte memcpy from `[job]+0xE8`; then commit(0x6C). Matches the sample
  (65535, 12, 54, 7, …, 87, 10, …, 136, 15, 1). → **Step-1 canary site** (change one immediate).
- **Output ring buffer** at ctx+0x46C8: 0x3C4AC = get write pointer + contiguous free space;
  0x3C500 = commit n bytes (handles wrap, signals event via 0xB49A0). Producers: 0x3CA5C (header),
  0x3C5A8, 0x3C6B4, 0x3C800 (not yet read — likely the pixel-chunk commits; find the last chunk /
  trailing row here). A separate task drains the buffer to the card.
- **Pixels: FPGA → SDRAM by PXA DMA.** 0x3BFBC builds two descriptor chains (double buffered):
  source 0x08000000 (chip select — FPGA sensor interface), target 0xA26F44E0+ in 0x1FE0-byte
  blocks (DCMD 0xE0031FE0); 0x3C1E0 starts DMA channel 1 (DCSR1 RUN). Data passes through RAM the
  CPU can access, but the file is **streamed**, not held whole.
- Implications for the DNG plan:
  - Header bytes 0–7 → TIFF header: changing immediates alone is not enough (0x4949, 0x2EDC,
    0x0141 are not ARM immediates); the header block's zero stores could be repacked in place to
    make room (no reclaimed space needed). To verify.
  - **IFD placement idea:** the trailing stride row (last 7,952 bytes, ignored junk) could hold the
    ~750-byte IFD template → file size unchanged, no change to file opening (0x3CC20) or job
    size fields. Needs a hook where the last chunk is committed (0x3C5A8/0x3C6B4/0x3C800).
- Header fields decoded: u16 [10]/[11] = bytes of `ctx+0x422C` = **2647 rows**; [14]/[15] = bytes
  of `ctx+0x4228` = **3976 samples/row** (row bytes after `<<1` at 0x3CF18). The "trailing row" is
  sensor row 2647, delivered in the last DMA block (blocks of 16 rows; 166 blocks, last = 7 rows).
- **0x3C904 = DMA block-complete handler** (pointer at 0xEF100): re-arms DMA ch.1 for the next
  block (0x3C1E0) unless last, then dispatches on type `ctx+0x4638`: 0 → **0x3C5A4 RAW producer**
  (also .BIA — same type 0), 1 → 0x3C7FC (JPG, calls encoder 0x74724), 2 → 0x3C6B0 (8-bit DNG,
  calls 0x76A3C companding); then block index `ctx+0x4220` += 1; after the last block it finishes
  the file (0x716F8, vtable +0x18, 0x90F2C).
- **0x3C5A4 RAW producer**: per block, memcpy from DMA buffer (0x26F44E0 + parity × 0x3E080)
  into the ring (in pieces limited by free space), commit, kick writer (vtable +0x10). Normal
  block size `ctx+0x4218`; **last block (idx == `ctx+0x421C`−1) takes a separate branch
  0x3C688–0x3C6A8** computing size = (rows − idx×16) × row bytes, then `b 0x3C5EC`.
  → **Hook site for the IFD: 0x3C6A8** (runs once per RAW/BIA file, block DMA already complete):
  copy template to source + (size − row bytes), i.e. the start of the trailing row, then continue.
  Gate out .BIA via job flag +0x21A.
- File extension: "RAW" at 0xD6590 is shared with the debug path string; changing it to "DNG" is a
  3-byte data change. In JPG fine+RAW mode this gives JPG+DNG pairs like the stock DNG+JPG mode;
  camera playback/card-scan behaviour with our DNG layout is untested (harness test first).
- Open: the card-writer task; header rewrite at 0x3CE48 to fit the TIFF
  header (repack zero stores).

## Emulated save path (`tools/m8_savetest.py`) — 2026-10-20

- **Entry points** (event table 0xEEF40–0xEF0E8 style, 16-byte entries): event 0x2AFB → **0x3CA58**
  store routine, 0x2AFA → **0x3C900** DMA block-complete handler, 0x2AF8 → 0x3D360 writer open.
  The real entries are the `mov ip, sp` one word before the addresses listed above (0x3CA5C,
  0x3C904); the RAW producer's entry is 0x3C5A4 as listed. Store routine args: (ctx, msg) with
  msg+8 = job, msg+0xC = writer object (→ ctx+0x4210). Block handler args: (ctx, status) and it
  acts only if `[status+8]` has DCSR ENDINTR (bit 2).
- **Ring buffer** struct at ctx+0x46C8: +0 base, +4 raw size, +8 size, +0xC margin, +0x10 write,
  +0x14 read, +0x18 count, +0x1C total committed, +0x20 eCos flag (bit 0 = space), +0x28 mutex.
  Set up by 0x3C454(ring, base, raw, align, margin) via ctx vtable +0x3C = 0x3D2A0: **base
  0x2841D00, 8 MB, align 0x200, margin 0x40000 → size 0x7C0000** (256 KB overflow slack after it;
  commit 0x3C500 copies a write that runs past `size` back to the start). Commit clears flag bit 0
  when count ≥ size − margin; get-space 0x3C4AC waits on bit 0 (0xB48C4, OR mode).
  Consumer: 0x3D00C (readable contiguous bytes), 0x3D050 (consume; sets bit 0 once free ≥ margin),
  writer drain 0x3D714(W, mode): mode 0 whole 0x20C000 units, mode 1 whole 0x2000 units, else all;
  a wrapped tail is written whole; fwrite 0xA83D4. (A second set-up at 0x3DA00 has no references.)
- **DMA**: 0x3BFBC(ctx, row bytes, rows) → ctx+0x4218 block bytes (rows×16 = 127,232), +0x421C block
  count ⌈rows/16⌉ = 166, +0x4224 = 90 % of it; two chains of 16-byte descriptors at ctx+0x4230 /
  +0x4430 (16 descriptors, 0x1FE0 bytes each except the last, which has ENDIRQEN and STOP), targets
  0xA26F44E0 / +0x3E080, then cache clean/invalidate (cp15 c7). Block handler re-arms DDADR1 with the
  other chain and starts it (0x3C1E0) **before** producing the current block (double buffering).
- **Harness**: the functions above + 0x8817C (string append, file name), memcpy, divide run as
  firmware; eCos mutex/flag calls, FPGA/GPIO/sensor calls (0x94E2C, 0x94E98, 0x90C40, 0x90F2C),
  0x98324, 0x716F8 and geometry 0x90F9C are stubs; the DMA controller and the card-writer task are
  Python models (writer mirrors 0x3D00C/0x3D050/0x3D714, four drain timings). Sensor stream = the
  sample file after its header. ~8 s per simulated shot (per-block escape check).
- **Result: stock and flashed builds reproduce `L1031902.RAW` and `L1031901.RAW` byte for byte**
  (all four drain timings; the "lazy" one fills the ring three times and blocks the producer), file
  name `…L1031902.RAW`, 166 DMA runs of 127,232 bytes, ring empty and end flag ctx+0x4630 set at the
  end, identical call traces. The header block 0x3CE48–0x3CF20 is reached only from 0x3CD58 (type 0
  = RAW and .BIA). Mutation check: changing the last-block row computation (0x3C6A0) makes the run
  fail. Run: `work/venv/bin/python tools/m8_savetest.py [--stage N] [--quick] [-v]`.

## Staged DNG builds (`tools/m8_dngpatch.py`)

> **2026-11-03: builds are now made from pieces by flags** (`m8_dngpatch.py … dng --profiles
> --dial-ev`, `BUILDS`, camera tests per piece in `TESTED_PIECES`); no new stage numbers. The stage
> numbers below remain as history: diagnostic builds (1, 2, 3, 5, 6, 7, 11, 12) under `--stage N`, and
> the regular builds' old numbers as aliases (4 = dng, 8 = dng --info, 10 = raw-menu --info, 13 = dng
> --profiles, 14 = raw-menu --profiles, 15–20 = the --dial-ev builds). All hashes are unchanged.

Each build = stock → P1–P3 (must equal flashed `f6589c41…`) → the stage's pieces; refused if any
byte differs from the flashed build outside the pieces' declared regions (header 0x3CE48–0x3CF20,
hook 0x3C6A8, ldimg 0x28AB0–0x29104, ext literal 0x3CFF8) or outside the PXA lump.

Pieces (sources in `tools/asm/`, bytes frozen with SHA-256 in the patch script; the test reassembles
and compares):
- **canary** 0x3CEA0 `mov r0,#7` → `#0xA5`.
- **tiff** 0x3CE48–0x3CEFC rewritten (`m8_header.s`, same 46 instructions): u16[0..3] = `4949 002A
  0FCC 0141` = "II", 42, IFD0 at **21,041,100 = 0x01410FCC**; all other header fields as stock. Room
  from loading job+0x210 bytes with three `ldrb` instead of ldr + shifts + masks. No hook needed.
  (A first version had 0x0ECC — a hex slip; the save-path test caught it against m8_wrapdng.BASE.)
- **ldimg** 0x28AB0: stub `mov r0,#0; bx lr`; 0x28AB8 `dng_hook` (`m8_dnghook.s`, 476 bytes incl.
  literals), then tables (mode word, template length, 10 slots {template offset, job offset, length},
  902-byte template from `m8_wrapdng.build_template`), rest of the region `udf` (0xE7F000F0).
  dng_hook: skips .BIA (job+0x21A), any geometry other than 7952 bytes × 2647 rows, and any
  destination outside the DMA buffer; dest = trailing row of the last block's buffer; mode 1 dumps
  "M8DUMP01", ctx+0x4210..0x4240, hook inputs, job+0..0x280, settings block 0x200 into the trailing
  row; mode 2 copies the template and fills the slots from S (job+4); then cleans + invalidates the
  D-cache lines of dest..dest+0x800 and drains the write buffer. All stores go through one copy loop
  that writes nothing unless the range lies in the trailing row and the DMA buffer. Calls no firmware
  function. Returns with `sub pc, lr, #0xC0` (→ 0x3C5EC), so it is position independent.
- **hook** 0x3C6A8 `b 0x3C5EC` → `bl 0x28AB8` (`02b1ffeb`). lr is dead there (the producer saved it).
- **ext** literal 0x3CFF8 0xD6590 ("RAW") → 0xD6570 ("DNG", used by DNG mode). Its only reader is
  0x3CCE0. Not the string itself: **"RAW" at 0xD6590 is referenced from 7 places** (0x38B30,
  0x38C34, 0x38DA8, 0x38F34, 0x3CFF8, 0x699C0, 0x6B028).

| Stage | Change | File | SHA-256 | Status |
|---|---|---|---|---|
| 1 | canary (file bytes 6–7 `07 00` → `a5 00`) | `firmware/patched/m8-2_014-stage1.upd` | `3f84b34a225aeebe3f5f18cb658d4b14028d49d98e1fd1d1366ccf25a5830e66` | emulator pass; **flashed, camera-tested 2026-10-20** |
| 2 | canary, ldimg (hook off: idle test) | `…-stage2.upd` | `ff6b3f63a0f2a8c7a6231cc98e53c6b977c63734a2ef16ea4a8e30a56d8d45e9` | emulator 145/0; not flashed |
| 3 | canary, ldimg mode 1 (dump), hook | `…-stage3.upd` | `77e35e778e5b945bc5f119ab399803b40eb5628a6b27f352717ea07059e4d2ca` | emulator 145/0; not flashed |
| 4 | tiff, ldimg, hook (DNG content, named .RAW) | `…-stage4.upd` | `55264b11f86dd66e61f1412c5c341afdaa8553ce0d10ade270e52de1f24c944c` | emulator 150/0 (BlackLevel per ISO); **flashed, camera-tested 2026-10-21 — current build**. Previous: `59aff4a3…` (BlackLevel 92 at all ISOs) flashed and camera-tested 2026-10-20; first version `3b451b4d…` (date slot wrong) |
| 5 | tiff, ldimg, hook, ext (named .DNG) | `…-stage5.upd` | `00ed8542ed2949d873d5c084024c5e5fe4a522a01a3d878462763c6f30fc53ce` | emulator 150/0; not flashed (previous `d9a94feb…` flashed 2026-10-20, rolled back: in-camera review) |
| 10 | Option 1 (RAW patch, no DNG) + stats, stats key (`m8patch.py raw-menu --info`) | `…-stage10.upd` | `fa4ae63a22e2df9749e989ccc570808ac24dabe1a3992593c4c37d27ad6c1c43` | m8_infotest 50/0 (INFO bytes identical to stage 8; differs from the RAW-patch build only in memtest12 + infokey), m8_inforender 7/0, m8_savetest 39/0; **flashed, camera-tested 2026-10-23**: JPG fine+RAW persists, RAW files as Option 1, INFO → Camera stats, INFO/SET close |
| 8 | stage 4 + stats, stats key (INFO → Camera stats) | `…-stage8.upd` | `32e6854ec0bc451667ef4f8f6b40dfb4c8af406a43db84e94b90abeb380408f8` | m8_infotest 38/0, m8_inforender 7/0, m8_savetest 49/0; **flashed, camera-tested 2026-10-23 — current build on the author's camera**. See "GUI" |
| 7 | stage 4 + screens, screens key (INFO → Last shot → Camera stats) | `…-stage7.upd` | `c88e77c0fc57d98f022c81fdad8e73d23430b591d344c223b84ac6364d61dae4` | m8_infotest 26/0, m8_inforender 13/0, m8_savetest 49/0; **flashed 2026-10-23**: screens work, but the histogram kept showing the first shot after later shots → replaced by stage 8. See "GUI" |
| 6 | stage 4 + info, info key (INFO → Body Debug Data) | `…-stage6.upd` | `f8e8138d9b05cc546d76f7d1a2f5a7c6c7d223e9f798032155bb4c2fb656b07c` | m8_infotest 14/0, m8_savetest 49/0; **flashed, camera-tested 2026-10-23**: INFO opens Body Debug Data, SET closes it, INFO again does not (as in service mode). See "GUI" |

Stage 1 emulator result: the file differs from the camera sample only at byte 6; same call trace,
same header-block write addresses and DMA/ring bookkeeping as the flashed build; .BIA files get the
same canary (same type-0 header code); settings loader and SET menu identical to the flashed build.
m8raw2dng2 skips the 54 header samples (`data[header:...]`), so it still converts stage-1 RAWs.

Stages 2–5 emulator result (2026-10-20, `m8_savetest.py`): every file equals an independently
computed expectation (canary byte / dump contents / `m8_wrapdng.wrap()` output) under all four writer
timings and both samples; the new code runs exactly once per file (never in stages 1–2), and writes
only the trailing row and its own stack; same call trace, header-block write addresses and DMA/ring
bookkeeping as the flashed build; .BIA: hook entered, writes nothing (stack only), header as the
stage's header code; guards tested by calling dng_hook directly (.BIA flag, row bytes 7950, rows 2646,
destination below/above the buffer → no writes; registers r4–r11, sp preserved); settings loader and
SET menu identical; only references into the new code: the debug initializer's pointer (0x2DD48) and,
from stage 3, the hook. **The emulated stage-4 file is byte-identical to
`sampleraws/L1031902.DNG`**, the desktop-prototype DNG Lightroom opened (14-bit, shutter, ISO), and
decodes in LibRaw. Not modelled: the D-cache (the clean/invalidate ops execute but have no effect in
the emulator) and the slot offsets in S (the emulator puts values where the table expects them;
stage 3 checks the real offsets on the camera).

## Reclaimable space: debug-shell commands (2026-10-19, `tools/m8_reclaim.py`)

- Two command sets. Core shell (help, msg, ping, mi, ti, si, delay, reset, rbm/rwm/rqm, wbm/wwm/wqm):
  built at 0x8AA4C — keep (tiny; peek/poke may be useful). Application commands: 94 entries
  (92 handlers) built by the **C++ static initializer 0x2C9F4(1, 0xFFFF)** into 32-byte RAM
  entries: +0 name, +8 usage, +0xC description, +0x10/+0x14 (arg counts?), **+0x18 handler**.
  The tool extracts them by emulating the initializer (completes cleanly with only 0xB48A0 stubbed).
- Entrance rule: the initializer runs at boot, so **never patch the registration**. Instead keep
  the handler's first instructions as a stub that returns, and reuse the rest of its body.
- Reachability scan per handler range (start .. min(next prologue, next handler)): branches,
  data words, literal-pool reads and pc-relative adds from outside. Update/flash/power/EEPROM/
  RTC/mount commands are excluded (NEVER) whatever their counts.
- **Best candidates (0 other refs; name string referenced only by the initializer):**
  `ldimg` 0x28AB0, 1,620 bytes ("load image from DSP" — the debug RAW/DNG loader);
  `bf_memtest1` 0x2ABD0, 960 bytes; `writejpgipp` 0x26D98, 760 bytes. `ldimg` alone covers the
  ~750-byte template + ~160-byte routine.
- **Ghidra second opinion (12.1.4, headless, 2026-10-19): agrees.** Raw import at 0x20000,
  ARM:LE:32:v5t, aggressive instruction finder; 2,474 functions; code region 93.4% instructions,
  4.5% data, 2.0% (14.8 KB) undefined. References into each candidate from outside: exactly 2, both
  the initializer storing the handler pointer into its entry (`str ip,[fp,#-0x30]` + `stm ip,{r0-r3}`
  at 0x2DFE8/0x2DFFC ldimg, 0x2CD14/0x2CD34 bf_memtest1, 0x2D148/0x2D160 writejpgipp). Ghidra's
  function body for ldimg: 0x28AB0–0x29073 (+ literal pool to 0x29104, as in m8_reclaim).
  Combined coverage: m8_reclaim scans every word raw (cannot miss a direct branch/pointer even in
  undecoded bytes); Ghidra adds register data-flow. Residual gap: addresses computed arithmetically
  — covered by the on-camera idle test.
- Still to do before use: on-camera idle test (region filled, hook off) before enabling.

## Boot order: SD update check vs settings load (2026-10-19, static)

- `.upd` scanner: **0x23100** (looks for "M8.UPD" 0xD46C0 / "M8-%d_%d.UPD" 0xD46C8). Called from
  0x23320 (← update GUI flow 0x60090 via 0xED08C, "Update failed!", "Could not open Update File!"),
  0x297D0 (`updatesd` debug cmd), 0x37BAC (card check, ← 0x37E20), 0x5F9E0 (via 0xED084).
- Startup function **0x35C68** (via 0xEBBE0) reads GPLR2 (0x40E00008) bit 31 = GPIO95 into
  `[ctx+0x17E54]`. **GPIO95 = 0** → 0x35E20: card check 0x37E20 (→ scanner) *before* the normal init
  at 0x35CA4; **GPIO95 = 1** → normal init directly. Normal init loads settings (0x21848 at 0x35DA8).
  GPIO95's meaning is unknown.
- The update itself (confirmation dialog, flashing in 0x60090) runs in the GUI state machine, i.e.
  after startup incl. settings load → the updater is *not* independent of stored settings.
- Settings written to EEPROM (writer 0x2105C) only from: 0x364D4 (event table 0xEF028),
  0x36B20 (0xEF068) and the `settingsback` debug command (0x25F08).
- Main camera task event table (0xEEF40–0xEF0E8): 16-byte entries {0, event id, handler, 0}.
  **Event 0x190 → 0x36B1C (saves settings) = power-state change broadcast**: sent by 0x2407C(state)
  to three tasks (0x369B0, 0x87520, 0x456C8); power states from the `power` debug command
  (0x28530 → 0x3DE0C): 0 = on, 1 = standby, 2 = off. Broadcaster callers are power-task handlers
  (table 0xEEC4C–0xEECBC: events 0x2AFF → 0x245B4, 0x2B00 → 0x24754, …).
  **Event 0x28AB → 0x364D0 (card check 0x37E20, then saves settings) = GPIO95 changed**: posted by
  the GPIO interrupt callback 0x31C68 (registered via 0x8D128 with vector 0x7F = 32 + 95; same
  scheme gives GPIOs 83, 53, 11 for the other callbacks) with the new level, and once at boot when
  GPIO95 = 0. 0x304F4 polls GPIO95 with a timer (debounce).
- **GPIO95 is most likely the SD card-detect switch, active low (0 = card inserted)** (debounced,
  card check on change, boot-time card/.upd scan when 0). Inferred from code, not hardware-tested.
- So settings are saved to EEPROM on: power off / standby / on transitions, card insert/remove,
  after a boot with a card inserted, and the `settingsback` debug command. A battery pull saves nothing.
  → Operating rule after any anomaly: pull the battery first (not the power switch, not the card).
- Consequence for DNG code: settings block 0x14C910 (main RAM) vs image DMA buffer 0x026F44E0+;
  new code's writes are range-checked to the DMA buffer, so it cannot reach settings. A crash/freeze
  → battery pull runs no settings-save handler.

## Per-shot metadata (static, 2026-10-19)

- **EXIF writers** (C++ class, vtable ~0xED8E8–0xED930; tag helper 0x76218(obj, tag, type, count,
  value), rational/8-byte append 0x76334, blob append 0x76384, ASCII 0x77D2C):
  0x77EF8 = the camera's own DNG IFD0 writer (NewSubFileType … ExifIFD, DateTimeOriginal,
  FocalPlane*, TIFF/EP, DNGVersion — matches a camera DNG exactly); 0x77E2C = ExifVersion +
  DateTimeDigitized; **0x6C630 = EXIF sub-IFD writer**: ExposureTime, ExposureProgram, ISO,
  ShutterSpeedValue, ExposureBias, MaxAperture, Metering, LightSource, Flash, FocalLength, **Leica
  MakerNote** (220 bytes, "LEICA" header 0xE1080, Leica tags 0x302–0x340), FileSource, SceneType,
  WhiteBalance, DigitalZoom, FocalLength35, SceneCapture, ImageUniqueID.
  Readers (playback): 0x6CC64 (vtable A) and 0x6DDAC/0x6DB74 (vtable B) — they *get* tags into a
  playback object; not useful for writing. (2026-11-06: 0x6CBB4 / 0x6CC60 / 0x6CF64 are the DNG class's
  readers too, see "How PLAY reads a DNG".)
- **Metadata struct S** (writer takes it from `[writer+0xB0]`), values already EXIF-ready (the writer
  copies them straight into tags): +0x20 date "YYYY:MM:DD HH:MM:SS" (20 bytes) — **in the job copy
  the date is at job+0x20 = S+0x1C (camera-verified 2026-10-20); the other offsets below are
  camera-verified as listed**, +0x60 u16
  ExposureProgram, **+0x62 u16 ISO**, **+0x64 ExposureTime (num, den)**, +0x6C ShutterSpeedValue
  (srational, 16.16 APEX), +0x74–0x88 MakerNote values, +0x8C ExposureBias, +0x94 MaxAperture,
  +0xA8 FocalLength; also +0x10/+0x14 thumbnail 320×240, +0xB4 = 500 (BayerGreenSplit).
- Date: capture setup 0x33AB8 does time() 0xC0EB4 → localtime 0xC1590 (static tm 0x1827B4) →
  strftime 0xC05F4 into `[ctx+0x17E30] + 0x20`.
- **S lives inside the job struct at job+4**: job init 0x3AF88 calls defaults 0x6DF5C(job+4)
  (ISO 100, …). Per shot, **0x424AC copies the full metadata struct into the job (0x3B8EC) and then
  posts the job for storage**; callers 0x33640 / 0x35620 (capture flow).
- Timing: the camera's own DNG/JPG writers emit EXIF at the *start* of their files, so S is complete
  before storage begins; the DNG hook runs at the *end* of the RAW file → values are available.
  The store routine already holds the job (`[ctx+0x4634]`), so the hook reaches ISO at job+0x66,
  ExposureTime at job+0x68, date at job+0x24 etc. with plain loads.
- To verify with a RAW+JPG pair: one job per shot carries all file flags (RAW+JPG), so the RAW and
  JPG share S; compare the JPG's EXIF values with these offsets.
- **Sample pair `sampleraws/L1031902.RAW/.JPG`** (JPG fine+RAW, 2026-10-19 17:32:24): JPG EXIF =
  ExposureTime 1000/1000000, ExposureProgram 3, ISO 160, ShutterSpeedValue 655360/65536 (APEX 10.0,
  16.16), ExposureBias 0/65536, MaxAperture 0/65536, Metering 2, Flash 24, FocalLength 0/1000 (no
  lens data on this shot), WhiteBalance 0, PixelX/Y 3936×2624, ImageUniqueID …070C; MakerNote
  "LEICA\0\0\0" + 18 tags (0x300–0x340; 0x303 = body serial). JPG EXIF tag order differs
  from 0x6C630 (adds 0x9101, 0xA001, 0xA401, 0xA408–A; no FocalLength35) → the JPG uses its own
  writer, same value formats. RAW header identical to L1031901; bytes 0x2C–0x6B (from job+0xE8)
  are zero again.
- Offsets in S are not verifiable from files. Plan: **metadata-dump canary** — first hooked build
  copies ~256 bytes of job metadata into the junk trailing row; compare with the JPG on the desktop.

## Post-write checks on image files (static, 2026-10-19)

- **None.** CRC32 (0xBD0F4/0xBD15C) is used only by settings (0x21068, 0x21850), the .upd check
  (0x2387C), the `crcbb` debug command and 0xAFBB4 — not by the save path. No read-back/compare of
  RAW/JPG/DNG after saving. "Data verify failed after operation" (0xBD8D0) belongs to the flash
  driver's error table (updates). The SD filesystem (with `Journal.dat`) only reports driver errors
  (0xA4910: write/read error, disk full, EOF …); the DNG change keeps size and write path identical.
- Where the camera *does* read our file later: playback. As `.RAW` it is ignored (review shows the
  JPG). As `.DNG` the camera's DNG reader (0x6DDAC/0x6DB74) parses it and expects the camera's own
  layout (320×240 thumbnail as IFD0, PixelX/Y, LEICA MakerNote) → run that reader on our DNG in the
  emulator before changing the extension.
- Mitigation: we always write the JPG too. Playback very likely shows the JPG of a pair (stock
  DNG+JPG mode writes the same pairs; in RAW+JPG with B&W JPG the review is B&W). 0x46110 picks the
  display path per file by extension ("JPG" → 0x46198, "DNG" → 0x460C8); pair grouping in the file
  list not traced. The DNG reader still runs for a lone DNG (JPG deleted elsewhere) and maybe the
  info screen ("DNG + %s", 0x47574) — keep the emulator test before the rename.

## How PLAY reads a DNG (static, 2026-11-06, research for RAW-only)

Question: can PLAY show our 14-bit file (named `.DNG`) when no JPG is written?
- **Loader:** playback image task 0x46354 picks the path by extension (obj+0xA530):
  - "JPG" → 0x45FD0 → JPEG decoder 0x70764;
  - "DNG" → 0x46200: takes the shared file buffer (0x20F18, size 0x2100000), reads the **raw image** in
    row chunks (0x45E6C → TIFF class 0x7886C), calls a progress callback (ctx+0x4210), then 0x45DB8
    (develop/display, not traced yet).

  **So PLAY develops a DNG from its raw data. The 320×240 RGB image isn't what's displayed.**
- **TIFF reader class** (vtable 0xED9E4; open 0x77A84 reads the first 4 KB, parse 0x7796C). Any
  failure clears obj+0x266, and the file then shows by name only (stage 5).
  - **0x77020 header:** "II", 42; IFD0 offset → +0x58.
  - **0x77518 IFD0** must be an **8-bit RGB image**:
    - NewSubFileType (0xFE) present, ≤ 1;
    - width / height → +4 / +8 (no fixed size checked; +0xC = w·h·3);
    - BitsPerSample 8,8,8; Compression 1; Photometric 2 (RGB); SamplesPerPixel 3; PlanarConfig 1;
    - strips → +0x18 / +0x24 / +0x10 / +0x14.

    It also takes SubIFDs (0x14A) → +0x5C and ExifIFD (0x8769) → +0x60 (both required later), and
    DateTimeOriginal (20 bytes).
  - **0x76FAC:** parses the EXIF IFD (+0x60).
  - **0x77098 raw IFD (+0x5C, the SubIFD):**
    - width / height → +0x2C / +0x30; **BitsPerSample 8 or 16**; Compression 1; **Photometric 32803
      (CFA)**; SamplesPerPixel 1; PlanarConfig 1;
    - StripOffsets / RowsPerStrip / StripByteCounts: several strips OK;
    - LinearizationTable (0xC618) optional: if present, 256 SHORTs → +0x66 and the data is 8-bit;
      **if absent, the data must be 16-bit** (+0x50 = bytes per sample ≠ 1);
    - WhiteLevel (0xC61D) optional, must equal [0xE5990] = **16383**.

    **16-bit raw with no table is a supported format**, which is ours (BitsPerSample 16, WhiteLevel
    16383).
- **Our file fails only on the layout:** its IFD0 is the raw CFA image (no RGB IFD0, no SubIFD).
- **Users of the RGB image** (0x78BE8 reads descriptor +4): 0x4D9E0, 0x6A464, 0x6B320 (methods; probably
  the gallery / index view and info). Whether they need 320×240 isn't checked yet.
- **Open:**
  1. 0x45DB8: what develops the raw for display, and does it accept 3976 × 2646 (camera DNG
     3920 × 2638) and 14-bit values in 16-bit samples?
  2. The gallery / index view's use of the RGB image (size?).
  3. Read time: 21 MB instead of ~10 MB per picture.
- **Reader object = the DNG class** (constructor 0x6CB7C: base 0x76C20, vtable 0xED8FC). Its methods
  are **readers**, called by the parser after each IFD:
  - 0x6CBB4 (IFD0: AsShotNeutral → +0x12D0, Orientation);
  - 0x6CC60 (EXIF);
  - 0x6CF64 (raw IFD: CFAPattern 0x828E, count 4, required).

  Correction: earlier notes called 0x6CBB4 / 0x6CC60 the camera-DNG writers.
- **EXIF reader 0x6CC60 requires:**
  - ExposureProgram 0x8822 and ISO 0x8827 (SHORT);
  - ShutterSpeedValue 0x9201, ExposureBias 0x9204, FocalLength 0x920A;
  - **WhiteBalance 0xA403**.

  Optional: MakerNote 0x927C ("LEICA": it reads 0x302 and 0x304) and ImageUniqueID 0xA420 (33 bytes).
- **Emulator test (2026-11-06, scratch harness: the real reader code 0x6C000-0x6E000 and 0x76000-0x7A000;
  card open / read / seek / close stubbed with the Mac file):**

  | File | Result |
  |---|---|
  | camera DNG L1030602 (control) | **accepted**: RGB 320×240, raw 3920×2638, 8-bit with table, 165 strips |
  | our `--meta` file named .DNG | rejected (as stage 5 on the camera) |
  | **prototype** (below) | **accepted**: RGB 40×30, raw 3976×2646, 16-bit, no table, 1 strip |

  On the prototype, 0x78BC8 (read the whole raw) returns 21,040,992 bytes **identical to the sensor
  data**.
- **Prototype layout** (Mac, `work/play/L1031902.DNG`, same file size, all in the trailing row: 4,960
  of 7,952 bytes):
  - IFD0 = 40×30 RGB image + SubIFDs + ExifIFD + the DNG colour tags;
  - SubIFD = our raw tags;
  - EXIF + WhiteBalance 0;
  - MakerNote.

  LibRaw decodes it (WB, black, white as before) and macOS opens it.
- **Still open (camera only):**
  - whether the display develop (after 0x46200 / event 0x2718 → 0x43EF0) shows 3976 × 2646 14-bit
    data correctly;
  - what the gallery does with a 40×30 RGB image;
  - the read time per image (21 MB instead of ~10 MB).

### `dng --play` test build (2026-11-06, flashed, rejected → work in progress)

- Pieces (`m8_dngpatch.PLAY_PIECES`): tiff, **play** (ldimg tables, `m8_wrapdng.build_play_template`,
  `2c0032b2…`, 1360 bytes, 24 slots, no job dump, 32 bytes free), **play code** (`tools/asm/m8_dngplay.s`,
  696 bytes in writejpgipp), meta hook, meta fetch, **ext** (files named .DNG).
  - The play code = m8_dngmeta.s, plus `thumb` after raw_fetch (meta_hook 0x26DA0 and raw_fetch 0x26F98
    unchanged); SPAN 0x1400.
  - `thumb`: IFD0 image 40×30 R,G,B = every 8th pixel / row of review buffer `[job+0x26C]`
    (0x24C1CE0 + idx × 0x38400), only if idx < 10 and its review-done byte 0x169BD4[idx] is set (else
    it stays black); destination checked inside the trailing row; tables +22 = its template offset.
- `dng --play --info --dial-ev` = `352964b705ee1a2a2707bb555f0e543ec6a732451b1cd509e14301806b2450fc`.
  - m8_savetest 71/0: file == expected (PLAY layout + image sampled from the stand-in review image);
    name .DNG; MakerNote / AsShotNeutral == JPG; IFD0 image cases (buffers 0 and 9, done byte 0,
    index 10 / -1); guards; BlackLevel 16 ISOs; writes only the trailing row + stack.
  - The emulated camera's file is accepted by PLAY's reader, and its raw read == the sensor data.
  - Offered builds unchanged (combotest 43/0).
- **Camera test 2026-11-06 [tested]: PLAY can't develop our raw.**
  - Files are written as `L….JPG` + `L….DNG`, and the reader accepts them: no file-name-only screen
    as in stage 5.
  - The picture is wrong: the first PLAY showed many horizontal lines, and the next a washed-out
    purple image.
  - **Owner's decision: RAW-only / PLAY of our DNG is dropped for now, kept as work in progress
    (like the picture profiles). The offered builds stay as they are (`.RAW` + JPG).**
- **Likely causes (not verified):**
  - The display develop after the reader probably assumes the camera's own raw: 3920 × 2638, 8-bit
    expanded through the table at 0xE1790 into 16-bit linear values. Ours is 3976 wide, a different
    row stride → horizontal lines.
  - Our values are 14-bit with the black pedestal still in (the camera's own DNG has black subtracted
    and clipped) → washed out, with a colour cast.
  - The next research step would be the develop path after event 0x2718 (0x43EF0 → 0x43440 …) and
    what it sends to the Blackfin; or writing the camera's own geometry and value range, which our
    in-place file can't do without changing the pixels.
- Kept for later: `m8_dngpatch` pieces `play` / `play code` (`PLAY_PIECES`, `dng --play`; not offered,
  not in `BUILDS`), `tools/asm/m8_dngplay.s`, `m8_wrapdng.py --play`, the savetest `--play` cases, and the
  emulator harness for PLAY's reader (`work/play/playtest.py`, scratch).

## `.BIA` in PLAY: Leica's bug (owner report + static, 2026-12-05)

- **Bug, 2026-12-11 (issue #8; fixed in v0.11.0, see `--bia` below): the camera hung after the `.BIA` screen.**
  Owner's steps on v0.10.0 (`4cefacf1…`), JPG fine+RAW:
  1. Take a long exposure that writes a `.BIA`.
  2. Press PLAY after the card light is off. The screen shows only `L….BIA`.
  3. Press any key. The camera stops responding.
  4. The power switch turns it off, but it won't switch on again.
  5. A battery pull recovers it, and PLAY then shows the JPG.
  DNG+JPG fine (no `.BIA`) works. Probably the same bug as issue #7 (a tester's on-camera message
  about not reading a `.BIA`). The text below (2026-12-05) explains only the name screen, not the hang.
- **Fix under test: `--bia` (2026-12-11, static + emulator, not flashed).** PLAY treats a `.BIA` as a `.RAW`.
  - Files written while the camera is on enter the playback list through 0x3A410 → 0x383D8, whatever
    their type. `.RAW` and `.BIA` entries are stored the same way.
  - In PLAY, only five places treat `.RAW` specially. Each is `ldr r1, ="RAW"; bl 0x884A4` (ends-with,
    returns 0/1):
    - the four list walkers: 0x38AAC, 0x38C00, 0x38D5C, 0x38EE8;
    - the image counter 0x697FC, at 0x69930.
    Every other check is positive (`JPG` / `DNG`: loader 0x46354, 0x46110, 0x412AC, 0x47634, 0x4B9C4,
    0x4BB8C). The loader doesn't read the file: any other name takes its "can't show" path and
    releases the shared file buffer.
  - The only other `"RAW"` load is the store routine's literal (0x3CCE0, `ext`). The USB/PTP handle
    parser 0x6AE10 (`\RAMDISK\M8__`, list [0xD4224]) has its own check (strcmp 0xB8E70); for a `.BIA` it
    prints "Invalid extension" and returns 0. That isn't PLAY, so it's left as stock.
  - Pieces: `bia skip` puts `skip_raw` (tools/asm/m8_biaskip.s, 56 bytes, sha `a8cdad19…`) over the
    unused debug command `bufstat` (0x2A488-0x2A75C, stub at its entry, rest udf). `bia walk 1-4` and
    `bia count` change each `bl 0x884A4` to `bl 0x2A490`. `skip_raw` returns 0x884A4's answer for
    "RAW", or else its answer for "BIA" (0xD7CD8). It writes only 8 bytes of stack and calls only 0x884A4.
  - Result: a `.BIA` takes exactly the paths a `.RAW` takes; every JPG fine+RAW shot already runs
    those paths. The cause of the hang itself isn't traced. The fix removes its trigger (PLAY on a
    `.BIA`), and the camera test shows whether that is enough.
  - Checks:
    - skip_raw run on Leica's 0x884A4 in Unicorn: `.RAW` / `.BIA` / `BIA` → 1; `.JPG`, `.DNG`, `.RA`,
      `.BIAX`, `""` → 0; r4-r11 and sp kept; no writes outside its stack.
    - Nothing branches into `bufstat` except itself.
    - m8_combotest 51/0.
  - Test build `dng --meta --info --dial-ev --red --bia` = `107ee469…` (build/test-bia/). It differs
    from the flashed `4cefacf1` only in `bufstat` and the five words. Camera test: repeat the issue #8
    steps. PLAY should show the JPG, and stepping back and forth should never show the `.BIA`.
    Also check normal JPG fine+RAW shots in PLAY, delete, and the picture count.
  - **First camera test 2026-12-11 was invalid:** the v0.10.0 file had been flashed by mistake instead of
    `107ee469…`, so the result (same bug) says nothing about `--bia`.
  - **Camera-tested 2026-12-11 (`107ee469…`, the right file): fixed.** Long exposure in JPG fine+RAW,
    then PLAY: it shows the JPG, the camera keeps responding, and it powers off and on normally.
    The hang came only from PLAY being on the `.BIA`; with that gone, it doesn't occur.
    `TESTED_PIECES['bia']`. Part of every offered build since v0.11.0 (owner's decision 2026-12-11).
  - **Emulator check of the playback list (2026-12-11):** Leica's real list code is run in Unicorn
    with the camera's write order (`.BIA` 09:47:42, `.RAW` :48, JPG :52):
    - Steps: constructor 0x3A494; add at open 0x387B0; complete at close 0x3884C; then `last` 0x38C38,
      as the app's 0x2711 handler (0x43C2C) does after every file. Entries live at
      0x2421A60 + i × 0xA4: name string at +0 (inline buffer at +0xC), size at +0x8C (0 = incomplete),
      parent folder index at +0x94, type at +0x98 (2 = folder, 3 = file).
    - `last` keeps the **first** entry with the highest number (folder, file), so a `.BIA` written
      before its JPG wins.
    - v0.10.0: the cursor ends on `L1032733.BIA`, which reproduces the bug.
    - `--bia`: the cursor ends on `L1032733.JPG`; it shows the previous shot until the JPG is complete.
    - The cursor (list+0x2C) moves only through first / last / previous / next (all patched), delete
      0x39638, and the constructors. PLAY's loader (event 0x2717, posted by 0x41218) takes its name
      from 0x40C68 = `list.entry(cursor)`.

- **Owner report (v0.10.0, JPG fine+RAW):** after a long exposure that writes a `.BIA`, PLAY shows
  only the name `L….BIA` instead of the JPG. After a power cycle PLAY shows the JPG as expected.
- **Cause (static):**
  - The power-up card scan (0x39174) takes only names ending in `DNG` or `JPG` into the
    playback list.
  - Files written while the camera runs are added to the list whatever their type.
  - PLAY's four list walkers (0x389E8, 0x38B38, 0x38C68, 0x38DF8; probably first / last / next /
    previous) skip an entry when 0x884A4 ("name ends with") matches `RAW` (0xD6590). Nothing
    skips `BIA`, so PLAY lands on the `.BIA`.
  - The loader 0x46354 draws only JPG and DNG, so the file shows by name only (as stage 5's `.DNG`).
  - Assumed, not emulated: PLAY picks the `.BIA` because it has the same number as its JPG.
- **Not caused by our pieces:** none of their regions is in the playback-list or PLAY code. A `.BIA`
  only comes with a RAW file (job +0x21A), which stock writes only in service mode, so stock users
  don't see it. Workaround: power cycle.
- **Where the `.BIA` comes from:**
  - The long exposure's dark frame is a second capture job. The end-of-capture handler 0x35984
    calls 0x34518, which sets job +0x21A = 1 on `[app+0x17E30]`.
  - The store routine (0x3CB04) then names that job's raw file `.BIA`.
  - The JPG still needs the dark frame (slot +0x24), so only the file could be skipped, not the
    capture.
- **Possible fixes, not pursued (owner's decision 2026-12-05):**
  1. Make the four walkers skip `BIA` as well as `RAW`, via a small helper.
  2. Don't write the `.BIA`: clear the dark-frame job's RAW flag in 0x34518. This first needs the
     job-release path traced (completion handler 0x34E0C; how DNG+JPG mode releases its dark-frame
     job), or the job's buffer might never be freed.

## Camera's own 8-bit DNG vs the 14-bit data (file analysis, 2026-10-21)

From `fromcameraimports/L1031921.DNG` (camera DNG mode, ISO 160) compared with the stage-5 14-bit file
L1031919 (ISO 160, different scene). File-level evidence only; the firmware routines were not read.
- **Layout:** IFD0 = 320×240 RGB thumbnail (per-shot AsShotNeutral, ColorMatrix1/2 as ours, no
  BlackLevel); SubIFD = raw CFA 3920×2638, 8 bits/sample, uncompressed, strips of 16 rows, crop
  origin (2,2) size 3916×2634, WhiteLevel 16383, BayerGreenSplit 500.
- **Companding:** LinearizationTable (256 entries) is exactly `floor(code² / 4)` (0, 0, 1, 2, 4, 6,
  9, 12 … 16129, 16256) → the camera stores ≈ 2·√value: square-root companding. Code 1 never
  occurs (decodes to 0 like code 0). Quantization step ≈ √value, about the size of the shot noise at
  ISO 160 (var/mean ≈ 0.65 in the 14-bit file); the 14-bit file has 64× finer steps.
- **Black:** subtracted before companding and **clipped at 0** — 5.9 % of the 8-bit file's pixels are
  exactly 0, while the 14-bit file's darkest 0.1 % per channel are 72–79 (pedestal ≈ 92). Noise below
  black is discarded → deep shadows lose information and are biased slightly bright.
- **Crop:** 3920×2638 written (48 columns / 8 rows fewer than the 3968×2646 active area).
- **No spatial noise reduction detected:** correlation of neighbouring same-colour pixel differences
  in 138 flat dark patches = −0.493 (white noise −0.500; smoothing would move it toward 0); the
  14-bit file gives −0.467. No demosaic, sharpening or colour processing either (still CFA data, same
  colour matrices).
- **Where the encode table lives: not confirmed.** `LUTS_GAMMA` (31,760 bytes) is not a 14→8 table:
  a header, a reciprocal table (16384/n: 2048, 1820, 1638 …) and float constants (0.9, 2.6 …) —
  looks like JPEG-pipeline tone parameters. The DNG producer calls 0x76A3C (companding, not read);
  the table may be computed at runtime.
- Not ruled out: a subtle correction applied in both modes or only in DNG mode (e.g. defect-column
  repair). Definitive test (deferred): same tripod scene in DNG mode and JPG fine+RAW, plus a
  lens-cap pair; apply black → clip → table to the 14-bit file and compare pixel for pixel.

## Black level per ISO (2026-10-21, camera file)

- **Observed:** Option 2 files at high ISO open in Lightroom increasingly lifted / washed out — our
  template writes BlackLevel 92 at every ISO.
- **`fromcameraimports/L1031933.RAW` (ISO 1250, ISO slot read from our own DNG tags):** every sample
  value is a multiple of 8 (exactly 50 % multiples of 16); darkest 0.1 % per CFA channel 688–784,
  minimums 528–592: black noise straddles 736 = 92 × 8.
- **ISO series 2026-10-22, L1031944–48** (same scene, A mode, ISO 160/320/640/1250/2500, shot on
  stage 4 `59aff4a3`, so BlackLevel 92 in all): darkest 0.1 % per channel (R/G/G/B) 123/134/135/104,
  190/204/204/176, 348/360/364/328, 656/672/672/624, 1264/1280/1280/1216 — doubling per ISO step and
  sitting at/just below 92 × gain, as black noise should. **The rule is confirmed on this camera.**
- **Correction:** these five frames are **not** quantised (ISO 1250 included: values are not all
  multiples of 8), unlike L1031933. So "higher ISO = pure digital ×2^n, one bit lost per step" is
  not established; what differed in L1031933 is unknown. The black-level rule does not depend on it.
- Matches the rule in Arvid Kuehl's m8raw2dng (`-b`) and m8raw2dng2 (`-s -b`): **BlackLevel = 92 ×
  gain, gain = 2^round(log2(ISO/160))** → 92 / 184 / 368 / 736 / 1472 for ISO 160 / 320 / 640 /
  1250 / 2500; unknown ISO → 1.
- **Fix built (2026-10-21):** dng_hook writes BlackLevel = base × 2^(number of thresholds 226 / 452 /
  905 / 1810 the shot's ISO exceeds), from S+0x62; table in `tables+12..+27` generated from
  `m8_wrapdng.black_for_iso` (same rule as m8raw2dng2 for every ISO 160–2599; unknown/low ISO → 92;
  capped at ×16). m8_savetest: 16 ISOs incl. every threshold edge + a full ISO 1250 shot (736) pass.
  Stage 4 `55264b11…` **camera-tested 2026-10-21**: L1031949–53 (ISO 160/320/640/1250/2500) carry
  BlackLevel 92/184/368/736/1472, darkest 0.1 % just below each; Lightroom blacks good at every ISO.
- Open: per-channel black (green slightly above R/B at base ISO? needs a lens-cap frame); whether
  intermediate ISOs exist (e.g. auto ISO) — the rule rounds to the nearest stop.

## Per-shot white balance (2026-10-21, static + file analysis, in progress)

- **The camera computes a per-shot neutral in JPG fine+RAW mode too.** The JPG's Leica MakerNote tags
  **0x322 / 0x323 / 0x324** hold it as rationals `16384/x` (R, G, B), the same form as DNG
  AsShotNeutral (offsets inside the MakerNote are relative to MakerNote start + 8). L1031919.JPG:
  16384/32656, 16384/16384, 16384/21856 (0.5017, 1, 0.7496); L1031902.JPG: 0.4641, 1, 0.8119.
  m8raw2dng2 copies exactly these into its DNG's AsShotNeutral (fallback: fixed daylight).
- **Camera DNG mode:** AsShotNeutral is written by **0x6CBB4** (DNG/EXIF writer class, vtable slot
  0xED904) via tag writer 0x76D50 (tag, count) + 0x76E18 (copy value bytes): 24 bytes from
  **object+0x12D0**, already rationals; the same method writes Orientation from object+0x12C2.
  Nothing writes +0x12D0 directly (likely filled by a block copy). Which instance it is: not found.
- **0x6C630 (camera-DNG EXIF/MakerNote writer, S = [writer+0xB0])** writes MakerNote 0x302–0x304,
  0x310 (lens, S+0x9C), 0x311–0x313 (meter values: S+0x84/0x88, S+0x7C/0x80, S+0x74/0x78), 0x320
  (S+0x134), 0x321 (S+0xC0), 0x325 (byte S+0xBD), 0x330–0x333 (S+0x138…0x144), 0x340 (S+0x18 + blob)
  — **not 0x322–0x324**. Correction: S+0x74–0x88 are the meter values, not WB; S extends to ≥ +0x144.
- A whole-image scan (constant evaluation at every call of the tag helpers 0x76218, 0x76334,
  0x76384, 0x77D2C, 0x76D50, 0x78304, 0x76E18) finds no other writer of 0x320–0x326, and the byte
  pattern of a 0x322 rational entry occurs in no lump. → **The JPG's MakerNote (with WB) is not built
  by the PXA tag writers**; most likely the Blackfin DSP (JPEG pipeline, auto WB). Where the neutral
  sits in PXA memory at hook time in JPG fine+RAW mode is unknown.
- **Correction (2026-11-05): the JPG MakerNote is built by the PXA, at 0x6D400** (the scan above
  missed it: it uses other tag helpers, 0x7590C int / 0x75A8C rational / 0x7589C, 0x7587C). Called
  only from 0x6D628 ← 0x6D9B4 in 0x6D6AC (vtable word 0xED92C); S = `[obj+8]`. It writes "LEICA\0\0\0"
  (0xE10B8) + 18 entries in exactly the JPG's order, from S: 0x300 byte +0xC6, 0x302 byte +0xBC,
  **0x303 body serial +0xC8**, 0x304 u16 +0xA4, **0x310 lens code +0x9C**, 0x320 +0x134, 0x321 +0xC0,
  **0x322 / 0x323 / 0x324 WB rationals +0xCC / +0xD4 / +0xDC**, 0x311 / 0x312 / 0x313 rationals +0x84 /
  +0x7C / +0x74, 0x330–0x333 +0x138…+0x144, 0x340 +0x18 (+ blob). Same S offsets as 0x6C630.
  If `[obj+8]` is the job's S (job+4) and is filled before the RAW's last block, the DNG hook can
  copy all of these with plain loads (job offset = S offset + 4). To be confirmed on the camera
  (the `--meta` build below carries its own job dump, so no separate stage 3 flash).
- Camera DNG mode (L1032065.DNG) has a 220-byte, 15-entry MakerNote (0x6C630: no 0x300, 0x322–0x324;
  0x325 instead), AsShotNeutral per shot and CameraSerialNumber 0xC62F; no LensModel. Every file so
  far (author's camera) has lens code 0 and FocalLength 0: the lens was never identified by the body.

### `dng --meta`: per-shot white balance + Leica MakerNote (2026-11-05, built, not flashed)

- Pieces (`m8_dngpatch.META_PIECES`, replace `dng`'s ldimg + hook; `--meta` needs `dng`, combines
  with `--info` / `--profiles` / `--dial-ev`; `META_BUILDS`, not in `BUILDS` until camera-tested):
  - **meta code** `jpgipp` 0x26D98–0x27090 (debug command `writejpgipp`; refs from outside: only the
    initializer's pointer 0x2DB8C): stub `mov r0,#0; bx lr`, then `meta_hook` 0x26DA0
    (`tools/asm/m8_dngmeta.s`, 468 bytes): dng_hook's code without the dump mode, tables via
    `ldr r8, =0x28AB8`, plus the WB step; rest `udf`.
  - **meta** `ldimg`: stub (as dng), then tables at 0x28AB8: template length, slot count, BlackLevel
    offset, ISO thresholds + base, u16 AsShotNeutral offset + u16 job offset 0xD0, 25 slots, template
    1192 bytes (dng's 902 + EXIF 0x927C entry + 278-byte MakerNote laid out as the JPG's: 18 entries,
    offsets from MakerNote+8, rationals in S order so 0x311–0x313 and 0x322–0x324 are one 24-byte copy
    each; 14 MakerNote copies). One slot copies job+0..0x280 to trailing row +0x500 (desktop check of
    the offsets; hidden like the template). 192 bytes free.
  - **meta hook** 0x3C6A8 `b 0x3C5EC` → `bl 0x26DA0`.
- AsShotNeutral = job+0xD0..0xE7 (S+0xCC, 3 rationals) only if none of the six words is 0; otherwise
  the template's daylight neutral stays (the file always opens).
- `dng --meta --profiles --dial-ev` = `32aa29f9ccca95fda767b0aff506a11385205ba3924349ecb134fc1cfd5c7162`:
  m8_savetest 59/0 (both samples, four writer timings; DNG MakerNote == the sample JPG's, all 18 tags;
  AsShotNeutral == its 0x322–0x324; any zero word → daylight; guards; BlackLevel 16 ISOs; writes only
  the trailing row + stack; call trace == flashed). New code calls no firmware function and is reached
  only from the hook, so boot / update paths stay byte-identical and unreachable from it.
  Desktop equivalent: `m8_wrapdng.py X.RAW --meta` (LibRaw reads the per-shot WB, macOS decodes it).
- Camera check: `tools/m8_metacheck.py fromcameraimports/L*.RAW` (DNG vs JPG, and where the JPG's
  values are in the job dump if they differ).
- **Camera test of `32aa29f9…` (2026-11-05) [tested]: MakerNote yes, white balance no.** L1032091–94
  (JPG fine+RAW, one with a .BIA): 15/18 MakerNote tags == the JPG (S offsets confirmed, S = job+4);
  0x322–0x324 and AsShotNeutral = **7000/10000, 10000/10000, 7000/10000** in every file (Lightroom
  ≈ 3,700 K, tint −31; the JPGs ≈ 5,000 K, +26…+32). The job dump shows job+0xD0..0xE7 held this
  default at the hook and the JPG's values nowhere in job+0..0x280: the neutral is not in the job
  yet when the RAW's last block is written. The zero-word guard did not catch it (no zero).

### Where the per-shot neutral comes from (static, 2026-11-05)

- **0x3B430(job, kind)** writes it: asks the Blackfin for the 320×240 review image of buffer
  `[job+0x26C]` (kind 0: 0x908D8, request 0x25 + LUT 5; else 0x90B7C, request 0x24), stores the
  reply's neutral as job+0xD0..0xE7 = 16384/r, 16384/16384, 16384/b (one value, 0x3B5AC–0x3B5C4),
  job+0xC4, job+0xE8..0x127, copies them to `[job+0x278]` (0x14BED4 in every dump), sets the
  review-done byte 0x169BD4[idx] and returns the image (0x24C1CE0 + idx × 0x38400), or 0. A second
  call for the same buffer returns the image without asking again (0x3B460).
- **Who calls it:**
  - The store routine 0x3CA58 at **0x3CB94**: `type = [ctx+0x4638]` (set from the job's flags,
    checked DNG +0x150, JPG +0x14C, RAW +0x154 in that order: 2 DNG, 1 JPG, 0 RAW and .BIA). Only
    for type ≠ 0 it calls 0x3B430(job, 0) at 0x3CC70, *before* the file's transfer (0x3CB9C on).
    The result `[fp-0x68]` is read only by the JPG (0x3CF60, 0x7370C) and DNG (0x3CFCC, thumbnail)
    writers, never on the RAW path (0x3CE48).
  - 0x35620 (event 0x450, end of capture) with kind 1 when no other job is queued
    (`[app+0x17E34]` = 0) and byte app+0x17E50 is set (setter 0x36640, from 0x4EA4C / 0x66C28 /
    0x685B4).
  - 0x3B888 (event 0x44D, 0x349C8) for the first job with state 3 whose RAW is done
    (+0x154 = 2), not .BIA and not reviewed.
- **So in JPG fine+RAW:** the RAW (type 0) is stored first without the request. The neutral reaches
  the job afterwards, through 0x3B888 or the JPG's own store. In the dumps the job's flags are
  JPG 0 (not ready), DNG 2, RAW 1. In **DNG+JPG mode** the DNG (type 2) makes the request before
  its data, and the JPG then reuses it. The RAW and the DNG data come through the same transfer
  path (0x3CB9C: 0x94E2C, 0x90C40, FPGA DMA).
- The default 7000/10000… is not a literal in the PXA image: it comes with the metadata copy into
  the job (0x424AC → 0x3B8EC).

### `--meta` with the fetch (2026-11-05, camera-tested)

- New piece **meta fetch** (region `fetch` 0x3CB98): stock `bne 0x3CC70` → `b 0x26F98`.
  **raw_fetch** at 0x26F98 (in meta code, `.org 0x200`, 6 instructions + 2 literals):
  - JPG / DNG (`ne`) → 0x3CC70, as stock.
  - A RAW, not .BIA (`[job+0x21A]` = 0) → 0x3CC70 as well: the stock request 0x3B430(job, 0),
    then the transfer. This is the DNG's order in DNG+JPG mode, and the JPG reuses the answer.
  - .BIA → 0x3CB9C, as stock.
  - r0 = 0 is kept; r1 is redefined on both paths; no stores; JPG / DNG / DNG+JPG modes run the
    stock code.
- The meta_hook WB guard is tighter: it copies the neutral only in 0x3B430's form (numerators
  and green denominator 16384, R and B denominators non-zero). Otherwise the daylight neutral
  stays, including when the request failed and the job default is still there.
- Risk, for the camera test to show: the request is new *before a RAW*. In stock it runs before a
  DNG's data, and after a RAW's.
- m8_savetest models 0x3B430 (writes the neutral, returns the image) and checks for the meta builds:
  - exactly one call, before the transfer; the rest of the trace == flashed;
  - no call for .BIA;
  - raw_fetch run directly for JPG / DNG / RAW / .BIA: the right target, registers, no writes;
  - 15 guard cases;
  - AsShotNeutral == the JPG's.
- **Camera test of `dng --meta --profiles --dial-ev` = `4359b04b41dd81761730e79fde3b46a09044e908c55cdc56cd8d8add3288e905`
  (2026-11-05) [tested]: works.** L1032095–99 (JPG fine+RAW, different light; the B/R ratios range
  from 19006/33233 to 34048/24501):
  - AsShotNeutral == the JPG's 0x322–0x324, and 18/18 MakerNote tags == the JPG (m8_metacheck);
  - image data normal: no fill rows, 99.9th percentile ≤ 16383, out-of-range pixel counts like
    the stock samples, luminance correlation with the JPG 0.93–0.98;
  - the owner reports Lightroom's As Shot looks better.
  - WB preset covered: L1032099 was shot on the Tungsten preset (Lightroom ≈ 2,700 K, tint −9; the
    auto WB frames ≈ 4,900–5,000 K, tint +19…+32). MakerNote 0x300 is 1 in all five frames, so it is
    not the WB mode.
  - Long exposure with a .BIA, camera-tested 2026-11-06. L1032100 (1/2 s, ISO 640, Tungsten):
    - the .RAW's AsShotNeutral and 18/18 MakerNote tags == the JPG; 35 IFD0 tags; data normal
      (99.9th percentile 16383, no fill rows, correlation with the JPG 0.90);
    - the .BIA is a normal dark frame (mean 360, black 368 at ISO 640), with the TIFF header bytes
      only and its trailing row untouched (hook and raw_fetch skip it).

### `--serial`: body serial number in the DNG (2026-12-06; camera-tested 2026-12-11, offered since v0.12.0)

- **Owner's request:** the serial number in standard tags. Until now it sat only in the Leica
  MakerNote (0x303, LONG, S+0xC8), which `--meta` copies from the job.
- **Stock format:** the camera's own DNG mode writes `CameraSerialNumber` (0xC62F) as ASCII, count 8:
  7 digits + NUL (m8raw2dng2's L1030602.DNG). The JPG has no standard serial tag. 0x6D400 reads the
  value with `ldr ip, [S, #0xC8]` (an aligned word).
- **Build `dng --meta --serial`** (m8_dngpatch `meta = 'serial'`, `SERIAL_PIECES` = tiff, **serial**,
  **serial code**, meta hook, meta fetch):
  - **serial code** (`tools/asm/m8_dngserial.s`, 676 of 760 bytes in writejpgipp): m8_dngmeta.s plus
    a step `serial` placed after raw_fetch.
    - The wb step's exits branch to it, then it goes on to `flush`. That shifts flush / done /
      .Lcopy / the literal pool by one word; their instructions are unchanged, and raw_fetch
      (0x26F98) is byte-identical.
    - It turns the word at job+0xCC into 7 digits (divide by 10 as `umull` by 0xCCCCCCCD, `>> 3`),
      but only if it lies in 1,000,000..9,999,999.
    - It writes 8 bytes through `.Lcopy` to the template offset in tables +22 (0 = none). Otherwise
      the template's 8 NULs (an empty text) stay.
    - No calls; writes only the trailing row and 8 stack bytes.
  - **serial** (ldimg): the --meta tables with +22 = the offset of the serial text.
    - Template `m8_wrapdng.build_template(maker=True, serial=True)`, 1224 bytes: IFD0 + 0xC62F
      `CameraSerialNumber`, EXIF + 0xA431 `BodySerialNumber`, both pointing at one 8-byte value.
    - IFD0 now has 36 tags. BlackLevel keeps its offset (274).
    - 32 more table bytes (1452 of 1612).
- **Tests:**
  - m8_savetest `--build dng --meta --serial --info --dial-ev`: 77/0. File == expected; both tags
    == the JPG MakerNote's 0x303 as text; everything --meta checks (MakerNote, AsShotNeutral cases,
    BlackLevel, .BIA, raw_fetch, guards).
  - Serial cases 0, 1, 999,999, 10,000,000, 0x7FFFFFFF, 0xFFFFFFFF → 8 NULs; 1,000,000,
    1,234,567, 9,999,999 and the camera's → digits; writes only the trailing row / stack.
  - Desktop prototype `m8_wrapdng.py X.RAW --meta --serial`: LibRaw opens it; Apple ImageIO shows
    Exif BodySerialNumber and ExifAux SerialNumber.
- **Test build `dng --meta --serial --info --dial-ev --red` =
  `60f6edb68e75b9007ddc5a81cec0297b226375a1e7f70375807d6532c6c2b631`.** It differs from the
  camera's `4cefacf1…` only in ldimg + jpgipp. Superseded, never flashed: it lacks v0.11.0's `.BIA` fix.
- **Test build on v0.11.0 (2026-12-11): `dng --meta --serial --info --dial-ev --red --bia` =
  `b84e42a32c0e774918602e1caf1b466329129f0566726c7af16a0627702b51ed`** (build/test-serial-0.11/).
  It differs from the camera's `107ee469…` only in ldimg + jpgipp (same file size, other lumps identical).
  m8_savetest `--build dng --meta --serial --info --dial-ev --red --bia`: 77/0. **Flashed and camera-tested
  2026-12-11:** Lightroom shows Make, Model and Serial Number from the `.RAW` (`TESTED_PIECES['serial']`).

## GUI: screen, fonts, keys, windows (static, 2026-10-23, research for an INFO screen)

Read-only research; nothing patched. Goal: a shooting-mode INFO screen (INFO does nothing in
shooting mode on the camera; the top LCD shows battery and shots left).
- **Screen:** 320×240, 24-bit (3 bytes/pixel, "8:8:8"). Debug `fb` (0x257B8) streams `frames.bin`
  in 0x38400-byte frames into it. Display object = `[ctx+0x4210]` (ctx = `[0xD4220]`); vtable
  +0x14 = get framebuffer pointer, +0x1C = release/show. Debug `screenshot` 0x25A08, `readbmp`.
- **Fonts** (`tools/m8_font.py` decodes and renders them): the GUI lump has TRANS, IMAGES, FONT1, FONT2
  (no FONT3/4; the loader 0x414D4 then returns -1 after FONT2, harmlessly). No font name anywhere;
  the glyphs look like Arial (65,440 glyphs → probably Arial Unicode MS, rendered).
  - Last 20 bytes `<5I`: line height (FONT1 17, FONT2 21), descent (4, 5), glyph count
    (0xFFA0, 0x9FA6), glyph-table offset, 0. Registered by 0x886FC into the table at 0x17F98C
    (20 bytes per font; +0xC/+0x10 relocated to pointers).
  - Glyph table: 12 bytes per Unicode code point: x off (s8), y off (s8), w, h, advance, 3 pad,
    bitmap offset (u32). Bitmaps 1 bpp, MSB first, rows padded to bytes.
  - Text width 0x99C0C(str, font) (70 callers; UTF-8 via 0x991C0); wrapped text in a box 0x99494.
- **Keys:** events are posted to ctx (0x8B6F4): +0 type 0xA press / 0xB release, +0x10 key code
  (debug `key <c>` 0x279F4 sends the first character of its argument). Keypad driver 0x964E0
  (PXA keypad 0x415000xx); table at 0xF0DF8, 12-byte entries {code, bit, 0}:
  `u` `d` `l` `r` (matrix 7, 4, 6, 3), `m` 5, `v` 2, `x` 1, `t` 0, **`i` direct key 0**,
  `s` direct key 1. Reading (inferred from the letters): pad, MENU, PLAY (view), DELETE, PROTECT,
  **INFO**, SET.
- **Windows:** C++ classes, no RTTI names. Generic constructor 0x9AA08(this, parent, x, y, w, h,
  name, flags); **vtable +0x2C = key handler** (keys forwarded to children via `ldr pc,[r3,#0x2c]`).
  Named windows: GUI::Desktop (vtable 0xEE450, size from the display object), InformationPage
  (0x46790, vtable 0xEBFA4; builds NavigationWindow + Statusline; tied to the gallery = playback
  info), gallery, AutoReviewHist, MultiGallery, NavigationWindow, Statusline, FocusFrame,
  Scrollbar, MDPopUpMenu, evfastaccess, lensinfo; 24 more constructions without a name.
- SET-menu item classes: 13 vtables (constructors 0x4DBB8–0x501A0); e.g. 0x58560 handles `s`
  (permission 0x9AF84, then sub-window), `m`/`v` (state change 0x40360), others → base 0x56B2C.
- **Shutter count:** service menu `camInfoMenu` (built 0x651D8, opened from 0x404E8 / 0x40908 next to
  the service gate) → "Body Debug Data" = BodyDebugDataDialog (0x60F94…0x61AB4). It requests one debug
  block from the body ("Getting Debug Data failed!" on error) and prints **`NumExposures: %d`**
  (0x61688), battery state, temperature, BV intern/extern, body exposure time/aperture, lens code,
  main switch, release switch, flash present.
  - Paint 0x610A0: fetch 0x60FC0(this) → **0x3E238(`[0xD421C]+0x50C0`, this+0xB0)** → 0x3FFE4: sends the
    1-byte command **0x33** via 0x93BA8(link, cmd, 1, reply, &len), needs a 29-byte reply (else
    "Getting Debug Data failed!"), unpacks it; then re-arms a 100 ms timer (0x8BD10, id 0x271E).
  - Body-link commands by sender: 0x03 version (`rver`), 0x22 read parameter (`rgpara`), 0x29 read
    body EEPROM (`rree`, settings loader), 0x3FF0C write body EEPROM (`rwee`, settings writer 0x21064),
    0x18 event (`revent`), 0x07 (startup 0x35C68), 0x08 (update flow among others), 0x13, 0x23.
    **0x33 is used only by Body Debug Data** and carries no address or data, so it cannot write
    anything chosen by the caller; the service page sends it every 100 ms. Not verified on the M16C
    side (its handler for 0x33 is unread). A stats page should send it once per open.
- **Key path in shooting mode:** GUI task event table 0xEF22C (also holds timer 0x271E, power 0x190):
  key release (0xB) → **0x444D8**: posts 0x2AFD to `[0xD4214]`, special-cases `'a'`/`'S'`, then calls
  the focused window (`0x9A464` = `[0x17FE44]`) vtable +0x2C. With no page open the focus is the
  desktop (`[0x17FE40]`, vtable 0xEE450), whose +0x2C (0x9CB40) forwards to its owner `[desktop+0x44]`
  = the **GUI application** (constructor 0x40428 / 0x40848, base 0x9A3E0, vtable **0xEBF34**; pages
  are members: camInfoMenu +0x6F6C, lensinfo +0x8440, "Firmware Update" page built at 0x40608).
  Page show/hide: 0x40360(page, show) / 0x58FE8(page, 1); hiding back to the desktop clears
  `app+0x25731`.
- **Application key handler 0x44E30** (vtable +0x2C): switch on key-0x69 → `'i'` 0x44F18, `'m'` 0x44FFC,
  `'s'` 0x44FD8, `'v'` 0x44F90, others ignored (0x44F8C). **INFO:** if `app+0x254B0`==0 and the
  service gate 0x403F0(app+0x254A0) says active → show camInfoMenu (0x58FE8(app+0x6F6C, 1)) and set
  `app+0x2548F`=1 (the service menu, incl. Body Debug Data); **not in service mode → ignored by the
  branch at 0x44F68 (`bne 0x44F8C`)** = the hook point for an INFO screen (service path unchanged).
- **Opening Body Debug Data from INFO** (stage 6): the dialog is camInfoMenu+0x138 = app+0x70A4
  (vtable 0xED1B8, base dialog 0x6046C, parent = camInfoMenu). The menu opens it from its item
  handler 0x65570 (item menu+0x5E0): menu+0x99 = 0, 0x40360(menu+0x138, 1). Window flag bit 4 at
  +0x20 = hidden; show (0x9ADEC) clears it, redraws and focuses, without checking the parent, and
  redraws start at the root -- so the dialog is opened the camera's way: menu first, then dialog.
  Dialog keys (key-0x63): `u`/`c` up, `d`/`w` down, **`s` closes**: stops its timer, hides, sends
  `'a'` to the menu; camInfoMenu on `'a'` (0x654C8) clears app+0x2548F and hides itself (vtable
  +0x3C = 0x40360(this, 0)) → back to the desktop. Other keys are ignored while it is open.
  `app+0x25741` set → INFO opens `lensinfo` (0x45088 → 0x66074(app+0x8440, 1)); set by the GUI's
  event 0x28B0 handler 0x45BD0; untouched by stage 6.
- **Stage 6** (`tools/asm/m8_info.s` in bf_memtest1 0x2ABD0-0x2AF90; 0x44F68 `bne 0x44F8C` → `bne 0x2ABD8`):
  info_open (88 bytes incl. stub and literals) = show camInfoMenu (0x58FE8(app+0x6F6C, 1)),
  app+0x2548F = 1, menu+0x99 = 0, 0x40360(app+0x70A4, 1), return through 0x44F8C.
  `tools/m8_infotest.py`: runs the real key handler 0x44E30 + gate 0x403F0 on stage 4 and stage 6
  for all 256 key codes in 7 GUI states and compares every call and non-stack write: identical
  except INFO in the normal state, which adds exactly those two calls and two byte writes (the
  values the firmware's own service path writes); the only references into the new code are the
  INFO branch and the debug-command registration literal 0x2DAC0 (initializer 0x2C9F4).
  Not modelled: what the GUI does inside 0x58FE8 / 0x40360 / the dialog (drawing, timer, body
  request 0x33) -- that is the camera's own code path, reached today via service mode.
  **Camera test 2026-10-23 [tested]:** INFO in shooting mode shows Body Debug Data; SET closes it
  back to shooting; INFO while it is open does nothing (dialog ignores `i`, same as via service mode).
- **Drawing API** (all camera code; colours RGB565, framebuffer 320x240x3 bytes R,G,B, pixel offset
  0x952E4 = y*960 + x*3): fill 0x98A40(x, y, w, h, [sp] colour) (bounds vs `[0x17F984]` width,
  `[0x17F980]` height); outline 0x98F24(x, y, w, h, thickness, colour); vertical line
  0x98C34(x, y, len, colour, [sp] 0); text 0x996EC(x, y, w, h, [sp] str, colour, font) (string lookup
  0x88990, then the wrapping renderer 0x99494; UTF-8); width 0x99C0C(str, font); line height
  0x99D44(·, font). Display object `[0x17F988]`: +0x10 bytes/pixel, vtable +0x14 = framebuffer.
  Fonts: counter `[0xF0634]` starts at 3 (0-2 built in), so FONT1 = font 3 (17 px), FONT2 = font 4.
  Window getters (0xCD34C…): x +0x18, y +0x1C, w +0x14, h +0x10. Dialog base paint 0x605AC: clears
  the window black, then vtable +0x48 (title, 0x606B4) and +0x4C (content). BodyDebugDataDialog is
  0,0,320,240 (0x6046C).
- **Histograms:** InformationPage (playback info) owns a histogram object (+0x118; 0x7F9D0: 16-byte
  header, 4 x 256 u32 bins at +0x10/+0x410/+0x810/+0xC10) and a widget (+0x1128, paint 0x54964 /
  0x54B9C: one 0x98C34 line per bin, scaled with 0xCAB28). 0x550EC picks RGB (0x7FD84) or luma
  (0x7FC58) by the profile's histogram setting (+0x10) and is fed by 0x55260 with
  **`[app+0x251A8]` + 0x30C0, 320 x 214, stride 960** = the 3:2 photo inside the 320x240 RGB copy of
  the **last displayed image**, set by auto-review (0x4ABB0), playback (0x48124) and the gallery
  (0x4998C). Null until something has been displayed since power-on.
- **Body Debug Data fields** (dialog + offset, filled by 0x3E238): +0xB0/+0xB4 BV intern raw/normal,
  +0xC0/+0xC4 temperature raw/"normal", +0xC8 battery state (0 Empty … 4 Full), +0xD4 body exposure
  time, +0xDD lens code, **+0xE4 NumExposures**.
- **Stage 7: INFO screens** (`tools/asm/m8_infoscreens.s`, region **bfmem 0x2ABD0-0x2B6E8**: bf_memtest1,
  helpers 0x2AF90 / 0x2B05C (called only by bf_memtest2), bf_memtest2, bf_memtest3, bf_checktrans;
  the four command entries stay stubs returning 0, pinned by `.org`; their registrations
  0x2DAB0/0x2DAC0/0x2DACC/0x2DAD8 are the only outside references). INFO opens the dialog as in
  stage 6, after pointing it (dialog+0) at our copy of its method table with our title (+0x48),
  content (+0x4C) and keys (+0x2C). Two tables = two pages: **Last shot** (half-size thumbnail of
  the last displayed image + luma/R/G/B histogram, 128 bins from every 2nd pixel and row, drawn
  with 0x98C34; "No image yet" if `[app+0x251A8]` is 0) → INFO → **Camera stats** (one body request
  0x33 per paint, as the dialog's own paint; Shots taken, battery, temperature, lens code;
  "Body data unavailable" on failure) → INFO or SET → close: dialog+0 = 0xED1B8 again, then the
  dialog's own SET path 0x61868. Other keys ignored.
  `tools/m8_inforender.py` runs the dialog base paint and our methods with the real GUI drawing code
  and fonts into an emulated framebuffer (PNGs): our stores go only to the framebuffer and stack;
  keys switch/close/ignore as intended. Peak stack per paint 1.2 KB (stats page as much as the
  histogram page: sprintf + text engine); the GUI application task sets 0x4000 in task field +0xB0
  (0x9A410), most likely its stack size (not proven). If the screen is ever closed other than by
  INFO/SET (power-off etc.), the dialog keeps our table until restart, so service-mode Body Debug
  Data would show our screen until then.
- **Stage 7 camera test (2026-10-23) [tested]:** INFO opened "Last shot" and the screens worked, but
  after later shots the histogram/thumbnail still showed the **first** shot: `app+0x251A8` is not a
  reliable "last shot". Per-shot path: GUI event 0x2719 → **0x43100** copies the new 320x240x3 image
  (from 0x3B430) into `[app+0x1AAF8]` and sets app+0x251A8 to it, but only if the active profile's
  byte +0x34 is set or the event carries a flag, and `app+0x25608` > 1 (else 0x43320 / 0x43328,
  no copy). Other setters: 0x48344 (playback) and 0x4B2BC (AutoReviewHist onKey: copies review slot
  `[rv + [rv+0xA8]*0x1C + 0x54]` (rv = app+0x17D30) into `[app+0x1AAF4]`), 0x49A64 (gallery).
  `[app+0x1AAF4]` / `[app+0x1AAF8]` are fixed buffers set in the application constructor; the review
  paint 0x4B688 shows `[app+0x1AAF4]`. Owner's decision: drop the histogram (PLAY has one).
- **Stage 8: INFO → Camera stats only** (`tools/asm/m8_infostats.s`, region **memtest12
  0x2ABD0-0x2B338**: bf_memtest1, the two helpers only bf_memtest2 calls, bf_memtest2; stubs at both
  entries, the rest of bf_memtest2 undefined fill, so no dangling calls; registrations 0x2DAC0 /
  0x2DACC are the only outside references). Same opening as stage 7 with one method table
  (vt_stats); INFO or SET closes (dialog+0 = 0xED1B8, then 0x61868); other keys ignored.
- **Stage 8 camera test (2026-10-23) [tested]:** INFO shows Camera stats, INFO or SET closes it; works.
- Still open: confirm the temperature "normal" value is °C.

## JPG tone curves and picture profiles from the card (static, 2026-10-23, research only)

Idea under study: INFO screen lists profile files on the card, SET loads one for the next shots
(until power-off, nothing written to flash). Nothing built.

- **`LUTS_GAMMA` layout (31,760 bytes):** header 0x410 bytes (`<I` 0x0E, 0x410 = curve offset,
  0x1D0 = matrix block offset, …; 0x10: 15 curves, 0x800 entries; reciprocal table 16384/n at 0x4C;
  float constants 0.9, 1.6, 2.6, 3.6, 5.0 at 0x1A8; signed 16-bit 3×3-like blocks 0x1D0-0x3EF,
  probably colour matrices) + **15 curves × 2048 u8** at 0x410 (stride 0x800), ending exactly at the
  lump end. Curves are steep at the bottom (0, 8, 10, 13 …): input is linear, gamma is built in.
  Layout 3 rows × 5 (contrast Low..High in each row); row meaning still unknown.
- **LUT path to the Blackfin:** boot task 0x23DE8 loops `0x23BC4` (load all LUTs) → `0x900B4`
  (wait for flag 0x177564 bit 1) → again. 0x23BC4 takes the shared file buffer (0x20EE0), reads each
  entry of the flash "luts" archive (0x8D510) and sends it with 0x90CB0(buf, size, idx):
  GAIN 0, **GAMMA 1** (0x90D38), WREF 2, BLEMISH 3, OBJ 4, LEICA 6. 0x90CB0 skips a LUT whose bit
  is set in flag 0x17756C ("LUT %d already loaded; don't reload"), else calls
  **0x906C4(idx, 1, size, buf)** and sets the bit. 0x906C4 = `BF::CreateFile` (0x9040C, message
  0x0C on channel 0x177580) → writes of ≤ 0x4000 bytes with explicit offset (0x905EC → 0x90510,
  message 0x10, op 0x17) → close (0x90644, message 5). **The Blackfin keeps its own copy**: a write
  into PXA memory changes nothing until the LUT is sent again.
- **`bfluts` debug command** (handler 0x261E0) = 0x9001C (clear all "loaded" bits of 0x17756C) +
  0x90040 (set 0x177564 bit 1) → the boot task re-sends every LUT from flash. So a runtime reload
  is a designed path, and "restore stock curves" can be exactly this. Not yet proven: that the
  Blackfin applies a re-sent GAMMA to the next shots (camera test needed; no strings in BF.bin).
- **Card file system = SEGGER emFile** (its FS_ErrorNo2Text / CheckDisk texts at 0xE9E98…). Every
  API wrapper takes the global FS lock 0xA84DC(0) / 0xA84F0(0) (mutex 0x17FE84, 84 call sites), so
  a read from the GUI task is serialised against the image writer (it may wait while a save runs).
  - Directory (same calls as the update finder 0x23104 and the card scanner 0x8C7FC):
    `OpenDir(path)` 0xA479C (root = "\\" at 0xD46B8) → dir or 0; `ReadDir(dir)` 0xA4804 → entry or 0;
    `GetName(entry, buf)` 0xA4898 (unbounded strcpy: use a 256-byte buffer); `GetAttr(entry, &u8)`
    0xA4864 (0x10 = directory, 6 = hidden/system); `GetSize(entry)` 0xA48D8 (= entry+0x108);
    `CloseDir(dir)` 0xA47D0.
  - Files: `FOpen(name, "rb")` 0xA6428 ("rb" at 0xD4320) → file or 0; `GetFileSize(f)` 0xA4F6C;
    `Read(f, buf, n)` 0xA6A84 → bytes read; `Close(f)` 0xA6498 (pattern of 0x22004).
  - The camera's own card index ([0xD4228], `lscard`) holds only DCIM images (filter 0x39174:
    DCIM, NNNLEICA, JPG/DNG/RAW), so profile files need their own directory read.
- **Shared file buffer** [0xD422C] (object 0x14C8FC): `0x20EE0(obj, 0)` waits and returns the
  buffer, `0x20F18(obj, 0)` returns it or 0 if busy (used by GUI code 0x463F0, 0x499E0 …),
  `0x20F64(obj)` releases. Large (whole FSL / RedBoot images are read into it). Our reclaimed
  bf_memtest handlers used it too.
- **Curve conversion (desktop prototype):** Nikon NCP LUT (257 × BE u16, 0..32767, at 0x78)
  composed after a stock curve: `new[x] = ncp[stock[x]] × 255 / 32767`. Tri-X on curve 2:
  input 64/256/1024 → stock 52/122/220 → 72/157/248. Writing the same curve into all 15 slots
  makes it independent of the Contrast setting and of the unknown row selection.
  `tools/m8_profile.py` instead applies the profile on top of each of the 15 stock curves
  (`new = profile(stock)`), so Contrast keeps working; header and colour data unchanged.
- **Blackfin channel is task-safe:** every request (0x93050 / 0x93060 / 0x93088 → 0x92E70) takes
  the channel semaphore (obj+0x1214), queues the request, wakes the channel task and waits for
  its answer. So 0x906C4 can be called from the GUI task.
- NCP note: in PORTRA the drawn points (0x41…, count at 0x40) are almost straight but the stored
  257-step table is brighter (52 → 73); its byte 0x3F = 0x1E (Tri-X: 0, table = points). The tool
  uses the stored table.
- **Stage 11 (test build, `tools/asm/m8_infoprofile.s`, region bfmem 0x2ABD0-0x2B6E8, stubs at the
  four command entries as stage 7):** stage 8's Camera stats with a "Tone curve" row; UP: take the
  shared file buffer (0x20F18, busy → "Busy, try again"), open `\PROFILE.LUT` "rb" (none → "No
  PROFILE.LUT"), size 31,760 and full read and stock header (else "Not a curve file"), close, then
  0x906C4(1, 1, 31760, buffer) (< 0 → "Send failed", else "Loaded"), release the buffer. The
  result is which of six method-table copies the dialog points at (no other state), shown after a
  redraw (+0x1C). Build `f0192047…`: m8_infotest 62/0, m8_inforender 34/0 (every outcome:
  calls in order, buffer always released, file always closed, our stores only stack + dialog+0),
  m8_savetest --stage 11 49/0.
- **Stage 11 camera test (2026-10-23) [tested]: the Blackfin uses a re-sent GAMMA for the next
  shot.** `luttests/L1031987.JPG` (before) and `L1031988.JPG` (after UP with DARKTEST.LUT), same
  scene, 1/180 s, ISO 320. Mean 74.9 → 42.4; DARKTEST applied to the first JPG predicts 42.0.
  Per level (first → second, predicted): 60 → 6 (7), 90 → 16 (17), 128 → 38 (40), 160 → 69 (73),
  200 → 126 (134), 240 → 218 (222). So the curve acts as `profile(stock curve)`, exactly the
  model `tools/m8_profile.py` uses; JPG previews from that tool are close to the camera result.

### Rows, base tones, built-in default (2026-10-24 .. 27)

- **Rows identified (static, from Leica's own tables):** re-encoding row 1 as gamma 2.2 → sRGB gives
  row 2 within 0.3 levels (median, max 1.1), and row 2 as sRGB → gamma 1.8 gives row 3 within 0.3:
  **row 1 = Adobe RGB (gamma 2.2), row 2 = sRGB, row 3 = ECI RGB (gamma 1.8)**, each 5 Contrast
  steps Low..High. Leica made one tone per Contrast step and encoded it three ways. (Earlier notes
  quoting "Leica standard, curve 2" used the Adobe row; the sRGB Standard curve is curve 7.)
- **Input = linear sensor data, 0..2047 = black..white** (fit of `L1031982` RAW vs JPG: curve 12,
  scale 0.993, median error 1 level), and the camera clips after white balance (fully clipped →
  white, partly clipped keeps its colour).
- **Simulator** (`tools/m8_curvesim.py`): raw → clip after WB → 3x3 matrix fitted from the JPG
  (inverse of the camera's curve, mid-tones) → curve. Reproduces the camera JPGs `L1031976`,
  `L1031982` within 1.5–2 levels median (ECI RGB, Contrast Standard detected).
- **Comparisons** (sRGB Standard, stops from mid-grey −5/−3/−2/−1/0/+1/+2/clip): Leica 11/36/65/102/
  147/198/243/255; plain sRGB 18/41/60/85/118/162/221/255; MODERN 17/41/61/88/125/172/228/255
  (sRGB + Reinhard shoulder + gentle S). Leica's mid-grey is ~0.7 stop brighter than sRGB and
  +1..+2.4 stops share 198–255: highlights look washed; MODERN kept hair / shirt detail in
  `L1031976`. Sensor-clipped areas stay white with every curve.
- **Nikon profiles belong on an sRGB base** (Nikon applies them to a normal-looking image); on
  Leica's curve they brighten twice (Kodachrome mid-grey 158 vs 137 on sRGB).
- **NCP settings (4 files compared, inferred):** 0x28 sharpening, 0x2B/0x2C saturation/hue (colour
  bases; 0xFF on monochrome), 0x2D/0x2E filter/toning (monochrome; 0xFF on colour), values offset
  0x80. PORTRA is built on a monochrome base (same ID bytes 0x24/0x25 as Tri-X).
- **Baking a default:** the updater (0x2292C) writes every component on every update; LUTS via
  0x21F08 = delete flash file "luts" (0xAFA34) + write the LUTS lump as is (0xAFBB0). The boot
  loader reads entries by name and size (0x8D510 → 0x8D020), no checksum seen on either side.
  **Stage 12** = stage 11 + MODERN in GAMMA's 15 curves (file span GAMMA+0x410..end; header,
  colour data, size, LUTS directory unchanged; curves generated from the stock table at build time
  and checked against `MODERN_CURVES_SHA`). `5af5aa1c…`: m8_curvetest 27/0, m8_savetest 49/0;
  PXA identical to stage 11. Not flashed. `stock` profile (`LEICA.LUT`, exact copy) brings Leica's
  curves back with stage 11's UP loader.

- **Stage 12 camera test (2026-10-27) [tested]:** `L1032012`–`L1032014` (sRGB, ISO 160/640/320) fit
  the MODERN sRGB Standard curve at scale 1.01 / 0.99 / 1.01 (median 1–1.5 levels); Leica's curves
  fit only with an impossible input scale 0.72–0.8. Owner's verdict: highlights better, overall
  contrast down (MODERN: blacks 17 vs Leica 11 at −5 stops, mid-tone slope 42 vs 48 levels/stop,
  mid-grey 125 vs 147; flatter per-channel curves also lower saturation). Contrast Medium High /
  High under MODERN give 46 / 52.5 levels/stop. **Rolled back: stock curves stay the default.**

### Stage 13: picture-profile picker (2026-10-27, `tools/asm/m8_infopicker.s`)

- Region bfmem 0x2ABD0-0x2B6E8 as stages 7/11 (stubs at the four command entries); 2,808 bytes.
- INFO → Camera stats (stage 8 + "Tone curve" row: the loaded profile's name or "Leica (stock)");
  UP/DOWN → "Profiles": every file in `\PROFILES` that is not a directory / hidden / system, is
  31,760 bytes and is named `<1-8 letters/digits>.LUT` (any case; shown upper case), at most 10, in
  directory order, re-read at every paint and load. UP/DOWN move (wrap round), SET loads (as
  stage 11, path `\PROFILES\NAME.LUT`; result in the title bar), INFO closes.
- One method table; the page lives in the state. **State: 16 bytes at 0x1531FC** = the filename
  buffer (object 0x1531F0: {ptr, len, cap 0x80, buf}) of the `ldimg` debug command, used only by
  `ldimg` (0x28AB4; reclaimed in the DNG builds) and set up once by the debug-shell init 0x2CA60.
  It lies in .bss (0xF1BB0-0x1837E0, cleared at 0x20118), so it is zero at every start-up:
  +0 selection, +1 loaded, +2 last result, +3 entries, +4 page, +5 name (11 bytes).
- No Leica entry in firmware: a `LEICA.LUT` (`m8_profile.py stock`, exact copy) in `\PROFILES`
  restores the stock curves; so does power off / on.
- Build `d7a17ef2…`: m8_infotest 74/0 (INFO opens as stage 8 plus the page byte), m8_inforender
  44/0 (fake card with junk files; every key, every load outcome, directory and file always
  closed, buffer always released, stores only stack / state / dialog+0 / framebuffer),
  m8_savetest 49/0.
- **Stage 13 camera test (2026-10-27) [tested]:** `L1032015`–`L1032023` (sRGB, Contrast Standard),
  one frame per profile in `\PROFILES` directory order: first frame Leica stock (stage 12's MODERN
  gone), then CANON5D2, EKTA, KODACHRM, LEICA (= stock, from LEICA.LUT), MODERN, MODERNDR, PORTRA,
  TRIX; each identified from RAW vs JPG on neutral pixels (median 0.8–2.0 levels; the next-best
  curve clearly worse). The list, selection and "Loaded" worked. MODERNDR was shot at normal
  exposure (it is meant for −1 EV).
  "Loaded" showed in green (0x3E47): the GUI colours are RGB565 as assumed.
- **Stage 14 (Option 1 + picker, `e170f449…`; picker bytes identical to stage 13)**: m8_infotest
  86/0, m8_inforender 44/0, m8_savetest 39/0; flashed and camera-tested 2026-10-27 (owner's report,
  no files analysed).

## Exposure compensation on the rear dial (static + emulator, 2026-10-31)

Stock 2.014 sets exposure compensation only in the SET menu (Exp. comp., ±3 EV in ⅓ steps). The
owner's dial test (shutter dial A and M, half-press held, dial turned): nothing happens.

- **Rear dial = rotary encoder 0** of the PXA keypad controller (KPREC 0x41500010, driver 0x968A0):
  each click posts key `w` (one direction) or `c` (the other) through the keypad's *release*
  callback 0x99E8C (event 0xB) — table 0xF0DE0 `{'w', 'c'}`. Key releases reach the focused window's
  key method; with no page open that is the GUI application's key handler 0x44E30, where `c`/`w`
  fall into the switch default (0x44EDC `b 0x44F8C`) and are ignored.
- **Leica's unused dial feature, `evfastaccess`** (window app+0x1AAB0, constructor 0x65808, vtable
  0xED4CC, show/hide 0x658B4): key method 0x65A50 sends `c`/`w` to **0x65954 = one ⅓ EV step**:
  reads the active profile's field +0x22 (signed u16, **0..18 = −3..+3 EV, 9 = 0**, factory default
  9 at 0x21044), `w` +1 up to 18, `c` −1 down to 0, sets the working-profile index to 4
  (0x219D4(settings, 4), as the SET menu does at 0x4E56C when not in Simple mode), stores the value
  and posts **event 0x2715** (settings changed; main-task handler 0x3525C, the same event the SET
  menu's 0x35208 sends). Show/hide posts 0x272B → 0x3DE58 → 0x3FAB0(…, 10, on/off): asks the body
  to show the value in the viewfinder.
  It opens from 0x45010 only when **`a` is held** (app+0x2548C), the shutter is not fully pressed
  (`S`, app+0x2548D), not in Simple mode (app+0x25741) and **app+0x25744 bit 0** is set; that word is
  the high byte of the body's status message 0x81 (0x3EDFC → event 0x28B0 → 0x45BD4). The body
  never sets it on this camera (owner's test), so the feature is dormant.
- **`a` / `S`:** body messages (0x3EB50, type = byte 1 & 7): 1 → state 0 → `a` press, 0 → state 4 →
  `a` release (event 0x452 → 0x33640), 6 → `S` press, 7 → `S` release. While `a` is held the
  application key handler ignores every key (0x44E9C `bne 0x44F8C`). Whether `a` means "half-press
  held" or "exposure meter on" (which stays on for a while after a half-press) is not established.
- **Text:** Leica's table 0xDA11C, 19 × {16.16 EV, string} "-3", "-2 2/3" … "0" … "+3" (used by the
  playback info page through 0x4576C).
- **Profiles:** settings override index 5 = **Simple mode** ("Active UserProfile: Simple" in the
  `setting` debug command); 0x219DC(settings, app+0x25741) sets the override to 5 / 0xFFFF.
- **Dialog timer:** BodyDebugDataDialog's timer object (dialog+0x60) is built by the base dialog
  constructor 0x6046C (0x8BCDC(this+0x60, app)) when the application object is built; 0x8BD10(timer,
  event, ms, one-shot, 0, 0, 0) arms it (Leica: 0x271E, 100 ms, at 0x61180); its SET path 0x61868
  stops it (0x8BB88). Event 0x271E is in the GUI's event table (16-byte entries from 0xEF220, linked
  at start-up by 0x40CA8, handler word read at dispatch): **0xEF2B4 = handler 0x43B64** (fetch body
  data, redraw). Window flag +0x20 bit 2 (value 4) = hidden (0x9ADEC).

### Stages 15–18: exposure compensation on the rear dial (`tools/asm/m8_infoev.s`)

- Region **`setting` 0x2C44C–0x2C9F4** (1,448 bytes; the debug command that printf's the settings
  table; only reference: its registration word 0x2DF2C), stub at the entry; 1,232 bytes used.
- Four one-word hooks: **0x44EDC** `b 0x44F8C` → `b ev_key`; **0x44E9C** `bne 0x44F8C` → `bne ev_held`
  (`a` held: dial keys only, not with `S` held, not when the body enabled Leica's own window);
  **0xEF2B4** handler of event 0x271E 0x43B64 → `ev_timer`. Only `c`/`w` are taken; any other key
  returns through 0x44F8C with all registers as stock.
- A dial click outside service mode, outside Simple mode and with app+0x254B0 == 0: Leica's step
  0x65954, then BodyDebugDataDialog opened the INFO way with method table `vt_ev`, and its timer
  armed for **2,000 ms**, one shot. On the page: dial = step, re-arm, redraw; any other key (SET,
  INFO, `a`, `S`, …) closes it through the dialog's own SET path with its own table back (timer
  stopped). Timer event with `vt_ev` in the dialog: closed the same way (already hidden: only the
  table restored); otherwise Leica's 0x43B64 unchanged.
- Page: "Exposure compensation", Leica's value text + " EV" (white at 0, amber otherwise), a 19-tick
  scale (full stops taller) with a marker, "-3 / 0 / +3", "Dial: adjust    SET: done".
- Builds: **15** = stage 13 + ev (Option 2 + profiles), **16** = stage 14 + ev (Option 1 + profiles),
  **17** = stage 8 + ev (Option 2 + INFO), **18** = stage 10 + ev (Option 1 + INFO), **19** = stage 4 +
  ev (Option 2), **20** = Option 1 + ev. Each differs from its base build only in setting / evkey /
  evheld / evtimer. Stage 19 `31c1ac63…`, 20 `823ef5c8…` (m8_savetest 49/0, 39/0). SHA-256: 15 `1254b743…`,
  16 `0776bad4…`, 17 `02301208…`, 18 `21814251…` (full values in m8_dngpatch KNOWN_OUTPUTS);
  m8_savetest 49/0 (15, 17), 39/0 (16, 18).
- **`tools/m8_evtest.py` 164/0 (stages 15–20):** key handler for all 256 keys in 12 GUI states vs the base build
  (only `c`/`w` differ, in the normal and `a`-held states; return value unchanged); page keys;
  timer cases; Leica's 0x65954 run for real for every value and both keys (clamping, profile 4,
  event 0x2715); paint with the real GUI code and fonts (PNGs `work/ev-*.png`); references into
  the new code. m8_infotest 86/0, m8_inforender (13) 44/0 unchanged.
- **Stage 15 camera test (2026-11-02) [tested]:** flashed on the author's camera; owner's report:
  "the exposure comp works great"; the value is kept after power off / on (saved with the other
  settings, as a SET-menu change). `L1032065` (JPG + Leica's own DNG, A mode, 1/90 s, ISO 640):
  EXIF ExposureBiasValue **+1.0 EV** in both files (step 12), so the dial's value reaches the
  exposure and the file metadata like a SET-menu value.
- Not modelled: the GUI's own work inside 0x58FE8 / 0x40360 / the dialog, and the body's handling of
  event 0x2715 (the SET menu's own path). Camera checks not yet reported individually: dial in A, after a half-press, during
  a long half-press, SET / INFO / timer close, a shot with the page open, power-off with the page open,
  Simple mode (dial does nothing).

### `--dial-ev --wake`: first click only opens the page (2026-11-06, built, not flashed)

- Owner's request: one errant dial click should not change the exposure compensation. Piece
  **`ev wake`** = `tools/asm/m8_infoev_wake.s` (sets `WAKE`, includes `m8_infoev.s`): in `ev_key` the
  step call (`mov r1, r5` + `fcall 0x65954`, 0x2C4C8-0x2C4D0) becomes three `nop`s, so the first click
  only opens the page and arms the 2 s timer; clicks while the page is open go to `on_key` and step
  as before. Every label, the method table and the strings stay at the same addresses (the
  assembler re-orders the literal pool: a few `ldr` offsets and pool words differ), so `ev key`,
  `ev held`, `ev timer` are byte-identical to the camera-tested pieces. `EV_WAKE_CODE` `e137672b…`.
- `m8_dngpatch.py ... dng --meta --info --dial-ev --wake` → `e95aafe7…`: differs from `4382b20c` only
  in `setting` (32 bytes). m8_evtest 123/0 (wake: no step on the first click in the normal and
  `a`-held states, everything else as the old version; page keys identical), combotest 43/0.
- Offered builds stay on `ev` until `ev wake` is camera-tested.

### ISO on the rear dial (static, 2026-11-06, research for an ISO page next to the EV page)

- **Setting:** active profile **+0x20** (u16; profile = settings block [0xD4230] + 0x1C + 0x50 × index,
  index = override [+2] unless 0xFFFF, else [+0], as for EV at +0x22). Values: **0xFFFF = AUTO ISO,
  0 = 160, 1 = 320, 2 = 640, 3 = 1250, 4 = 2500** (from the stock `setting` command 0x2C7C0: "ISO:" row
  = profile +0x20; Auto-ISO-Time +0x0A, Auto-ISO Max +0x0C). Menu texts: Leica's table 0xEF63C
  {"AUTO ISO", "160", "320", "640", "1250", "2500", 0} (Max ISO list without AUTO at 0xEF698).
- **SET menu commit** 0x4E4D4 (this, item): not in Simple mode (override != 5) → 0x219D4(settings, 4)
  (working profile 4, as for every item); ISO item = this+0xE4, chosen index [item+0x44]: 0 → store
  0xFFFF, n → store n − 1 into profile +0x20 (0x4E5B8); then **0x35208([0xD4220], [0xD421C])** = post
  event **0x2715** (settings changed), then 0x4E46C(this, 0x500F) = GUI message 0x28A8 (EV item: +0x22,
  0x2715, 0x5010). 0x28A8 → GUI app 0x423EC: closes/refreshes the open menu window (app+0x425C,
  method +0x40) and redraws the main screen (0x40D20); not part of applying the setting (Leica's own
  EV dial step 0x65954 posts only 0x2715, camera-tested in stage 15).
- **Applying:** main-task handler of 0x2715 (0x3525C) sends every profile setting to the body with
  0x3DE58(ctx, n, value): ISO = setting **1**, value −1 for AUTO else 0xA0 << index (160 … 2560
  nominal), and stores the index at main+0x4400 (0 for AUTO). Same path as EV, so an ISO change made
  as the menu makes it (profile 4, store +0x20, post 0x2715) reaches the exposure the same way.
- **No Leica dial routine for ISO** (unlike `evfastaccess` 0x65954 for EV): our code would do the
  menu's three steps itself: 0x219D4(settings, 4), strh profile+0x20, 0x35208(app, ctx).
- **Space:** `setting` has 216 bytes free. `stress` (0x2C2F4–0x2C44C, 344 bytes, no references but its
  registration) lies directly before it → 1,792 contiguous bytes; `bf_dmatest` 0x2C038 (488) free too.
- **Design (owner, 2026-11-06):** two pages, EV and ISO; UP/DOWN (`u`/`d`) switch page while one is
  open, the dial changes the shown page's value; first click only opens (`--wake`). Page = which
  method table the dialog points at (vt_ev / vt_iso), so no new state memory. Needs the owner's OK to
  widen the dial rules (CLAUDE.md) by: write profile +0x20, call 0x219D4 and 0x35208.

### `--dial-ev --iso`: ISO page next to the EV page (2026-11-06, camera-tested)

- `tools/asm/m8_infoeviso.s`, region **`eviso` 0x2C038-0x2C9F4** (2,492 bytes = debug commands
  `bf_dmatest` 0x2C038, `mgs` 0x2C220 (212 bytes; m8_reclaim counts 4), `stress` 0x2C2F4, `setting`
  0x2C44C; only references: their four registration words; stubs at all four entries); 2,292 bytes used.
- Wake behaviour (first click opens the EV page). Page open: UP/DOWN (`u`/`d`) set dialog+0 to the other
  method table (vt_ev / vt_iso), re-arm the 2 s timer, redraw; dial on the EV page = Leica's 0x65954; on
  the ISO page = `iso_step`: position 0..5 (AUTO, 160 … 2500) from the active profile's +0x20, ±1
  clamped, 0x219D4(settings, 4), store into the (new) active profile, 0x35208([0xD421C], [0xD4220]);
  an unknown value is left alone. Any other key / the timer close as before (either table).
- ISO page: two rows of three cells (92 × 64), current one amber with black text; "AUTO" is our text
  (Leica's "AUTO ISO" is 105 px in font 4, wider than a cell), 160 … 2500 from Leica's table 0xEF63C.
  Footer on both pages "Dial: adjust  UP/DN: EV/ISO  SET: ok" (298 px of 312).
- `ev_key` / `ev_held` land on the same addresses as in `m8_infoev.s` (0x2C480 / 0x2C454), so the
  `ev iso key` / `ev iso held` words equal the camera-tested ones; `ev iso timer` → 0x2C608.
- `... dng --meta --info --dial-ev --iso` → `796ecbc6…`; differs from `4382b20c` only in eviso + evtimer.
  m8_evtest 190/0 (key path in 12 states, both pages' keys, iso_step for every value / key incl.
  unknown values, profile 7 and override 3, timer with either page, paint of AUTO / 160 / 1250 / 2500 /
  bad / EV page, references), combotest 43/0, infotest 86/0, emutest 126/0. Save path unchanged.
- **Camera test 2026-11-06 [tested]:** `796ecbc6…` flashed on the author's camera. Owner report: the
  pages look as rendered; changing ISO on the page changes the shutter speed in the viewfinder at once
  (A mode), as the SET menu does, so 0x2715 alone applies it (the menu's extra 0x28A8 is not needed).
  Still to report: EXIF ISO of shots at a dial-set ISO / AUTO.

### `--dial-ev --red`: Leica-red highlight (v0.10.0, 2026-11-07; camera-tested 2026-12-05)

- Owner chose Leica red over amber from a mockup. `tools/asm/m8_infoeviso_red.s` sets `RED`:
  highlight 0xE022 (Leica logo red (226, 6, 18) → RGB565 (224, 4, 16)) instead of amber 0xFD20, and
  white text on the selected ISO cell instead of black. Differs from `EV_ISO_CODE` in 4 words
  (`RED_WORDS`: 0x2C1A8 `mov r3, #0x40000` → `ldreq r3, =(WHITE | F4)`, colour literals 0x2C1E0,
  0x2C80C, 0x2C814); symbols identical, so the `ev iso` hooks are reused.
- **Owner's decision 2026-11-07:** ship it without a separate camera test ("I'm comfortable with
  it"); recorded in `m8_dngpatch.WAIVED_PIECES`, checked by m8_combotest (only those 4 words differ
  from the camera-tested `dial iso`). Builds `89fbcc00…` (`--dial-ev`), `4cefacf1…` (`--info --dial-ev`).
- m8_evtest 260/0 (all ISO checks for both colours; selected cell pixel (224, 4, 16)), combotest 51/0.
- **Flashed and camera-tested 2026-12-05** (camera back after the sale) as `4cefacf1…`
  (`dng --meta --info --dial-ev --red`), owner report: flash succeeded, everything looks good. The
  waiver is closed: `dial red` moved to `TESTED_PIECES` (reference `4cefacf1`), `WAIVED_PIECES` is
  empty, combotest 51/0 (every offered build's pieces byte-identical to a flashed build again).
  Rollback: v0.9.0 `796ecbc6…`, then stock.

### Combining add-ons (v0.6.0, 2026-11-02)

- **Owner's decision:** a build may ship when every piece in it is camera-tested, not only when the
  exact file was flashed. Pieces and the camera-tested build each is checked against: RAW patch
  (Option 1, `f6589c41`), DNG writer (header + ldimg + hook, stage 4), Camera stats (memtest12 +
  infokey, stage 8), profile picker (bfmem + infokey, stage 13), dial EV (setting + evkey + evheld +
  evtimer, stage 15). Camera stats and the picker overlap (bfmem ⊃ memtest12, both use infokey), so
  they never combine; every other pair is disjoint.
- `tools/m8_combotest.py` 96/0: all 12 m8patch builds have the listed hash, equal their stage file,
  differ from Option 1 only inside their pieces' regions, and carry each piece byte-identical to its
  reference build; m8patch's "exact"/"pieces" status matches the record. Behaviour of the combined
  code: m8_evtest (stages 15–20, 164/0), m8_infotest, m8_inforender, m8_savetest (every stage).

## Lens detection and lens corrections (static, 2026-11-06, research only)

Menu "Lens Detection": Off / Auto / Auto + UV/IR (strings 0xDFA08, 0xDF7C0). The camera can't see
a filter: "+ UV/IR" means the owner says one is fitted.

- **Lens table in PXA** 0xD7D90 (file 0xB7D90), 0x48-byte entries up to 0xD8FD8: +0x00 code × 4
  (6-bit mount code), +0x04 focal length (mm, 0 = zoom/Tri-Elmar), +0x18 frame-line pair
  (1 = 28/90, 2 = 35/135, 3 = 50/75, 4 = Tri-Elmar), +0x1D name ("2.8/21; 11134", "Noctilux 0,95/50;
  11602", …). Entry 0 = "Uncoded". 39 lenses.
- **LUTS `OBJ` (11,716 bytes, LUT 4, sent to the Blackfin like GAMMA; the Blackfin applies it).**
  Header: u32 3, offsets 0x3C/0x13C/0x29C/0x3FC/0x41C/0x43C/0x187C/0x2CBC/0x2D40, then 32, 11, 48, 48, 27.
  - 0x3C, 256 bytes: lens byte (code × 4 + frame-line bits from the mount) → lens index 0..32.
    Lenses sharing a design share an index (e.g. the three 24 mm → 4). The Super-Elmar 21 Asph
    (byte 205) maps to 32, one past the 32-entry tables below (reads the next table's bytes; effect not traced).
  - 0x13C and 0x29C, 352 bytes each = 32 lenses × 11 aperture steps → set number 1..48, one map
    per table (F, G below). Wide angles and the 135 use one set at every aperture; 35–90 mm lenses
    switch to a weaker set after 1–5 steps (more fall-off wide open), so **the correction depends on
    aperture** — the camera's estimated aperture (front light sensor vs TTL), not a real coupling.
  - 0x3FC and 0x41C, 32 bytes each: model type per lens for table F / G (1 = elliptical Gaussian
    record `a, -cx, b, -cy, level, 0`; 3 = radial polynomial `cx, cy, level, c2, c4, c6` in r²,
    trailer `1, 0.1, 1`). Formula readings are my fit of the numbers, not traced in Blackfin code.
  - **Table F** 0x43C and **table G** 0x187C: 48 sets × 27 float32 = 4 records (one per Bayer
    channel R, G, G, B; "level" looks like the calibration flat's centre value) + 3-float trailer.
  - 0x2CBC / 0x2D40: 33 u32 each, identical (u16 pairs 0,256,512 … + 16384), purpose unknown.
- **F = Auto (no filter), G = Auto + UV/IR**, from the numbers: corner brightness vs centre,
  R / G / B (R/G < 1 = red drops more in the corner = cyan corner, which a correction removes):

  | Lens | F (Auto) | R/G | G (UV/IR) | R/G |
  |---|---|---|---|---|
  | Elmarit 2.8/21 | 0.64 / 0.68 / 0.70 | 0.94 | 0.37 / 0.49 / 0.52 | 0.75 |
  | 24 mm (3 lenses) | 0.64 / 0.65 / 0.68 | 0.99 | 0.44 / 0.52 / 0.54 | 0.86 |
  | Elmarit 2.8/28 | 0.70 / 0.71 / 0.74 | 0.98 | 0.49 / 0.58 / 0.62 | 0.85 |
  | Summicron 2/35 v4 | 0.70 / 0.71 / 0.74 | 0.99 | 0.56 / 0.63 / 0.66 | 0.89 |
  | Summicron 2/50, wide open | 0.72 / 0.72 / 0.76 | 1.00 | same set data | 1.00 |
  | Summicron 2/90, wide open | 0.84 / 0.82 / 0.85 | 1.03 | 0.85 / 0.84 / 0.89 | 1.01 |

  From the 35 Asph on, G holds the same numbers as F (shifted by one set), i.e. the filter
  correction is only for wide angles, where light hits the filter at a steep angle. The 135
  (and index 29–31) values look odd (strong fall-off for a tele); not checked.
- **Settled (static, 2026-12-04):** the Blackfin does **not** apply OBJ (or any other ISP step)
  to `.RAW` files; OBJ runs only on the camera's 8-bit DNG, JPG and review-image paths (see
  "Blackfin code: JPG / DNG / RAW pipeline" below). A coded-lens wall test on hardware would still
  serve as independent confirmation.

### Lens byte path in the PXA (static trace, 2026-12-11, research only)

Goal: manual lens selection for uncoded lenses (owner's idea). Nothing built. Addresses are PXA;
`ctx` = body-link object (the GUI getter's object + 0x10), `L` = ctx+0x4544 (lens-detection state).

- **Raw byte** = mount code × 4 + frame-line bits, from the body controller in two messages:
  0x3F064 (lens message, byte 1) and 0x3F15C (status message, byte 0x14; re-resolves only when the
  code part differs from the stored result).
- **`lens_entry(byte)` 0x3E29C** = 0xD7D90 + (byte >> 2) × 0x48 (the only user of the table pointer).
- **`resolve(L, raw)` 0x3E56C** → the lens byte the rest of the firmware uses; stored at
  **ctx+0x451C** (by 0x3F094, 0x3F278, 0x3FB64) and L+8 (on change it also calls 0x3E504 → 0x402BC,
  a listener notify). Returns 0 = "uncoded" when **L+4 = 0 (Lens Detection Off)**, when the entry's
  +0x18 is 0 (unknown code; entry 0 "Uncoded"), or when the mount's frame-line bits don't fit the entry.
  Zoom entries (+4 = 0, Tri-Elmar) take the frame-line bits as the focal position. 4 callers:
  0x3F088, 0x3F274, 0x3FB5C, 0x401C4.
- **Menu → L:** 0x3FB20 (body-link command case 0xD; from 0x3DEAC / 0x3E0AC) with the setting
  0 Off / 1 Auto / 2 Auto + UV/IR: `set_detection` 0x3E384 writes **L+4 = (setting ≠ 0)**, **L+5 =
  (setting = 2)** (L+4 = 0 also clears L+8, L+0xC), then re-resolves the stored byte. So Off is applied
  inside resolve. The setting itself is not touched here (EEPROM is Leica's settings code).
- **Consumers of the resolved byte (ctx+0x451C):**
  - GUI getter 0x3DEE4: property **0xD** = the byte; property **0xC8** = 0x3F45C → 0x3E360 (u16 at
    +0x2A of the lens record from 0x3E2B4 / tables 0xD9008 (0xB8 stride, keyed by code) / default
    0xD9178), << 8.
  - **Shot set-up 0x35620** asks for 0xC8 and 0xD → 0x6E08C(S, …): **S+0x9C = lens byte (MakerNote
    0x310)**, S+0x94 = the 0xC8 value; then 0x3B2DC(job, byte): **job+0x23E = lens byte**, job+0x24E/
    0x250 = 0x3E3A0(byte) (entry focal length, 35 when the entry has none), inside the develop block
    job+0x21C (sent to the Blackfin with cmd 0x25; confirmed below).
  - "Objektiv Name:" service page 0x636B4 → 0x3F478 → 0x3E434.
- **What the body controller gets back** (0x3F064's reply, 0x32 bytes): lens record (0x3E2B4), focal
  (0x3F050 → 0x3E3C0) and OBJ byte (0x3E4D8: entry+0x1C | 0x80 if L+5) are computed from the **raw**
  byte, not the resolved one; only reply+0x31 bit 0 = (resolved ≠ raw). Stock already sends that bit
  set (Detection Off with a coded lens).
- **Blackfin side (core A; core B mirrors it):**
  - job+0x23E = develop-block **0x22** → unpacked by 0xFEB16860 into **cfg+0x58** (0xFF8076BC; 0 for
    review frames). The aperture step job+0x240 = block 0x24 → cfg+0x54.
  - 0xFEB15104 at 0xFEB152C4: `idx = lensmap[cfg+0x58]` (working copy [0xFF800A30] of OBJ's 256-byte
    map). **idx 0 → +0x5E8 = 0, lens shading off**; else (0xFEB155C0) set = apmap[(idx−1) × 11 + cfg+0x54]
    → +0x5EC, model type[idx−1] → 0xFF8009C4. So **the resolved lens byte is what selects the OBJ
    correction.**
  - **UV/IR is not taken from the body link:** 0xFEB152A2 copies cfg+0x5C (develop block 0x30 =
    (P+0x4C & 0xF) == 2, the profile's Lens Detection setting, FINDINGS "Job settings") to 0xFF8009CC
    (= 0x3DC+0x5F0; on change it drops the cached gain map). 0xFEB1283E then copies the working tables:
    lens map 0x614 → [0xA30]; aperture map **F (0x9F4) if 0xFF8009CC = 0, else G (0x9F8)** → [0xA34];
    model types F (0x9FC) / G (0xA00) → [0xA38]. (Raw pointers from parser 0xFEB127CC at 0x3DC+0x614…
    0x634 = lens map, apmap F, apmap G, type F, type G, table F, table G, the two 33-entry tables.)
  - Consequence: Off → resolve returns 0 → lensmap[0] = 0 → no shading, whatever block 0x30 says; Auto /
    Auto + UV/IR pick F / G for whatever lens byte arrives, including a substituted one.
- **job+0x24E / 0x250 (0x3E3A0)** = the entry's focal length, **35 when the entry has none** (entry 0
  "Uncoded" has focal 0) — this goes to the Blackfin (block 0x32 / 0x34; use not traced), not to EXIF.
- **EXIF FocalLength (0x920A)** is written by the JPG EXIF writer 0x6DDAC from S+0x4C (ApertureValue
  +0x44, ISO +0x54, ExposureBias +0x58). S+0x4C is zeroed by 0x6E250 / 0x6E600 (and two twins) and copied
  by 0x3B8F0; no writer found in the shot set-up (0x35620 / 0x28AB4 → 0x6E08C, 0x219F0, 0x3B2DC) or by a
  store-pattern scan. Open: whether stock ever fills it on the M8 (a coded-lens JPG would tell). Lightroom's
  lens-profile choice for Leica uses the MakerNote lens type (0x310), which the resolved byte does fill.
- **Hook candidate (not built):** wrap `resolve` at its 4 call sites (or its entry): if the raw code is 0
  (uncoded) and a lens was picked, pass the picked byte (its code × 4 + the table's frame-line bits)
  instead. Off still returns 0 inside Leica's code; a coded lens is never replaced; the reply to the
  body controller stays computed from the raw byte, so the M16C sees exactly what stock sends.

### `--lens` test builds (2026-12-11; build 2 `bf802d12…` camera-tested, reported 2026-12-13)

Plan, owner's decisions, camera test plan: `docs/LENS_PLAN.md`.
- **Pieces** (`DIAL_LENS_PIECES`, dial = 'lens'):
  - `ev lens` (eviso: m8_infoeviso_lens.s);
  - `ev iso key` / `ev iso held` (unchanged entries);
  - `ev lens timer` (0xEF2B4 → 0x2C658);
  - `lens` (bf_ldrcomp 0x2BAE4: m8_lens.s);
  - `lens page` (bf_checktrans 0x2B4B0: m8_lenspage.s; its only other reference was the registration
    word 0x2DAB0);
  - `lens site 1-4` (the 4 `bl 0x3E56C` → `bl 0x2BAEC`).
- **Test build** `dng --meta --serial --info --dial-ev --red --lens --bia` = **`44b1bf32…`**, i.e. v0.12.0
  (`b84e42a3`) plus these pieces only.
- **Checks:**
  - m8_lenstest 62/0. The wrapper with no pick is identical to stock in 3,072 cases (result, writes,
    calls, registers at resolve's entry); a coded lens with a pick is stock; an uncoded lens + pick =
    stock resolve on the picked byte. The 16-18-21 zoom resolves 0x41 → 0x42 through Leica's zoom path,
    as a coded one would.
  - Key handler as v0.12.0 for every key and state.
  - m8_savetest 77/0, m8_combotest 59/0, m8_evtest 260/0.
- **Camera, 2026-12-11:** flashed `44b1bf32…`, uncoded 7Artisans 35 mm.
  - Startup normal (owner).
  - Frame lines: "In use" behaves as designed (owner: "framelines are good"), so Leica's frame-line
    check works with a pick; no fallback needed.
  - 14 JPG fine+RAW pairs (L1032770-783) with Summicron 35 f/2 picked: MakerNote 0x310 = 0x7A (code 30
    "2.0/35; 11879/11882", frame bits 2) in JPG and DNG alike; m8_metacheck: 18/18 MakerNote tags and
    AsShotNeutral == JPG on all 14. Lightroom shows "Summicron 35 f/2" (expected: the pick names
    Leica's lens, not the mounted one).
  - **Corners:** wall pair L1032788 (Summicron 35 f/2, code 6 "2.0/35; 11310/11311", 0x310 = 0x1A) /
    L1032789 (None), same exposure. JPG corner / centre (R G B): top left 0.32 0.34 0.30 vs 0.25 0.30
    0.29, left edge 0.62 0.62 0.61 vs 0.50 0.55 0.56, bottom right 0.41 0.42 0.40 vs 0.36 0.42 0.44: the
    pick brightens the corners 10-25 % and removes the cyan cast (Blackfin OBJ runs on the picked lens).
  - **Bug: a first pick lags.** Owner: after picking, "In use" stays None until INFO (Camera stats) is
    opened. Cause: the status message 0x3F15C re-resolves only when the stored code differs from the
    mount's (0x3F250: `(stored & 0xFC) == (raw & 0xFC)` → skip); uncoded and nothing applied yet = 0 == 0,
    so nothing calls resolve. Camera stats' body request (0x3E238 → 0x3FFE4, command 0x33) ends in resolve
    on the reply's LensCode (0x401C4) → our wrapper → L+8 changes → 0x3E504 posts 0x2B12 → applied. Once
    a lens is applied the stored code ≠ 0, so later picks (and None) apply on the next status message.
    Shots L1032784-787 (no lens in 0x310) were taken in that state.
  - UV/IR / Off, power cycle: tested on build 2 (below).
- **Test build 2** (fix, 2026-12-11) = **`bf802d12…`** (`build/test-lens2/m8-2_014-lens2-info-dial.upd`):
  only the `lens` piece changes. `lens_step` (still 0x2BB7C) branches to `step_full` (0x2BCA4), which after
  a changed pick makes Camera stats' body request (command 0x33, read; 64-byte reply buffer on its stack;
  0x3FFE4 writes up to +0x3C). Unchanged pick (None + `c`, end of list): no request. Fixed addresses
  (wrapper, vt_lens, neighbour, name_of, ctext) unchanged; 588 of 828 bytes. m8_lenstest 63/0 (stub fills
  0x3C bytes; 76 requests for 76 changes), m8_savetest 77/0, m8_combotest 59/0, m8_evtest 260/0.
  **Flashed and camera-tested (owner, reported 2026-12-13): "all seems to work"**: the pick applies
  without INFO, plus the remaining LENS_PLAN steps (Lens Detection UV/IR / Off, power cycle). No new
  files were sent for this build.
- **Lens page "In use"** reads the resolved byte at [[0xD421C] + 0x95EC] (body-link object
  [0xD421C] + 0x50D0, as the "Objektiv Name" page reaches it at 0x63704).

### D-pad opens the dial pages (`--pad`, 2026-12-13; camera-tested, offered with `--lens` since v0.14.0)

Owner's request: UP / DOWN in shooting mode open the EV page like the first dial click; then everything
works as before (UP / DOWN switch pages).
- **D-pad keys in shooting mode (stock):** `u` `d` `l` `r`. Every key first passes 0x44C64 (called from
  0x44E64), which feeds **`l` / `r` into the service-mode button sequence** (app+0x254A0, FINDINGS
  "Service mode"); any other key resets it (0x40410). Then the switch on key − 0x69 (table 0x44EE0,
  'i'..'v'): `u` has its own table word **0x44F10 = 0x44F8C (ignore)**, `l` / `r` too; `d` (0x64) is
  below the range and falls into the default 0x44EDC (our `b ev_key`, as `c` / `w`). So UP / DOWN are
  ignored in shooting mode and LEFT / RIGHT belong to the button sequence: **only UP / DOWN are used**
  (owner's decision 2026-12-13); LEFT / RIGHT stay stock.
- **Code:** `tools/asm/m8_infoeviso_lenspad.s` = the lens dial pages with `PAD = 1`. ev_held (0x2C454) and
  ev_key (0x2C480) keep their size: their first word branches to `held_pad` / `key_pad` placed after the
  code (`c`, `w`, `u`, `d` → back to the original path, else RETURN 0x44F8C with registers untouched).
  Every code address stays as in the lens build, so the hooks `ev iso key` / `ev iso held` / `ev lens
  timer` and the lens pieces (vt_lens → on_key 0x2C560 etc.) are reused unchanged; only the method tables
  and strings after the code move by 48 bytes (2,476 of 2,492 bytes).
- **Pieces** (`DIAL_LENSPAD_PIECES`, dial = 'lenspad', `--pad` needs `--lens`): `ev lens pad` (eviso) and
  `ev pad up` (0x44F10 → ev_key 0x2C480, region `evup`); the rest as `dial lens`.
- **Test build** `dng --meta --serial --info --dial-ev --red --lens --pad --bia` = **`da3377a6…`**
  (`build/test-pad/m8-2_014-pad-lens-info-dial.upd`) = v0.13.0's `bf802d12` + these changes only.
- **Checks:** `m8_lenstest.py --pad` 69/0 (also m8_savetest 77/0 on this build; m8_combotest 82/0, m8_evtest 260/0 unchanged): vs bf802d12 only eviso + evup differ; in the dial region only
  the 6 words of the two key tests, the new 48-byte block and pc-relative offsets / literals of the moved
  pool (+48); `u` word = ev_key. Key handler, every key in 12 GUI states vs v0.12.0: UP / DOWN exactly as
  the dial's first click where it opens the page ('normal', 'a held'), stock elsewhere (service, Simple,
  `S` held, Leica's own dial window, 0x254A8 / 0x254B0 / 0x169CC8); every other key, LEFT / RIGHT
  included, identical. Page keys, lens step, timer, paint as the lens build.
- **Camera (owner, 2026-12-13):** `da3377a6…` flashed; "The DPad build works fine".
- **v0.14.0** (owner's decision 2026-12-13): only the `--lens` builds get it; `m8patch.py --lens` = dial
  'lenspad'; piece `dial lens pad` = `da3377a6…` in TESTED_PIECES; `--dial-ev --lens` = `cbd50d1c…` (pieces).

## Known 2.024 issue

An [owner report](https://bbs.kakaku.com/bbs/00500711066/SortID%3D19071600/)
describes a flashing red lamp after exposure and no file on the card with
2.024, normal operation with 2.005, recurrence on reinstalling 2.024 and
subsequent use of 2.014. The owner reports Leica recommended main-board
replacement. No prevalence estimate or confirmed cause. The DSP participates
in review and image transfer before the write completes, so a stall there
could look like a card failure. Keep 2.014 as the project base.

### What 2.024 changed (static, 2026-10-27)

- **PXA:** besides build dates, version strings and new lens names, the only code change is
  0xAE8B0: the serial console's line-input routine (backspace 8/0x7F, CR/LF, echo, Ctrl-W 0x17;
  2.024 fixes the raw-mode flag handling and an off-by-one in the Ctrl-W check). Not user-visible.
- **LUTS:** only OBJ (lens table, 2 bytes) and VERSION differ; GAMMA etc. identical.
- **BF lump** = the Blackfin BF561 image: a boot stream for core A (4-byte global header
  0xA00000DE, then blocks {u32 address, u32 count, u16 flags, data}; flags 0x0001 zero-fill (no
  data in the stream), 0x0010 ignore (data in the stream, not loaded), 0x8000 last) followed by
  one for core B (no global header). Parses exactly to the lump end (`tools/bf_split.py`). Core A: L1 code
  0xFFA00000/0xFFA10000, data 0xFF800000, L2 from 0xFEB0E500; core B: L1 code 0xFF600000/0xFF610000,
  data 0xFF400000, L2 from 0xFEB17400. Strings: `V0.13.04` (both), `V2.60R(380)` Jan 16 2008 →
  `V2.60R(383)` May 6 2010.
- **BF differences:** both cores rebuilt. Code 2.014 → 2.024: core A L2 36,068 → 33,406 bytes (now
  three blocks), core B L2 31,626 → 28,234 (two blocks); L1 code shrank by 6 bytes on A and 12 on B.
  Functions (counted by LINK = 0xE800): 327 → 330; 5 byte-identical, 128 with the same length:
  instruction scheduling and relocation make raw function counts a poor measure of behavior.

### 2.024 follow-up with Blackfin disassembly (2026-12-22)

Re-split both checked stock files. Of 29 named leaf payloads, only PXA, BF,
LUTS/OBJ and LUTS/VERSION differ. Verified every loaded BF block against
the inputs to GNU bfin-elf-objdump. Static analysis only.

**SD card and file saving.** Compare the extracted PXA images at load
address 0x20000, since the container offsets differ. The entire range
0x20500 through 0xAE8AF is byte-identical, including the save routine
at 0x3CA58, the image-transfer request at 0x90C40 and the emFile
routines around 0xA6428. Of 531 changed bytes, 284 are in the console
input region 0xAE8B0–0xAEA4B. We found no change to PXA card handling.
This comparison cannot rule out a timing problem, a hardware fault
or a failure upstream of the filesystem.

- [Leica’s release note](https://leica-camera.com/sites/default/files/Improvements%20Firmware%20Updates%202_024%201_202%201_008_en.pdf)
  lists four Summarit-M f/2.4 lenses. PXA 0xD7D90 (72-byte records) adds
  codes 17–20 for 35, 50, 75 and 90 mm and code 54 for Summilux-M 28/1.4
  ASPH 11668. The 50/2 11141 moves from 53 to 41 with an ASPH label.
  Associated 46-byte lens records at 0xD9178 also change. The four new
  Summarits have 0x287 and 0x800 at +42/+44, consistent with f/2.4–16.
- The only OBJ edits move index 19 from mount byte 215 to 167 (file
  offsets 0x113 and 0xE3). No new correction coefficients. The five
  newly filled codes still map to zero for all frame-line variants. In
  2.024 core A, 0xFEB149D2–E2 selects zero for the shading field on a
  zero lookup, and 0xFEB14B0A–1C then skips setting bit 7.
- The new DSP has a distinctive interrupt-entry sequence at 0xFFA00E18,
  0xFFA00F50, 0xFEB175C0 and 0xFEB189F0. An always-taken branch skips a
  load from CHIPID (0xFFC00014). This matches [Analog Devices BF561
  anomaly 05000315, p. 46](https://www.analog.com/media/en/dsp-documentation/integrated-circuit-anomalies/ADSP-BF561_anomaly.pdf#page=46).
  The same sequence is absent in 2.014. This is evidence of a hardware
  workaround, not proof of any camera failure or of the installed chip revision.
- Preserved across builds are ten frame slots, stride 0x1415280 and
  descriptor stride 176 (A 0xFEB1682E → 0xFEB15EBE), the 88-byte fetch
  at frame offset 0x1410F60 (0xFEB16A64 → 0xFEB160CE), and the JPEG
  mode 5 selection (2.024 A 0xFEB1603E). Bit 9 still gates spatial NR
  (A 0xFEB15414 → 0xFEB14B42, B 0xFEB1D2A8 → 0xFEB1C81A). These checks
  do not establish identical image processing or timing.

## Blackfin code (BF lump, 2.014) — research started 2026-12-04

Static only (read the disassembly; nothing patched, no camera). Tools: GNU binutils 2.47
`bfin-elf-objdump` (built into `work/bfin/install/`), `tools/bf_split.py` (blocks),
`tools/bf_dis.py` (functions, callers, constant xrefs; objdump's `P0=0x…` comments give the full
value of each .L/.H pair). Addresses below are Blackfin addresses.

- **Layout:** each core has L1 code (A 0xFFA00000/0xFFA10000, B 0xFF600000/0xFF610000), L1 data
  (A 0xFF800000, B 0xFF400000) and code in the shared L2 (A from 0xFEB0E500, B from 0xFEB17400).
  327 functions with LINK (A 160, B 167). Both cores carry much of the same code, built twice at
  different addresses (17.6 KB of the two L2 blocks byte-identical), including a software float
  library (no FPU): float multiply A 0xFEB101F4 / B 0xFEB193D4 (most-called routine), divide
  0xFEB10108 / 0xFEB192E8, int→float 0xFEB0FF20 / 0xFEB19100. OBJ's float32 tables go through it.
- **Core A main loop 0xFEB13F64** polls the shared word 0xFEB14000 and reads requests from
  0xFF800B44. **0xFEB14100 = the "create file" handler** for the PXA's `BF::CreateFile`
  (FINDINGS "LUT path"): takes the u32 LUT index at request+4, switch over 0..6 (table
  0xFF8001D8), writes the destination address back to request+4, clears one bit of 0xFF800C0C,
  returns 7. **Where each LUT lands:**

  | idx | LUT | Buffer | bit of 0xFF800C0C |
  |---|---|---|---|
  | 0 | GAIN | 0xFEB00000 (L2) | 3 |
  | 1 | GAMMA | 0x0FB16B80 (SDRAM) | 1 |
  | 2 | WREF | 0x0FB96B80 | 2 |
  | 3 | BLEMISH | 0x0FC16B80 | 0 |
  | 4 | OBJ | 0x0FC96B80 | 4 |
  | 5 | (not sent) | 0x0DCDAA00 | none |
  | 6 | LEICA | 0xFEB0C800 (L2) | 5 |

- **LUT pointer tables:** start-up code stores the buffers in a per-core table and calls the
  core's LUT setup (A 0xFEB0FAD8…0xFEB0FC6C → 0xFEB14E38; B 0xFEB18E00…0xFEB18E7A → 0xFEB1CCCC).
  Core B, 0xFF400360…: +0x360 0xFF400B90, +0x364 0xFF500000, +0x368 0x0C8D4000, +0x36C GAMMA,
  +0x370 GAIN, +0x374 BLEMISH, +0x378 WREF, +0x37C OBJ, +0x380 0x0FD16B80, +0x384 0x0FD4EF80.
  Core A: the same at 0xFF8003C0 (GAMMA) … 0xFF8003D0 (OBJ). The setup skips a LUT whose pointer is 0.
- **OBJ in the Blackfin:** parsed by B 0xFEB1B8A4 / A 0xFEB127CC: the 9 header offsets become
  pointers (B 0xFF40099C lens map, 0x9A0 / 0x9A4 aperture maps F / G, 0x9A8 / 0x9AC model types,
  0x9B0 / 0x9B4 tables F / G, 0x9B8 / 0x9BC the two 33-entry tables), the 5 counts are copied to
  0xFF400988 (32, 11, 48, 48, 27). Confirms the OBJ layout read above. **B 0xFEB1C6B2** (called
  twice from 0xFEB1B40A) takes one 27-float set, loops over its **4 records (one per Bayer channel)**,
  rescales the model with float maths (constants 4.0, 1.0; model type 1 has its own branch), then
  **0xFEB1B9D6** builds a gain map from it (model function called through a pointer; map pointer
  at 0xFF4009D8, map size from 0xFF4002F0). So the lens correction is applied **in the Bayer
  domain, per CFA channel**, before demosaicing.
- **Command dispatch (`0xFF800B50`, read by `0xFEB13A4A`):** 12-byte entries
  `{u8 cmd, pad[3], u32 handler, u8 min_len, u8 max_len, pad[2]}` (14 commands):
  `0x00` `0xFEB141BA`, `0x01` `0xFEB14598`, `0x02` `0xFEB14ADE` (PXA `0x90F2C`, end transfer:
  disables PPI/DMA and clears transfer flags), `0x15` `0xFEB14100` (`BF::CreateFile`),
  `0x16` `0xFEB146B6`, `0x17` `0xFEB147D8` (write LUT), `0x18` `0xFEB14930` (close LUT),
  `0x21` `0xFEB144B2` (PXA `0x90C40`, start image transfer for `{slot, type}` → signals
  `0xFF800CC4`), `0x22` `0xFEB1453A`, `0x24` `0xFEB143E0` (PXA `0x90B7C`, review kind 1 →
  `W[P4+8]=2`, signals `0xFF800CCC`), `0x25` `0xFEB1437A` (PXA `0x908D8`, review + AWB kind 0 →
  `W[P4+8]=1`, signals `0xFF800CCC`), `0x26` `0xFEB1425E`, `0x27` `0xFEB14B5A` (PXA `0x90F9C`,
  geometry), `0x30` `0xFEB14BA0`.
  (Note: LUT idx 5 buffer `0x0DCDAA00` is the 320×240 review image written by cmd `0x25` and read
  by PXA `0x908D8`.)

### JPG / DNG / RAW rendering pipeline (static, 2026-12-04)

- **When JPGs are rendered (capture → save timeline):**
  1. **Capture:** the 14-bit raw sensor frame is held untouched in one of **10 Blackfin SDRAM slots**
     (176-byte descriptors at `0xFEB1F43C`, buffers from `0x00000000`, stride `0x01415280` =
     21,058,176 B; initialized by `0xFEB1682E`). Long-exposure `.BIA` dark frames sit in a second
     slot (`slot+0x24`). Full-resolution JPGs are **not** rendered at shutter release.
  2. **Review image + AWB (`PXA 0x3B430` → cmd `0x25`):** before saving a JPG or DNG (and with
     `--meta`, before a RAW), PXA sends cmd `0x25`. Core A worker `0xFEB16600` (waiting on
     `0xFF800CCC`) calls `0xFEB16EA8` → `0xFEB16860(slot, -1)` → `A 0xFFA01388` / `B 0xFF601188`,
     developing the 320×240 review image into `0x0DCDAA00` and computing the per-shot WB neutral
     (`16384/r`, `16384/16384`, `16384/b`), saved back into the slot and returned to PXA (`job+0xD0`).
     (Cmd `0x24` runs `0xFEB16860(slot, -2)` → `A 0xFEB137EC` / `B 0xFEB1C8CC`.)
  3. **On-demand full-res rendering during file save (`PXA 0x3CA58` → cmd `0x21`):** the PXA store
     routine selects the pending file type (`.BIA` `+0x21A`, DNG `+0x150` type 2, JPG `+0x14C`
     type 1, RAW `+0x154` type 0) and sends cmd `0x21` (`0x90C40`). Both Blackfin cores wake their
     transfer workers in parallel (**Core A** `0xFEB16776` → `0xFEB16DFE`; **Core B** `0xFEB18CAC` →
     `0xFEB1EABA`) and dispatch on `[slot+0x54]` (`type`):
     - **`type == 0` (RAW / `.BIA`):** branches to `A 0xFEB16D92` / `B 0xFEB1EA4E`, which **bypasses
       `0xFEB16860` and `0xFEB12332` completely**, marks all rows ready (`0xFEB11E68` / `0xFEB11EA6`
       / `0xFEB11EDA`), and streams the untouched 14-bit sensor buffer directly to the FPGA/PXA.
       **Confirmed: neither `OBJ`, `BLEMISH`, `GAIN` nor dark-frame subtraction runs on `.RAW` files.**
     - **`type == 1` (JPG) and `type == 2` (8-bit DNG):** both cores run `A 0xFEB16860(slot, type)` /
       `B 0xFEB1E51C(slot, type)`: configure ISP parameters (`A 0xFEB15104` / `B 0xFEB1CF98`;
       Core A takes the left half of each strip `0..tiles/2`, Core B takes the right half
       `tiles/2..tiles`, split at `0xFEB15422`), read 88 bytes from `raw_buf + 0x1410F60` (trailing
       row at byte 21,040,992), and enter the tile-based orchestrator **`A 0xFEB12332`** (via
       `0xFEB1565E`, output buffer `0x0DD0CC80`) / **`B 0xFEB1D4F2`**.
- **Blackfin ISP stages (`A 0xFEB12332`, 10-bit enable mask at `[0xFF8003DC]`):**
  - **8-bit DNG path (bit 3 = 0, `0xFEB123B4–0xFEB12498`):** per 64×64 L1 tile: load raw tile
    (`0xFEB11F30`), dark-frame/gain correction (bit 1: `0xFEB0F3B0`), **`OBJ` lens shading**
    (bit 7: `0xFEB0F60A`), **dynamic hot-pixel fix** (bit 6: `0xFEB0F598`; not the BLEMISH list, see "BLEMISH" below), write corrected Bayer tile
    (`0xFEB12082`). PXA's DNG producer (`0x3C6B0` → `0x76A3C`) then does the 14→8-bit companding.
  - **JPG path (bit 3 = 1, `0xFEB124A6–0xFEB12766`):**
    0. *Per-frame setup:* `OBJ` gain-map build/cache (bit 7: `0xFEB135D2` + `0xFEB1283E`), frame init
       (`0xFEB11960`, `0xFEB15964`), transfer start (`0xFEB11E68`). `LUTS_GAMMA` curve index =
       `color_space * 5 + contrast` (`0xFEB15340–0xFEB15354`, confirming the 3×5 GAMMA table layout).
    1. *Load raw Bayer tile* (`0xFEB11F30`) into L1 scratchpad.
    2. *Dark-frame / black / gain* (bit 1: `0xFEB0F29A`).
    3. *`OBJ` lens shading* (bit 7: `0xFEB0F60A`, per Bayer channel).
    4. *Dynamic hot / dead pixel fix* (bit 6: `0xFEB0F598` → detector `0xFFA10D54` → repair `0xFFA105EC`; thresholds from the GAMMA header, not the BLEMISH list — see "BLEMISH" below).
    5. *White balance gains* (bit 0: `0xFEB0F030`, clamped to `0x3FFF` = 16,383 — confirms clipping
       after WB).
    6. *Demosaic pass 1* (`0xFFA13F4E` → `0xFFA03F24`: `0xFFA112E0`, `0xFFA11610`, `0xFFA1179C`).
    7. *Two-scale noise reduction* (bit 9, from `P5+0x34`: `0xFEB0F1EA` → `0xFFA13C24`, `0xFFA13EC6`,
       `0xFEB0FA18`).
    8. *Sharpening-controlled spatial filter* (bit 8, from `P5+0x3C`: `0xFEB0F186`, modes 1–4, e.g. `0xFEB0F93E`
       `[1, 2, 1]` kernel).
    9. *Demosaic completion* (`0xFFA13F8A` → `0xFFA1116C`, linear 14-bit R, G, B clamped to 16,383).
    10. *Color matrix + `LUTS_GAMMA` tone curve + optional downscale* (bit 4: `0xFFA13F12` →
        `0xFFA13474`, dispatching on JPG size `[0xFF8003E8]`: 0 = full-res `0xFFA132A2`, 1 = 3/4
        `0xFFA120EA`, 2 = 1/2 `0xFFA11DA0`, 3 = 1/3 `0xFFA134DA`). Full-res `0xFFA132A2` shifts
        14-bit R, G, B `>>> 3` (to `0..2047`), picks between **two 3×3 `s16` color matrices** from
        `LUTS_GAMMA` (`0xFF800804`, parsed by `0xFEB119B2`) depending on `B <= G` (`0xFFA1336E`) vs
        `B > G` (`0xFFA13418`), multiplies in Q3.13 (`>>> 13`), clamps `[0, 2047]`, and indexes the
        2048-byte GAMMA curve to emit 8-bit `RGB888`.
    11. *RGB888 → packed YCbCr 4:2:2 (`Y0 Y1 Cb Cr`)* (`0xFFA01014`, in-place, BT.601 fixed-point
        coefficients: `0x1323/16384 = 0.299`, `0x2591/16384 = 0.587`, `0x074C/16384 = 0.114`, etc.).
    12. *Tile write-out & strip release:* `0xFEB1213C` writes the tile into `0x0DD0CC80`; at the end
        of each strip band, `0xFEB11EA6` releases the rows to stream through the FPGA (`0x08000000`).
- **PXA JPEG compression (the final stage):**
  - PXA `0x3CF24` writes the EXIF + MakerNote + JPEG header (`0x7370C`) into the 8 MB output ring
    buffer and copies a 512-byte table (`0x027705E0`) into PXA270 internal SRAM (`0x5D000200`). (Unverified: the PXA270's internal SRAM is at 0x5C000000, and no literal 0x5D000000-range address occurs in the image; see "PXA270 chip".)
  - As each 16-row strip of packed `Y0 Y1 Cb Cr` arrives via DMA ch.1 (`0x026F44E0`), the PXA JPG
    producer (`0x3C7FC`) calls **`0x74724` → `0x74064`**, which unpacks `Y0 Y1 Cb Cr` into 8×8 blocks
    in internal SRAM (`0x5D000000`, `0x5D000080`, `0x5D000100`, `0x5D000180`), runs DCT +
    quantization + Huffman coding, commits the JPEG bitstream into the ring buffer (`0x3C500`), and
    kicks the card-writer task. After the last block, PXA sends cmd `0x02` (`0x90F2C`) to stop the
    Blackfin transfer.

### BLEMISH: the defect-pixel map (static, 2026-12-04)

- **Format** (stock `.upd` LUTS/BLEMISH, 250 bytes; parsed by Blackfin A 0xFEB1172A into the
  structure 0xFF800930): +0x10 u16 **count of single-pixel entries** (51), +0x12 / +0x14 / +0x16 u16
  **counts of three 3-word entry types** (0 / 0 / 1 in the stock file), +0x18 u16, +0x1C u16 2646
  (rows), +0x1E u16 3968 (columns), entries from **+0x28**: first the points as **(u16 x, u16 y)**,
  sorted by row: (1980, 15), (69, 26) … (3132, 2627); then the 3-word entries — the stock file's one
  is `(2620, 970, 971)`, so probably line segments (column + row range, or the reverse; meaning
  of each type not traced). Head: u16 0x2345 magic, u32 0xF2, u16 1, u16 2, float32 1647.7 (not
  decoded).
- **Which map is used:** the LUT loader 0x23BC8 tries WREF and BLEMISH first in the archive at
  ctx+0x4210 (the per-camera calibration in flash, FINDINGS "Not in the file": CCD calib, TWOCHAN,
  AWB, WREF, BLEMISH, CCDSNR with their own CRC32), and only if that fails in the `.upd`'s "luts"
  archive. **So each camera uses its own factory map; the `.upd` list is a fallback.** GAMMA, LEICA,
  GAIN, OBJ come from "luts" only.
- **Two different defect fixes in the Blackfin** (corrected 2026-12-04; earlier text called bit 6
  "BLEMISH"):
  - **Static list (BLEMISH), stage bit 5** (set when 0xFF800930 = stage +0x554 was parsed): applied
    only by the **review / AWB develop** (type −1, cmd 0x25): 0xFEB16860 → A 0xFFA01388 → window
    0xFEB1171E + **0xFFA10702(&0xFF800930)** (walks the points, then the three 3-word types), on the
    raw frame itself: 0xFFA01388(review out, slot raw = slot+0xAC, dark-frame raw) points
    descriptor 0xFF80037C (+8) at the **slot's raw buffer in SDRAM** and 0xFF800394 at the .BIA's
    (0xFEB11F0C); for each entry 0xFFA10702 GETs a window (0xFFA136BE, memory DMA 0xFFA13590:
    channels 0xFFC00F00 dest / 0xFFC00F40 source) and **PUTs the repaired window back**
    (0xFFA1370E). So the review / AWB pass (cmd 0x25) **repairs the factory-mapped pixels in the
    raw frame in place**; everything rendered or streamed from that slot afterwards carries the fix.
    Nothing in the full-size tile loop tests bit 5.
  - **Consequence for `.RAW` / our DNGs:** stock firmware saves the RAW before cmd 0x25 runs (why
    `--meta` needed `meta fetch`), so stock and pre-`--meta` RAWs are uncorrected; **`--meta` builds
    run cmd 0x25 before the RAW, so their RAW / DNG files carry the factory BLEMISH fixes.**
    **Evidence (owner's camera, 2026-12-04):** 8 pixels are clear outliers in both pre-`--meta` RAWs
    (L1031901/02, 1/1000 s, ISO 160; e.g. (row 386, col 872) 538-566 vs neighbours ~100). In the
    `--meta` RAWs (L1032101/02, 1/125-1/180 s, ISO 320 — longer and twice the gain, so a hot pixel
    should be brighter) **5 of them read like their neighbours** ((386, 872), (618, 1038),
    (1071, 764), (1970, 3236), (2329, 1175)) and **3 are still hot** ((2345, 3447), (2582, 3799),
    (2621, 3803): ~3-4 × neighbours) → the 5 are in the factory map, the 3 are not.
  - **Repair formula** (points: 0xFFA10702's loop from 0xFFA10C32 skips points within 6 px of the
    window edge and calls **0xFFA105EC**, the same routine as the dynamic fix; the 3-word types go
    to 0xFFA03EAC, not read). On the raw Bayer frame, p = pixel offsets from the defect, h(v) =
    (v + (v < 0)) >>> 1 (halve, rounding toward zero), 16-bit arithmetic:
    up = p(y−2) − h(p(y−3) + p(y−1)), dn = p(y+2) − h(p(y+1) + p(y+3)), gradV = |up − dn|;
    lf = p(x−2) − h(p(x−3) + p(x−1)), rt = p(x+2) − h(p(x+1) + p(x+3)), gradH = |lf − rt|;
    **if gradV < gradH: new = h(up + dn) + h(p(y−1) + p(y+1)), else new = h(lf + rt) +
    h(p(x−1) + p(x+1))**, clamped to 0…16383 — interpolation from the other-colour neighbours (±1)
    plus the mean colour difference of the same-colour ones (±2), along the smoother direction.
    **Checked on the owner's `--meta` RAWs: 8 of the 10 repaired pixels (5 positions × 2 files)
    equal the formula exactly**; the other 2 ((386, 872) in L1032101, (1071, 764) in L1032102,
    isolated pixels, no defect nearby) equal the *horizontal* estimate exactly although gradV <
    gradH. Alternative direction rules fit worse (≤ 5/10). Hypothesis, not checked: those two are
    listed as a 3-word entry type (handled by 0xFFA03EAC, e.g. a 1-pixel column segment repaired
    horizontally).
  - **Dynamic detector, stage bit 6** (+0x578 = 0xFF800954 ≥ 0): full-size JPG / 8-bit DNG tiles:
    0xFEB0F598 → 0xFFA10D54 flags a pixel whose same-colour neighbours all lie outside value ±
    ((c + value) × g >> 8) (thresholds copied from the GAMMA header +0x14C into 0xFF80095C), then
    0xFFA105EC repairs it along the smoother direction (left / right vs up / down gradients). Per
    shot, no list.
- **The RAW save (type 0) runs neither stage itself** (it bypasses every stage, above), but with
  `--meta` the review pass has already patched the listed pixels into the raw frame (above). **Where the map is at run time:** the PXA does not keep it — the LUT loader
  reads it into the shared file buffer, sends it to the Blackfin (buffer 0x0FC16B80, parsed to
  0xFF800930) and releases the buffer. To use it, PXA code would re-read it with
  **0x8D510(0x14DF54 = calibration archive, "BLEMISH", buf, max, &size)** (takes the archive lock,
  directory lookup 0x8D020, reads through the archive's vtable +8; a read only).
- **Writing the per-camera map:** calibration items are C++ objects with a method table each
  (0xEBB48…: 0x20 bytes per item = 2 name pointers, load, 0x9CB90, 0x9CC08, save): item 1
  0x30FB8 / 0x3112C, WREF 0x31368 / 0x31444, **BLEMISH load 0x31594 (reads the calibration
  archive 0x14DF54 into 0x3BE0CF0 via 0x8D510) / save 0x31670 (shared file buffer, then 0x23878
  on the same archive — writes flash)**, next item 0x317D0 / 0x31A28 (CCDSNR?). No direct
  callers: reached through these tables, so the service path that saves a new map (Production
  Test dialog, debug console or USB/PTP) is not traced. Our rules forbid calling the save methods.

- **DNG alternative, desktop-tested 2026-12-04 [tested in Lightroom Classic]:** OpcodeList1
  (tag 51008, UNDEFINED, big-endian) with one **FixBadPixelsList** opcode (id 5, DNG 1.3.0.0,
  flags 1 = optional; params BayerPhase 0 (RGGB at 0,0), point count, rect count, points (row, col),
  rects (top, left, bottom, right), sensor coordinates of the full 3976-wide image) in our
  `m8_wrapdng.py --meta` DNG of L1032101, DNGVersion / DNGBackwardVersion raised to 1.3.0.0.
  Fake defects (a hot and a dead pixel, a dead full-height column, a bright 1600-row partial
  column) were **repaired by Lightroom Classic** (owner's check); the same file without the opcode
  shows them. 80 bytes for 2 points + 2 rects. Generator: `work/dngtest/make_badpixel_test.py`.
  - **LibRaw (rawpy 0.27, LibRaw 0.22.1) ignores the opcode** (opens, no repair).
  - **Apple's RAW engine (sips / Preview / Photos) refuses to open any of our DNGs that carry an
    opcode** (FixBadPixelsList points or rects, optional or required, in list 1 or 3, and
    FixBadPixelsConstant); an empty list opens. So a camera build with this opcode trades
    Preview / Photos support for Lightroom's repair → it would have to be an add-on.
  - Line defects work as one rect each, which Leica's BLEMISH (single pixels) cannot do well.

### Job settings: menu → job → Blackfin stages (static, 2026-12-04)

How the SET-menu image settings reach the Blackfin's stages. P = the active user profile
(settings [0xD4230] + 0x1C + 0x50 × index, index = [+2] unless 0xFFFF, else [+0]).

- **PXA message senders** (256-byte templates, command in byte 0; all go through 0x93050 on channel
  0x177580): 0x90204 cmd 0x01, 0x9030C 0x30, 0x90410 0x15, 0x90648 0x18, 0x90770 0x22 (u16 arg),
  0x907EC 0x26, **0x908D8 0x25** and **0x90B84 0x24** (u16 slot + the 78-byte develop block, 84-byte
  message; reply 0x3D bytes, "r=%d g=%d b=%d"), **0x90C40 0x21** (9 bytes from the caller: slot,
  type), 0x90F30 0x02, 0x90FA0 0x27.
- **The develop block = job + 0x21C, 78 bytes**, built by **0x211E4(settings, job+0x21C)** (called
  from the capture set-up 0x28AB4 / 0x33AB8 after 0x219F0) and sent by 0x3B430 with cmd 0x25. The
  Blackfin's 0x24 / 0x25 handlers (0xFEB143E0 / 0xFEB1437A) copy it unchanged to **slot + 4** (slot
  = 0xFEB1681C(index)); the worker 0xFEB16860 unpacks it into the job configuration at
  0xFF807664 ("cfg"), and 0xFEB15104(cfg) sets up the stages.
- **Field map** (block offset; cfg offset; source; meaning):

  | Block | cfg | Source (0x211E4) | Meaning |
  |---|---|---|---|
  | 0x00 | +0x8 (mode) | P+0x24, P+0x38, P+0x28; 4 in a special mode (0x3694C gains) | white-balance kind (0 / 2 / 3 / 4) |
  | 0x02-0x09 | 0xFF807674… | P+0x3C/0x40/0x44/0x48, or 3 values from 0x3694C | white-balance gains (manual) |
  | 0x0A | +0xC | P+0x28, or 0x21128(settings, P+0x28) | colour temperature (Kelvin item) |
  | 0x0E / 0x10 / 0x12 | | 0xFFFF / 0 / 1 | constants |
  | **0x14** | **+0x38** | **P+0x1A** (1→0, 2→2, else 1) | **colour space** (row of GAMMA: 0 Adobe, 1 sRGB, 2 ECI) |
  | **0x16** | **+0x3C** | **P+0x04** (2 when P+0x2C = 0) | **sharpening** → stage bit 8 when > 0 (review: −1) |
  | **0x18** | **+0x40** | **P+0x2E** | **JPG resolution** → 0xFF8003E8 (size dispatch: full, ¾, ½, ⅓); 0 for review / DNG |
  | **0x1A** | **+0x44** | **P+0x08** (2 when P+0x2C = 0) | **saturation** → colour-matrix pair: 0xFEB11944 picks space × 5 + this |
  | **0x1C** | **+0x48** | **P+0x06** (2 when P+0x2C = 0) | **contrast** → GAMMA curve space × 5 + this (value 5 → index 15) |
  | 0x1E | +0x50 | | → stage area +0x58C |
  | 0x20 | (slot+0x24) | | dark-frame (.BIA) slot, 0xFFFF = none |
  | 0x22 / 0x24 | +0x58 / +0x54 | | |
  | 0x30 | +0x5C | (P+0x4C & 0xF) == 2 | |

  P+0x2C = compression (FINDINGS "Settings"); when it is 0 the three image settings are sent as 2
  (the middle step). Menu stores: 0x4E4D4 (ISO +0x20, EV +0x22, WB +0x24/+0x28/+0x38, compression
  +0x2C, resolution +0x2E), 0x508B0 (+0x04, +0x06, +0x08, +0x10 histogram, +0x1A, +0x1C, +0x4C).
  Names of +0x04 / +0x08 are from their Blackfin use (matrix pair = saturation; the remaining 5-step
  item = sharpening), not from menu texts; confirm with a camera JPG's EXIF Sharpness / Saturation.
- **Stage-enable bits** ([0xFF8003DC], written at the end of 0xFEB15104): starts as bit 0 =
  white-balance value [0xFF8003F0] ≥ 0; bit 5 (BLEMISH list parsed, +0x554 = 0xFF800930) if +0x554 ≥ 0; bit 6 (dynamic hot-pixel fix) if +0x578 ≥ 0; bit 1
  (dark frame / gain) if +0x33C ≥ 0; **bits 3 + 4 (JPG path, matrix + curve) if +0x4 ≠ 0** (JPG, not
  8-bit DNG); bit 7 (OBJ) if +0x5E8 > 0 (set by the lens path); **bit 8 if +0x3F4 = cfg+0x3C
  (sharpening) > 0**; **bit 9 if +0x674 = cfg+0x34 > 0, and cfg+0x34 is a constant: 5 for every JPG,
  0 for review / DNG** (0xFEB169B6). The bit-9 stage runs in the same mode for every JPG,
  with per-shot thresholds. Sharpening Off skips the bit-8 stage.
- **Stage 9 is noise reduction, not sharpening** (static, 2026-12-04). 0xFEB0F1EA (runs between
  demosaic pass 1 and demosaic completion, on the plane descriptors 0xFF80035C/364/36C/374):
  0xFFA13C24 ×2 = 3×3 binomial blur ([1 2 1]/4 horizontally, then vertically, 64×64 u16 tile);
  0xFFA13EC6 = per-pixel |A − B| (a detail / difference map d); **0xFEB0FA18 = edge-adaptive blend**:
  per pixel, if d < K: out = ((K − d)·X + d·Y) >> S, else out = Y (K = +0x678, S = +0x67C) — smooth
  where the local difference is small, untouched at edges; then a second, coarser pass:
  **0xFFA10F6C** low-passes plane 0x374 into plane 0x364 (5 taps two pixels apart, weights
  1-2-2-2-1 / 8, horizontally then vertically, via the scratch buffer at half resolution) and
  **0xFFA00F3C** blends on every other pixel in a checkerboard (start alternates per row): if
  d < T: out(0x374) = ((T − d)·coarse(0x364) + d·orig(0x374)) >> S2, else unchanged (T = +0x680,
  S2 = +0x684; +0x688 / +0x68C are tile geometry from 0xFEB15104). The coarse plane gets the weight
  T − d, so flat areas move towards it and edges keep their value — **confirmed direction**: a
  two-scale, edge-preserving noise reduction. **K, S, T and S2 are per shot**: computed during the review/AWB develop by
  0xFEB10808 from `(1 << [0xFF800968]) × [0xFF800A6C]` × the per-channel WB gains
  (0xFF800706/708/70C) / 16384.0, bit length of each (stored 0xFF800A54-0xFF800A60, copied by
  0xFEB16600 to slot+0x9C…0xA8 and by 0xFEB16860 back to +0x678…). [0xFF800968] looks like the
  ISO gain exponent (0 at ISO 160 … 4 at 2500, as BlackLevel 92 × 2ⁿ; not traced) → the thresholds
  follow the expected noise level. The mode 5 (cfg+0x34) only picks the tile margins (0xFEB15460
  …0xFEB155B0, cases 0-5 combined with sharpening on/off); mode 0 = stage off (Leica's review and
  8-bit DNG paths). Reducing the thresholds could retain both noise and texture. The visual effect is untested.
- **Levers this gives (none tried):** every stage's input is a block field the PXA writes before
  cmd 0x25, so a PXA-side change to 0x211E4's output (or to the block in the job) could pick any
  curve / matrix pair / sharpening step, and the bit-9 constant would need a Blackfin change.

### JPG colour stage: two matrices per Saturation step (static, 2026-12-11)

Research for in-camera picture profiles (docs/RAW_PROFILES.md): is there any colour stage beyond a
3×3 matrix?
- **Matrix data:** `LUTS_GAMMA` 0x1D0-0x3EB = **30 s16 matrices = 15 pairs**, Q13 (8192 = 1.0), in
  the order colour space × 5 + Saturation step (Adobe 0-4, sRGB 5-9, ECI 10-14), each matrix
  row-major camera R, G, B → output R, G, B. Every row sums to 8192 ± 3, so neutrals stay neutral.
  **The two matrices of a pair differ only in their G and B columns, by equal and opposite
  amounts** (e.g. Adobe step 0: row 0 (6680, 5334, −3822) / (6680, −1531, 3043)), so they agree on
  the B = G plane: a seamless, piecewise-linear transform. Higher steps have larger coefficients.
- **Per pixel** (full-size 0xFFA132A2): after `>>> 3` (11 bits) it compares G (plane at P2, matrix
  column 1) with B (plane at P5, column 2): **G ≤ B → the pair's first matrix, B < G → the second**,
  Q13 multiply (`>>> 13`), clamp 0-2047, GAMMA curve. (FINDINGS above said "B ≤ G": the operands
  are G and B, the first matrix covers B ≥ G.) The ¾ / ½ / ⅓ size routines contain no Q13 maths
  themselves; their matrix step was not traced.
- **Where the pair comes from, per shot:** the LUT setup (0xFEB14E38, start-up only, from 0xFEB0FC16)
  calls the parser 0xFEB119B2 with [0xFF8003C0] = the **GAMMA buffer in SDRAM** (0x0FB16B80), which
  stores it at 0xFF8007DC (+ offsets). Per shot, 0xFEB15104 calls **0xFEB11944(0xFF8007DC, space,
  saturation)**: pointer = buffer + offset + (space × 5 + saturation) × stride; the frame set-up
  0xFEB11968 **DMA-copies 0x24 bytes (one pair) from it** (0xFFA13798) to 0xFF800804, read by stage
  10 (0xFFA13F12). So the pair is fetched from the GAMMA buffer for every shot. A re-sent `.LUT`
  (stage 11 path) overwrites that buffer, so **a `.LUT` with changed matrices should take effect on
  the next shot, like its curves** (static; not camera-tested).
- **No other colour stage in the JPG tile loop** (stages above: black/gain, OBJ, hot pixels, WB,
  demosaic, noise reduction, chroma filter, matrix + curve, YCbCr). **The LEICA LUT (idx 6,
  0xFEB0C800, 7,000 bytes) is not colour:** its only users are the LUT handlers and 0xFEB0FC72(raw of
  this slot, raw of the dark-frame slot slot+0x24, LEICA), called by the develop worker 0xFEB16860
  only for the review / white-balance pass (type −1) of a shot with a dark frame; long-exposure
  handling, contents not decoded.
- **Desktop fit with this model** (`tools/m8_profilefit.py`, ΔE00 mean ColorChecker / broad):
  Adobe Camera Standard look, single matrix 2.9 / 4.8 → **pair 2.4 / 4.4**; Capture One generic
  2.5 / 3.5 → **2.2 / 2.9**; UV-IR 2.4 / 3.5 → 2.1 / 3.1. The pair fixes oranges (Adobe: orange
  4.2 → 1.8, orange-yellow 5.9 → 1.9) and light skin (6.1 → 4.4); split computed in camera RGB from
  Adobe's D65 matrix (approximation of the M8's own camera space).

## M16C body controller (M16C lump, 2.014) — read-only research started 2026-12-04

The body controller: metering, lens detection, shutter, top LCD, flash, battery gauge, settings
EEPROM. Chip M30624FG (M16C/62P, 256 KB flash, 20 KB RAM; a forum post names it, and the image fits:
code at 0xC0000-0xFFFFF). **Never changed by this project (CLAUDE.md rule); reading only.**
Tools: `tools/m16c_srec.py` (lump = Motorola S2 records → `work/m16c-2.014.bin`, 53,220 data bytes),
Ghidra's M16C/60 module with `tools/ghidra/M16CPre.java` (seeds the fixed vectors, the 64 variable
vectors at INTB = 0xD4000 and every `ENTER` prologue), `M8Seed.java` (addresses in jump tables),
`M8Listing.java` (text listing, `work/m16c-2.014.lst`). GNU `m32c-elf-objdump -m m16c` is built
too but misdecodes some instructions (e.g. `PUSH.W #imm`, `JSR.A`); use Ghidra.

- **Version string** at 0xC04BC: "M8 Digital Version 2.205 Dec 04 2009,14:32:28 for ID 00".
  Reset 0xFC000; start-up 0xD0000 (`LDINTB #0xD4000`). Debug console with German help texts
  (0xC2109…: top-LCD output, lens number, "PXA-Override-Modus", release, EEPROM read/write, flash
  fire, meter channels, memory peek/poke) and a status printout 0xC84A0 that names the variables.
- **Link to the PXA = SI/O3 as SPI slave** (S3TRR 0x360). ISR 0xC89E8 (vector 9) runs a byte state
  machine (state 0x64A): PXA polls with 0x55; the M16C answers from a queue of 8 outgoing messages
  (0x10A bytes each at 0x656, callbacks) or returns the reply to the last request; frames carry an
  XOR checksum ("Checksum is wrong") and go out by DMA0. Chip-select end = INT0 ISR 0xC8C62, which
  calls **0xC903C(frame, len, reply 0xFAE, &replylen 0x10AE) = the request dispatcher**.
- **Requests** (switch on byte 0, jump table after 0xC905E, 0x00-0x33; reply = [cmd, status, data…],
  status 1 = unknown command, 2 = wrong length):

  | Cmd | Handler | Meaning (PXA sender, FINDINGS "Shutter count") |
  |---|---|---|
  | 0x01 | inline | software reset of the M16C (PRCR, PM0 bit 3) |
  | 0x03 | inline | 56-byte version string (`rver`) |
  | 0x07 / 0x08 | 0xC9862 / 0xC9872 | serial number (0x55E/0x560) / hardware ID (0x54C) (start-up 0x35C68 uses 0x07) |
  | 0x18 | 0xC987C | event, 1 byte (`revent`) |
  | 0x22 / 0x23 | 0xC9522 / 0xC95CA | read / write parameter by id (`rgpara`): read ids 1 Av (0x41C), 2 Tv (0x4FE), 3 0x51A, 4 / 5 state bits, 0x0B battery state 0-4 (0xC9504), 0x0C TempMAX6613 (0x4EA), 0x0E 0x566 |
  | 0x28 / 0x29 | 0xC940C / 0xC9476 | write / read the settings EEPROM (`rwee` 0x3FF0C / `rree`) |
  | 0x31 / 0x32 | inline | **write / read any M16C address** (32-bit address, LDE/STE) |
  | 0x33 | 0xC97AA | body debug data, 29-byte reply (below) |
  | 0x00 0x02 0x04 0x05 0x06 0x10 0x12 0x13 0x30 | various | not yet read (0x06 sets Flags1 bit 6) |

- **Variables** (named by the status printout 0xC84A0): Tv 0x4FE, Sv 0x418, Bv 0x4E0, Av 0x41C,
  BvVf 0x4E2, EvDiff 0x4FC, OverrideValue 0x4FA, TvManu 0x502, TempLogAmp 0x4E8, TempMAX6613 0x4EA,
  Flags1-5 0x2307-0x230B, LensCode 0x2312, SerialNumber 0x55E, HardwareID 0x54C.
- **0x33 reply** (byte offsets): 2-3 0x4E4 (Bv raw), 4-5 Bv, 6-7 0x4E6 (BvVf raw), 8-9 BvVf,
  10-11 0x4EC (temperature raw), 12 TempLogAmp, 13 0x230E, 14 0xC94C8 (port bit), 15 0xC94E2
  (state 0-3), **16-17 Tv, 18-19 Av**, 20 Flags4 bit 2, **21 LensCode**, 22 battery state 0-4,
  **23-26 0x522 (u32: NumExposures)**, 27-28 (0x52A - 0x528) × 256 / 3. The PXA's unpacker 0x3FFE4
  matches (BV intern = Bv, BV extern = BvVf, then a 31-way switch on byte 13). So the Camera stats
  "exposure time" is the body's Tv and the aperture its Av estimate. Tv is written by the exposure
  calculation (0xC54C6, 0xC555A) or copied from TvManu (the dial, 0xC5640), and compared with 0x500,
  0xA00, -0x500 → **Tv looks like APEX × 256 and is the camera's current shutter time** (not a
  stored last-shot value); how often it is recomputed outside a half-press is not read yet.
- **Viewfinder display (static, 2026-12-13).** The viewfinder's LED digits are driven by the M16C itself:
  0xC4696 (called periodically; 0x22F6 counts 0..15 for blinking) picks what to show and 0xC4AC8(char,
  …) sets the segment port pins (0x3E0/0x3E1/0x3E4/0x3E5) per character (0-9, a few symbols, 0xFF =
  blank). There is no display buffer the PXA writes; the PXA can only change the body variables the
  display code reads.
  - **Leica's viewfinder EV mode:** PXA 0x3DE58(obj, 10, on) → 0x3FAB0 → item 10 = body parameter
    **0x10** (0x3F484) → frame `[0x23, 0x10, 0, on & 1]` (command 0x23 = write parameter). M16C handler
    0xC95CA, id 0x10 (0xC9756): **0x230C bit 7 = (on ≠ 0 and Flags1 0x2309 bit 0)**; Flags1 bit 0 is set
    when the meter wakes (0xC67FA / 0xC663C, with the `a` message to the PXA) and cleared when it sleeps
    (0xC66D4), so the request only takes while the meter is on. With 0x230C bit 7 set, 0xC4696 calls
    **0xC45BC**: shows OverrideValue 0x4FA (exposure compensation in 1/256 EV, written by parameter 7 at
    0xC966C, clamped ±0x300) as sign `-` + whole EV + a fraction digit (0 / 3 / 7 for 0, ⅓, ⅔) instead of
    the shutter speed. Bit 7 is not cleared when the meter sleeps: only a parameter 0x10 = 0 clears it.
    Leica sends it from evfastaccess show/hide (0x658B4 → event 0x272B), which never opens on this body.
  - Command 0x31 (write any M16C address) could set other display variables, but that is writing the
    body controller's RAM; not used (CLAUDE.md: never touch the M16C).

## PXA270 chip (Intel datasheet + firmware check, 2026-12-05)

Source: Intel PXA270 *Electrical, Mechanical, and Thermal Specification* (order 280002-006, via
Toradex docs) — electrical / timing data; register-level details are in Intel's *PXA27x Processor
Family Developer's Manual* (not read). Chip: XScale with **Intel Wireless MMX** (64-bit SIMD),
32 KB I-cache + 32 KB D-cache + 2 KB mini D-cache, **256 KB internal SRAM**, CPU clock 104–624 MHz,
four SDRAM banks, six static chip selects, LCD controller, SD/MMC, 3 SSP, 2 I²C, 3 UARTs, USB
client/host/OTG, keypad interface, Quick Capture camera interface.

- **Internal SRAM is in use:** the LCD driver (0x9617C / 0x962EC, "LCDHW", 320 × 240) places the
  LCD controller's DMA descriptors at **0x5C007000 / 0x5C007020 / 0x5C007220**; the framebuffer may
  live there too (320 × 240 × 3 = 230,400 bytes fits in 256 KB; not traced). So it is not free space
  for new code. No literal in the 0x5D000000 range occurs in the image (the JPG-encoder SRAM
  addresses in the pipeline section above come from another tool and are unverified).
- **CPU clock (corrected 2026-12-05: the PXA image does set it):** CCCR 0x41300000 is built with
  `mov #0x41000000; add #0x300000`, not loaded as a literal. **0x8E6A4** (memory-controller refresh
  0x48000004, CLKCFG 2 = frequency change, PWRMODE, then **CCCR = 0x210**, waits for it to read
  back, then **CLKCFG = 0xB** = turbo + frequency change + fast bus) and **0x8E7A4** (refresh,
  CLKCFG 8, PWRMODE 1, CLKCFG 9 = turbo + fast bus). CCCR 0x210: L = 16 → run 16 × 13 MHz =
  **208 MHz**, 2N = 4 → **turbo 416 MHz**; fast bus → system bus 208 MHz, SDRAM 104 MHz (the chip's
  maximum). Selector **0x8EA8C(mode)**: mode ≤ 1 → full change via 0x8E840 (table 0x8EA84 /
  0x8EA88 = 0x8E7A4 / 0x8E6A4); 2 → CLKCFG 8 (turbo off, **208 MHz**); 3 → CLKCFG 9 (turbo on,
  **416 MHz**); callers 0x24248 (start-up, mode 0 / 1) and 0x281F4 (parses a number with
  0xBCD40, probably a debug command). **So the core most likely runs at 416 MHz** (both start-up
  routines end with turbo on) and can drop to 208 MHz; which mode normal shooting uses is not
  traced. The PXA270 is rated to 520 / 624 MHz depending on speed grade (fitted grade unknown) —
  raising CCCR is not planned (stability, SDRAM / flash timings, heat near the sensor).
- **Coprocessor access is not set in the `.upd`:** no CPAR write (`mcr p15, 0, …, c15, c1`) in
  the PXA image → RedBoot sets it; whether Wireless MMX is enabled is unknown. Using Wireless MMX
  would also need a change to the "ARMv5TE only" rule.
- **Quick Capture is not used:** the image arrives from the FPGA by plain DMA from nCS 0x08000000
  ("Pixels" above).
- Not in this datasheet but worth reading in the Developer's Manual for UI work: LCD overlays and
  hardware cursor.

## Debug shell and USB (static, 2026-12-05)

- **Debug shell = serial console on the PXA's FFUART**, not USB: the eCos serial-driver entry at
  0xF123C holds the FFUART base 0x40100000 and interrupt 22 (FFUART's IRQ). The 94 debug commands
  (`tools/m8_reclaim.py` lists them with their help texts) print with printf to that console or
  read / write card files (`screenshot`, `writejpgipp`, `encode`, `fb`, `readbmp`); `broff` =
  "disable serial byte receiver". `dbg` / `lsdbg` switch debug-output flags (names next to each
  other in the image: `usb`, `blackfin`, `fcint`, `dr`, `ptpint`; `ptpint` is such a flag, not a
  command). On a production M8 the FFUART is presumably internal test pads (not located). Other
  0x401/0x406/0x407 "addresses" found in the image are double-precision constants (4.0, 128.0,
  256.0), not UART / USB registers.
- **USB = external Hi-Speed device controller at 0x60000000**: `usbdump` (0x29920 → 0x808EC) prints
  Address, Mode, Int-Cfg, Int-En, EP-Index, Ctrl-Fn, Buffer-Len, Buffer-Stat, EP-MAX-Size, EP-Typ,
  Interrupt and Chip Id — the register set of an **NXP / Philips ISP1581 / ISP1582 USB 2.0
  Hi-Speed controller** (identified from the register names, chip ID not read). Used for picture
  transfer ("PTP compatible Protocol", "Leica Camera AG"). `usbdump` also prints **"Interrupt
  Protocol not available in Release"** → a USB debug / data channel existed in development builds
  and was left out of the release firmware.
- **No stock debug command sends data to a computer over USB.** Options for a PC link: the FFUART
  console (needs opening the camera, pads not located; gives the whole shell with no firmware
  change) or a new read-only PTP vendor operation (firmware piece; PTP handler not yet located —
  PTP opcodes like 0x1001 are not ARM immediates, so they are in literal pools or built in steps).

## Next project: in-camera 14-bit DNG (idea) — full plan in `docs/DNG_PLAN.md`

RAW dump (per m8raw2dng2 docs/PROCESSING.md): 21,049,052 bytes = 54 header u16 + 2,647 rows ×
3,976 u16 (3,968 active + 8 padding), little-endian, 14-bit. Plan: overwrite the first 8 bytes
with a TIFF header, append a ~2 KB IFD after the pixels (StripOffset 108, width 3976, DefaultCrop
hides padding), constant tags (WhiteLevel 16383, BlackLevel 92, CFA, M8 colour matrices copied
from a real M8 DNG, UniqueCameraModel "M8 Digital Camera"), AsShotNeutral from a WB-preset table,
per-shot EXIF from the camera's JPG metadata. No pixel processing. Code must fit in reclaimed
debug-command space, target ARMv5 ARM mode, no VFP. Test in a Unicorn harness before flashing.

## Tooling notes

- Ghidra could not be downloaded in the cloud workspace; analysis used Capstone.
  On the Mac, Ghidra (ARM:LE:32:v5t, base 0x20000) would speed up the DNG work.
- Reference: Alex Hude, "How to Hack an Expensive Camera…" (M8 PWAD format, M240 work).

### JPG Fine compression and noise thresholds (2.014, 2026-12-18)

Reproduce with the developer environment. The tool reads the main JPEG headers and
stock update. It does not decode or recompress the photos.

    work/venv/bin/python tools/m8_jpgstudy.py firmware/stock/m8-2_014.upd fromcameraimports/*.JPG

**Measured compression.** All 23 camera JPEGs (3936×2624, nine ISO 160, nine ISO 320,
five ISO 640) use 4:2:2 sampling and the same luma and chroma quantizers. All 128
entries match quality 97 exactly. This describes the tables, not a percentage of
quality retained. Increasing quality cannot restore horizontal chroma samples or
detail lost earlier. No JPG Basic or ISO 1250/2500 conclusion from this sample.

- PXA 0x73668 reads encoder context +0x1534. 0x71F64 passes quality and base
  tables (0xE1744 luma, 0xE1704 chroma) through 0x75730 to 0x75700.
  0x756AC scales Q ≥ 50 by 200 − 2Q, otherwise floor(5000/Q). 0x75644
  computes floor((base × scale + 50)/100) clamped to 1…255. The model matches
  Pillow's generated tables at every integer quality 1…100. The 512-byte table at
  0x027705E0 is separate (0x3BF7C initializes signed offsets starting at −128).

**Noise reduction, static trace.** Blackfin A 0xFEB119B2 saves the GAMMA pointer
at 0xFF8003DC + 0x400. 0xFEB11A56 reads a little-endian word at GAMMA + 0x1CC
(stock 40) and 0xFEB11A72 stores it at 0xFF800A6C. This precedes the matrix
pairs at +0x1D0. The Standard v2 trial changes only a curve, leaving this word intact.

- 0xFEB10846 uses this word times 2 raised to the exponent at 0xFF800968.
  0xFEB151A2 copies cfg +0x50 to that exponent from the job field at block
  +0x1E, clamped to 0…4 by 0xFEB16A2E–60. The ISO mapping remains inferred.
- For each gain, model the positive input as floor(seed × 2^exponent × gain / 16384).
  The shift is at least 1 and otherwise the bit length of that input minus one
  (subtract before counting bits). 0xFEB10930–5A sets K from the gain at
  0xFF800708 and T from the larger shift for 0xFF800706 and 0xFF80070C.
  Each threshold is 2 raised to its shift. This is a model of the arithmetic,
  not a measurement of live thresholds.
- At unity gain and exponent 0, 40 and 36 both yield 64. Both 32 and 20 yield
  32. Different gains can move the two passes across different boundaries.
  The constant mode 5 is not a linear strength control. The header word is a
  candidate for a data-only experiment. Other uses and camera behaviour remain
  unverified. Keep the v2 baseline and compare matched exposures before attributing
  any texture loss to this stage.

### Private Standard v2 spatial NR bypass (2026-12-18, ISO 160 camera test)

Verify offline with `work/venv/bin/python tools/m8_nrofftest.py` with the exact Standard v2
file from [the curve trial](RAW_PROFILES.md#srgb-standard-v2-trial-2026-12-17).
Output SHA-256 is `e0fac93100f70bd30355027e8e0a0016f2e579869cfafe669f628948bec9808b`.

Only file offsets 0x10640B and 0x1164B9 change (4A → 4C). Disassembly of the
output confirms BITCLR in place of BITSET for bit 9 at A 0xFEB15414 and B
0xFEB1D2A8. This keeps mode 5 tile geometry. The checks at 0xFEB125F4 and
0xFEB1B6CC should skip the two-scale filter on both halves. Bit 8, hot-pixel
repair and dark-frame processing are unchanged. The owner reported normal camera operation after installing the trial.

The PXA updater calls 0x21E04 at 0x22EA4 to replace the blackfin flash entry
(delete 0xAFA34 and write 0xAFBB0). Stock 2.014 and Standard v2 contain identical
BF bytes. Replacing the trial BF lump with stock reproduces v2 exactly offline.
SD rollback requires a functioning updater. Recovery from a Blackfin startup
hang is unproven. JPG Fine also uses the modified stage, so switching out of
JPG fine+RAW is not a workaround for this trial.

**First field check.** L1032936–39, four daylight JPG fine+RAW pairs at ISO 160,
sRGB, normal contrast. All four 3936×2624 JPEGs decoded fully, with 4:2:2 sampling
and Q97 tables. RawPy read all four Bayer arrays with white level 16383 and
black level 92. With v2 included as a candidate alongside Leica Standard,
the half-size curvesim midtone fit favoured v2 in all four pairs.

Mean absolute RGB step between columns 1967 and 1968 was 9.16, 7.08, 3.44
and 9.15 levels respectively. The median at eight nearby boundaries each
side (16-pixel spacing) was 9.48, 6.88, 4.02 and 10.38. No obvious center
discontinuity in this check. It cannot exclude local artifacts or prove the
filter was skipped. No matched NR-on exposure or higher ISO trial yet.

### Sharpening sweep with spatial NR off (2026-12-18)

L1032942–46, 3936×2624 JPEG, ISO 160, 1/360 s, AWB, normal contrast and
saturation, Q97 4:2:2 throughout. Labels assume the planned order. EXIF Sharpness
groups the first two as soft (1), middle as normal (0), last two as hard (2).

| Frame | Setting | Sky variation | Grass variation | Skyline step | Sky-side excess |
|---|---|---:|---:|---:|---:|
| 2942 | Off | 0.74 | 4.64 | 27 | −1 |
| 2943 | Low | 1.31 | 7.73 | 37 | 0 |
| 2944 | Standard | 1.94 | 11.79 | 50 | 2 |
| 2945 | Medium High | 2.40 | 15.26 | 63 | 6 |
| 2946 | High | 3.28 | 16.94 | 72 | 7 |

All units are 8-bit Pillow L levels. Variation is the standard deviation of
horizontal first differences in sky (x 1400–1799, y 380–639) and a 300×300
grass region centered on (2030,2060) in 2944, registered by local phase
correlation. Grass includes texture and noise. For the skyline use columns
280–2859 shifted by +85/+170/0/−96/+14. Take the first crossing below 145
from y=950 to 1429, requiring y>1000, smooth bright sky at −35…−11 (SD<6,
mean>165) and mean below 115 at +1…+5. Report median steepest single-pixel
drop from −7 through +2, and median peak at −10…−1 minus peak at −25…−16.
Over 1,700 columns qualified per frame. Larger steps indicate increased edge
contrast. Framing, AWB, scene motion and single exposures limit conclusions
about true resolution. Low is worth trying before changing firmware.

### Native JPEG Noise Reduction menu trial (2026-12-18)

Historical Standard v2 prototype, never flashed. The current test script
reproduces the stock-curve build below. To check assembly and run Unicorn,
use ARM clang and GNU bfin-elf binutils in `work/bfin/install/bin`.
Output `build/test-nr-menu/m8-2_014-standard-v2-nr-menu.upd` differs by
409 bytes from Standard v2 and has SHA-256
`e94fdbe711e65c85f156cb95149b379990a81db81b62d2a6ebf6a12b90be6832`.

- PXA 0x52FD0 attaches one native 224-byte row/popup pair after Contrast
  on menu load. The English label uses the built-in Off/On choices. A null
  allocation leaves the original list intact. 0x524B0 intercepts commits
  for this row only. Assumes a single menu instance and zeroed reclaimed
  ldimg RAM at 0x153210 (row pointer) and 0x153214 (choice). Default Off
  on cold boot, no EEPROM or profile storage.
- PXA 0x214A0 puts the choice in the upper byte of sharpening for the
  next JPEG job, preserving the lower byte. Both Blackfin cores split those
  bytes and temporarily encode mode as 5 + 256 × choice. Setup saves that
  value in R4, restores mode 5 before geometry processing and uses R4 >> 8
  to gate the bit 9 spatial filter. The zero-mode override clears R4 too.
  Review and DNG paths retain mode zero. No edits to hot-pixel correction,
  long-exposure subtraction or the Standard v2 curve.
- Unicorn tested allocation failure, navigation, cancel, On, Off, menu
  reload, native sharpening commit and 90 develop packets against v2
  (six compression values × five sharpening levels × three selections).
  Display, locks, notifications and peripheral I/O are stubbed. Reassembled
  and disassembled the eight Blackfin patch sites. No DSP execution test.
- Camera checks still needed. Confirm menu scrolling, switching Off → On
  → Off between matched JPEGs, playback, DNG-only and DNG+JPEG, and cold
  boot default. Compare fine texture, dark areas and the image center seam.
  The previously camera-tested forced-Off image changed only two bytes.
  This trial also modifies the main processor. Recovery by SD requires a
  working updater and cannot be assumed.

### JPEG NR on hold pending further testing (2026-12-29)

The owner reported unusual camera behavior and display bands during menu
navigation on the sensor diagnostic trial. That trial shared the v0.15.0
Blackfin code and added a new INFO page. The cause remains unresolved.
Use the v0.14.0 INFO + dial + lens baseline (`da3377a6…`) with stock Blackfin
code. The patcher rejects `--nr-menu`. Both NR test tools retain offline
checks only. The following builds and measurements are historical.

### NR menu with Leica JPEG curves (2026-12-18)

The offline test `tools/m8_nrmenutest.py` starts from stock 2.014 and
rebuilds the v0.14.0 INFO + dial + lens base. It no longer needs Standard
v2 or a Capture One file. The earlier curve experiment remains available
in `tools/m8_standardtest.py`.

Output `build/test-nr-menu-stock/m8-2_014-stock-curves-nr-menu.upd` has
SHA-256 `afc504f70ac6f19bda175762de352e51efc22445e676da6748564ef9d6880973`.
The entire LUTS section matches stock. Only 1,786 bytes differ from the
previous NR menu image, all in the sRGB Standard curve. The PXA menu and
90 packet checks passed again. Blackfin verification remains static only.
The following hardware test covers this exact image. The v0.15.0 public
patcher originally produced it using the
frozen ARM and Blackfin instructions in `tools/m8_nrmenu.py`. The developer
test reassembles both sources and checks them against those bytes.

### ISO 640 menu trial on camera (2026-12-18)

Three JPEG + RAW pairs following the stock-curves menu build. Assumed
Off → On → Off from the planned sequence. The JPEGs report ISO 640,
1/90 s, manual WB, Sharpness 1 (soft group), 3936×2624, 4:2:2 and the
same Q97 quantization tables. All six images decoded.

| Frame | NR | JPEG bytes | JPEG shadow | JPEG backdrop | RAW shadow | RAW backdrop |
|---|---|---:|---:|---:|---:|---:|
| L1032948 | Off | 4,467,422 | 2.75 | 2.93 | 48.30 | 197.85 |
| L1032949 | On | 2,367,303 | 0.86 | 1.03 | 48.43 | 195.82 |
| L1032950 | Off | 4,480,225 | 2.75 | 2.91 | 48.39 | 194.80 |

Population SD of horizontal first differences. Use x,y,width,height
(2800,640,680,780) on the dark wall and (1700,940,512,200) on the lit
backdrop. Pillow L in JPEG levels, rawpy raw_image_visible even rows
and odd columns in native counts, differenced as floating point. The
sensor grid has different margins. Both regions stay in smooth areas.

Relative to the mean of the Off frames, JPEG variation fell 69% and 65%
respectively with NR On. RAW shadow variation spanned less than 0.3%.
The median steepest luminance drop across the left box edge was 29, 27,
29 levels over 100 rows starting 70 px below the front top edge. Framing
shift and focus limit fine-detail conclusions. Strong evidence of reversible
JPEG smoothing. This does not establish absence of all RAW processing.
