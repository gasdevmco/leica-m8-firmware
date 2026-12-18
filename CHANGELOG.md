# Changelog

Versions of this project (not Leica firmware versions). Every build is for Leica M8 firmware **2.014**.
Hashes are the SHA-256 of the file `m8patch.py` writes; if yours differs, don't flash it.

## v0.15.0 — 2026-12-18

**MENU → Noise Reduction** adds an Off/On choice below Contrast. Off skips spatial
filtering on the next JPEG. On restores Leica’s filter. The choice resets to Off on
cold boot. Sharpening stays independent and all 15 original tone curves are intact.

Build from your own Leica M8 2.014 update file with Python 3.

```sh
python3 m8patch.py ~/Downloads/m8-2_014.upd --info --dial-ev --lens --nr-menu
```

Only this combination offers the experimental menu. Omitting `--nr-menu` reproduces
the corresponding v0.14.0 build. All six previous builds are unchanged.

**Camera test, 2026-12-18.** At ISO 640, shadow variation in one patch fell 69% in
the middle JPEG of an Off → On → Off sequence and returned to baseline in the third.
RAW variation in that area stayed within 0.3%. The three JPEGs measured 4.47, 2.37
and 4.48 MB with identical compression tables.

**SHA-256 of the camera-tested output**

`afc504f70ac6f19bda175762de352e51efc22445e676da6748564ef9d6880973`

This option modifies the main processor and both Blackfin cores. Flashing carries
risk and recovery requires a functioning updater. No Leica firmware is distributed.

## v0.14.0 — 2026-12-13

- **With `--lens`, UP/DOWN on the D-pad also open the dial pages** in shooting mode, on the exposure
  compensation page, like the first click of the dial; on the page they switch pages as before.
  LEFT/RIGHT stay as in stock (they are part of the hidden service-mode button sequence).
- Only the `--lens` builds change (owner's decision); the four builds without `--lens` are byte-identical
  to v0.12.0 / v0.13.0. `--info --dial-ev --lens` (`da3377a6…`) was flashed and camera-tested.
- Developers: `tools/asm/m8_infoeviso_lenspad.s` (the lens dial pages with `PAD = 1`), piece `dial lens pad`
  (`m8_dngpatch … --dial-ev --red --lens --pad`; new: the `u` switch-table word 0x44F10), `m8_lenstest.py --pad`.

| Build | SHA-256 | On a camera |
|---|---|---|
| the build | `cde20bdb5545db8ed57a423026cebfe9bfe4f93beca70cdcec02f7deb642d75f` | pieces |
| + `--info` | `a13c79b5b4a884849325296cdfa181a1336746699a8025cef73217fe49343890` | pieces |
| + `--dial-ev` | `e3e8d213bc27a1d089bed2f3e18b68133d31d4ee0554b5a5e45d569f383d4591` | pieces |
| + `--info --dial-ev` | `b84e42a32c0e774918602e1caf1b466329129f0566726c7af16a0627702b51ed` | exact file (2026-12-11) |
| + `--dial-ev --lens` | `cbd50d1c17f32624600ab1f9601cf724aab37a0163483dff9bfd7ff339845274` | pieces |
| + `--info --dial-ev --lens` | `da3377a6ef5fdac453e5a531407b664b9cb9e4bdec98a75f01eae96ba3e965f9` | exact file (2026-12-13) |

## v0.13.0 — 2026-12-13

- **New add-on `--lens` (with `--dial-ev`): manual lens choice for uncoded lenses**, like the M9's.
  A third dial page (DOWN from ISO) picks a lens from Leica's own table; the camera then treats an
  uncoded lens as that lens: Leica MakerNote lens type in the JPG and the DNG (Lightroom's lens
  profile), and Leica's JPG vignetting / cyan-corner correction (Auto + UV/IR selects the UV/IR set).
  "In use" shows what the next shot gets. A coded lens always wins, Lens Detection Off ignores the
  pick, Leica's frame-line check stays on, and the pick is cleared at power-off (nothing is saved).
- `--info --dial-ev --lens` (`bf802d12…`) was flashed and camera-tested (author's M8, uncoded 7Artisans
  35 mm with Summicron 35 f/2 picked: lens in the files, JPG corners 10–25 % brighter without the cyan
  cast). An earlier test build (`44b1bf32…`, not offered) applied a first pick only after INFO was opened.
- The four builds without `--lens` are unchanged from v0.12.0.
- Developers: `tools/asm/m8_lens.s` (wrapper over Leica's resolve 0x3E56C, list logic; in `bf_ldrcomp`),
  `tools/asm/m8_lenspage.s` (the page; in `bf_checktrans`), `tools/asm/m8_infoeviso_lens.s` (the dial
  pages with a third page), piece `dial lens` (`m8_dngpatch … --dial-ev --red --lens`),
  `tools/m8_lenstest.py`; plan and test record in `docs/LENS_PLAN.md`, FINDINGS "Lens byte path in the PXA".

| Build | SHA-256 | On a camera |
|---|---|---|
| the build | `cde20bdb5545db8ed57a423026cebfe9bfe4f93beca70cdcec02f7deb642d75f` | pieces |
| + `--info` | `a13c79b5b4a884849325296cdfa181a1336746699a8025cef73217fe49343890` | pieces |
| + `--dial-ev` | `e3e8d213bc27a1d089bed2f3e18b68133d31d4ee0554b5a5e45d569f383d4591` | pieces |
| + `--info --dial-ev` | `b84e42a32c0e774918602e1caf1b466329129f0566726c7af16a0627702b51ed` | exact file (2026-12-11) |
| + `--dial-ev --lens` | `e4c3cbb99d9cd435647a29003cd17f65cb9fb6df56a0049e66fb3a5a00a69596` | pieces |
| + `--info --dial-ev --lens` | `bf802d12ca51b0f64fa7e3375588420e45176cfb132e33c753c9645d816c6bb7` | exact file (2026-12-13) |

## v0.12.0 — 2026-12-11

- **The DNG carries the body serial number** in the standard tags BodySerialNumber (EXIF) and
  CameraSerialNumber (DNG), as Leica's own DNG mode writes the latter. Lightroom shows Make, Model and
  Serial Number. Before, the serial was only inside the Leica MakerNote, which most software doesn't read.
- Part of every build, not an add-on. `--info --dial-ev` (`b84e42a3…`) was flashed and camera-tested on
  2026-12-11; the other three builds are made of camera-tested pieces. Only the DNG writer changed.
- Developers: `tools/asm/m8_dngserial.s` (the `--meta` code + a `serial` step), pieces `serial`,
  `serial code` (`m8_dngpatch … --meta --serial`), `m8_wrapdng.py --meta --serial`, savetest serial cases.

| Build | SHA-256 | On a camera |
|---|---|---|
| the build | `cde20bdb5545db8ed57a423026cebfe9bfe4f93beca70cdcec02f7deb642d75f` | pieces |
| + `--info` | `a13c79b5b4a884849325296cdfa181a1336746699a8025cef73217fe49343890` | pieces |
| + `--dial-ev` | `e3e8d213bc27a1d089bed2f3e18b68133d31d4ee0554b5a5e45d569f383d4591` | pieces |
| + `--info --dial-ev` | `b84e42a32c0e774918602e1caf1b466329129f0566726c7af16a0627702b51ed` | exact file (2026-12-11) |

## v0.11.0 — 2026-12-11

- **Fixes a hang after long exposures ([#8](https://github.com/gasdevmco/leica-m8-firmware/issues/8)).**
  In JPG fine+RAW, a long exposure also writes a `.BIA` dark frame. Pressing PLAY right after it could
  show only the `.BIA`'s file name, and the next key press hung the camera until the battery was taken
  out. PLAY now skips `.BIA` files as it skips `.RAW` files and shows the JPG. This is Leica's bug
  (stock firmware only writes `.RAW`/`.BIA` in service mode). Issue #7 was probably the same bug.
- The fix is part of every build, not an add-on. `--info --dial-ev` (`107ee469…`) was flashed and
  camera-tested on 2026-12-11. The other three builds are made of camera-tested pieces.
- Developers: `tools/asm/m8_biaskip.s` (`skip_raw`, over the unused `bufstat` debug command), pieces
  `bia skip`, `bia walk 1-4`, `bia count` (`m8_dngpatch … --bia`); FINDINGS "`.BIA` in PLAY" has the
  analysis and an emulator run of Leica's playback-list code.

| Build | SHA-256 | On a camera |
|---|---|---|
| the build | `ec0db58753244d3e4d0f1bcbb22dce036a0e1827f6c3eb981ee734926ea875d0` | pieces |
| + `--info` | `3eaa14d65ce6f0020ca4204010c329423b23589a55a9de42700f01a67d96088d` | pieces |
| + `--dial-ev` | `a8d619ab2aab4d81ca9096fc0d0e93b05ea9823cb06f2db453e5781accc43e60` | pieces |
| + `--info --dial-ev` | `107ee4691e64b9b9f56efb9ef23b88f617975a991b80ca9b9adc4e289b75200e` | exact file (2026-12-11) |

## Camera back — 2026-12-05

The author has the camera again. **v0.10.0 `--info --dial-ev` (`4cefacf1…`) was flashed and works**
("everything looks good"), so the Leica-red dial colour is now camera-tested and every v0.10.0 build
is made of camera-tested pieces. No build changed; only the status column of v0.10.0 below is out
of date (`--info --dial-ev`: exact; `--dial-ev`: pieces).

## Project reopened — 2026-12-01

The repository is no longer archived. Nothing changed in the builds and nothing new has been tested
on a camera: **v0.9.0 is still the last camera-tested version**, and v0.10.0's red dial colour has
still not been flashed.

## End of project — 2026-11-08

The author sold the camera; the project is finished and the repository archived. **v0.9.0 is the
last version tested on a camera**; v0.10.0's red dial colour was never flashed. Nothing changed in
the builds.

## v0.10.0 — 2026-11-07

- **The dial pages use Leica red** instead of amber: the selected ISO cell (with white text) and the
  exposure compensation value and marker when not 0.
- Only the colour changed (four words of the dial code; checked by `m8_combotest`). This colour
  change has not been flashed on its own (owner's decision); the same code in amber is
  camera-tested as v0.9.0's `796ecbc6…`. The two builds without `--dial-ev` are unchanged.
- Developers: `tools/asm/m8_infoeviso_red.s` (sets `RED`), pieces `ev red` + the `ev iso` hooks,
  `m8_dngpatch … --dial-ev --red`; `m8_dngpatch.WAIVED_PIECES` records the waiver and the words
  allowed to differ.

| Build | SHA-256 | On a camera |
|---|---|---|
| the build | `9b9a489a0decff5bc1a52ba8ff2b4574a608ae7a8fa1bc41fc6bfa9a49c02c04` | pieces |
| + `--info` | `624448c6190de500028e4c583993cf9047c791504e5f9bc4c45a31b79af42af8` | pieces |
| + `--dial-ev` | `89fbcc00674f69524b9460fa0e47659c4ff5f422767d3f9d1f4dff3436368f21` | pieces, red not flashed |
| + `--info --dial-ev` | `4cefacf137a8013c69d0400a1393d3667f369fdfa4e601ecb38dd3a55286376b` | pieces, red not flashed |

## v0.9.0 — 2026-11-06

- **`--dial-ev` now does ISO too.** The first dial click only opens the exposure compensation page
  (a bumped dial changes nothing); further clicks change it. UP/DOWN switch to an ISO page (AUTO,
  160, 320, 640, 1250, 2500 in two rows) and back; the dial changes the page shown. ISO is changed
  the way the SET menu changes it, and the viewfinder's shutter speed follows at once.
- `--info --dial-ev` (`796ecbc6…`) was flashed and camera-tested as that exact file on 2026-11-06.
  The two builds without `--dial-ev` are unchanged.
- Developers: pieces `ev iso` (region `eviso` 0x2C038-0x2C9F4, four adjacent unused debug
  commands) + hooks, `tools/asm/m8_infoeviso.s`; `m8_dngpatch … --dial-ev --iso`. The wake-only
  version (`--dial-ev --wake`, `m8_infoev_wake.s`) and the v0.8.0 dial stay buildable.

| Build | SHA-256 | On a camera |
|---|---|---|
| the build | `9b9a489a0decff5bc1a52ba8ff2b4574a608ae7a8fa1bc41fc6bfa9a49c02c04` | pieces |
| + `--info` | `624448c6190de500028e4c583993cf9047c791504e5f9bc4c45a31b79af42af8` | pieces |
| + `--dial-ev` | `c40539668a39a3dffaaf3d57a5f85d6e17630c4f25bdadae1b2f6e80e2d1762d` | pieces |
| + `--info --dial-ev` | `796ecbc676cd184899126de2b8eb4ceb5eb0b32d4d4cb57ddcf9480f4499ab44` | exact file (2026-11-06) |

## v0.8.0 — 2026-11-06

- **Simpler: one build, two add-ons.** The persistent RAW menu, the in-camera 14-bit DNG and the
  camera's white balance + Leica MakerNote (v0.7.0's `dng --meta`) are now one build:
  `python3 m8patch.py m8-2_014.upd [--info] [--dial-ev]`. 4 builds instead of 18; the output is
  `build/m8-2_014-patched[-info][-dial].upd`. The files open in Lightroom as before, and m8raw2dng2
  still converts them.
- No longer offered: Option 1 alone (`raw-menu`), the DNG without white balance (`dng` without
  `--meta`), and the picture-profile picker (`--profiles`, and `m8patch.py profiles`). The picker
  is a work in progress (README); its tools stay in `tools/`. Earlier hashes stay below.
- The four builds are byte-identical to v0.7.0's `dng --meta [--info] [--dial-ev]` (same hashes).
  `--info --dial-ev` (`4382b20c…`) was flashed and camera-tested as that exact file on 2026-11-06.
- Developers: `m8_dngpatch.BUILDS` = the 4 offered builds, `ALL_BUILDS` = every earlier one;
  combotest, evtest and savetest test the 4 by default (`--build` still takes any).

| Build | SHA-256 | On a camera |
|---|---|---|
| the build | `9b9a489a0decff5bc1a52ba8ff2b4574a608ae7a8fa1bc41fc6bfa9a49c02c04` | pieces |
| + `--info` | `624448c6190de500028e4c583993cf9047c791504e5f9bc4c45a31b79af42af8` | pieces |
| + `--dial-ev` | `bd914f4db75ab311f852acae81088e8250fe6ed90a093c89567d96e20708122a` | pieces |
| + `--info --dial-ev` | `4382b20c1e36e8c1b0fba0a4871e4391154b789f584f23785924690adc86bbe7` | exact file (2026-11-06) |

## v0.7.0 — 2026-11-06

- `dng --dial-ev` (`31c1ac63…`) has now been flashed and tested as that exact file, and `dng`
  (`55264b11…`) tested again, on a second M8 by vcs222 (2026-11-04, PR #6). `m8patch.py` and the
  README "Builds" table say so.
- Developers: builds are made from pieces with the same flags as `m8patch.py`
  (`tools/m8_dngpatch.py … dng --profiles --dial-ev`), and each piece's camera test is recorded
  (`TESTED_PIECES`). The numbered "stages" are kept only as history: the diagnostic builds under
  `--stage N`, the old numbers of regular builds as aliases. `m8_savetest.py --build …` tests one
  build; by default it tests all 12 plus the diagnostic builds. Every build's bytes and hash are
  unchanged.
- **New add-on, `--meta`, for Option 2 (`dng`), with any other add-on:** each DNG also carries
  the camera's per-shot white balance, so Lightroom's "As Shot" matches the JPG (auto or preset),
  and the JPG's Leica MakerNote (body serial, lens code, meter readings). Before, every file opened
  at the same daylight balance. In JPG fine+RAW mode the camera now asks the image processor for the
  white balance before saving the RAW, the order stock firmware uses for DNG+JPG mode. 6 new
  builds. `dng --meta --profiles --dial-ev` (`4359b04b…`) was camera-tested as that exact file on
  2026-11-05/06: auto WB, Tungsten preset and a long exposure with a .BIA dark frame.
- Developers: `tools/asm/m8_dngmeta.s`, `tools/m8_metacheck.py` (checks camera files against their
  JPGs), `m8_wrapdng.py --meta`; combotest, evtest and savetest cover the `--meta` builds.
- Builds without `--meta` are unchanged (same hashes as v0.6.0).

| Build | SHA-256 | On a camera |
|---|---|---|
| 2 `dng --meta` | `9b9a489a0decff5bc1a52ba8ff2b4574a608ae7a8fa1bc41fc6bfa9a49c02c04` | pieces |
| 2 `dng --meta --info` | `624448c6190de500028e4c583993cf9047c791504e5f9bc4c45a31b79af42af8` | pieces |
| 2 `dng --meta --profiles` | `a0161ed4991003134afd8a6dbcebbe2529dfddec3b3af02f46c2cc3c6e9c754f` | pieces |
| 2 `dng --meta --dial-ev` | `bd914f4db75ab311f852acae81088e8250fe6ed90a093c89567d96e20708122a` | pieces |
| 2 `dng --meta --info --dial-ev` | `4382b20c1e36e8c1b0fba0a4871e4391154b789f584f23785924690adc86bbe7` | pieces |
| 2 `dng --meta --profiles --dial-ev` | `4359b04b41dd81761730e79fde3b46a09044e908c55cdc56cd8d8add3288e905` | exact file (2026-11-05) |

## v0.6.0 — 2026-11-02

- **New add-on, `--dial-ev`, for either option:** in shooting mode the rear dial sets exposure
  compensation, ⅓ EV per click (−3 to +3 EV), shown on the screen; the screen closes 2 s after the
  last click or with SET (or any other button). The value is the SET menu's own setting, changed by
  Leica's unused dial routine found in the firmware; it stays set after power-off and shows in the
  shot's EXIF. Picture in the README (`docs/assets/dial-ev.png`).
- **Add-ons combine:** `--info` or `--profiles`, plus `--dial-ev`, with either option: 12 builds.
  Each is made of pieces that were all tested on a camera, kept byte-identical in every combination
  (checked by the new `tools/m8_combotest.py`); the README "Builds" table and `m8patch.py` say which
  exact files were also flashed.
- Developers: `tools/asm/m8_infoev.s`, `tools/m8_evtest.py`; stages 15–20 in `m8_dngpatch.py`.
- Builds without `--dial-ev` are unchanged (same hashes as v0.5.0).

| Build | SHA-256 | On a camera |
|---|---|---|
| 1 `raw-menu` | `f6589c41a583d1a44fbce77c4acda707640d255acec97a0d2e1ac829c2e70396` | exact file (2026-10-19) |
| 1 `raw-menu --info` | `fa4ae63a22e2df9749e989ccc570808ac24dabe1a3992593c4c37d27ad6c1c43` | exact file (2026-10-23) |
| 1 `raw-menu --profiles` | `e170f4493f8562cf7ce67bdb286b27bdc9a089898f12b48b1916af99a4fb8f9d` | exact file (2026-10-27) |
| 1 `raw-menu --dial-ev` | `823ef5c8f64311bacec4c27edd3e011f6afb065b564edb41f5ce5926ef24cb25` | pieces |
| 1 `raw-menu --info --dial-ev` | `2181425138fec847e607d777afaae493df68a35658e8aac55934c407d46947c1` | pieces |
| 1 `raw-menu --profiles --dial-ev` | `0776bad421170ca9a2dae0ebbbd956282e1821bd8ef7e587cabad43053d25b9d` | pieces |
| 2 `dng` | `55264b11f86dd66e61f1412c5c341afdaa8553ce0d10ade270e52de1f24c944c` | exact file (2026-10-21) |
| 2 `dng --info` | `32e6854ec0bc451667ef4f8f6b40dfb4c8af406a43db84e94b90abeb380408f8` | exact file (2026-10-23) |
| 2 `dng --profiles` | `d7a17ef25309af7780f24bc2bf240bfd8e68cb6e4edb6aa0845e07524d273b14` | exact file (2026-10-27) |
| 2 `dng --dial-ev` | `31c1ac63b7aa332dcad0c430f3f575a3b8bf717327f156ad8ca135fb9ec2b074` | pieces |
| 2 `dng --info --dial-ev` | `02301208cf12d4807936c466ae8a14c3c2fbd42c1010750038f7e759bd58c4b5` | pieces |
| 2 `dng --profiles --dial-ev` | `1254b7430a492c9197f2c4bb812bdd9a11e7d3b6a97fb043f245274b4fa07dfa` | exact file (2026-11-02) |

## v0.5.0 — 2026-10-27

- **New add-on, `--profiles` (experimental), for either option:** Camera stats plus a
  picture-profile picker. INFO → UP lists the `.LUT` files in the card's `PROFILES` folder; SET
  loads one as the JPG tone curve until power-off. The camera's own curves stay the default.
  Both options with `--profiles` are camera-tested.
- **New command, `m8patch.py profiles`:** turns Nikon Picture Control files (`.ncp`), curve-point
  files or the built-in `modern` / `moderndr` curves into a card-ready `PROFILES` folder (always
  with `LEICA.LUT`). Profiles keep the Contrast setting working and look the same in every colour
  space.
- Developers: `tools/m8_profile.py` (curve engine), `tools/ncp.py`, `tools/m8_curvesim.py` (renders
  curves from your RAW files), `tools/m8_curvetest.py`; picker tests in `m8_infotest.py` /
  `m8_inforender.py`.
- Tried and rolled back: a build with the `MODERN` curve built in as the default (stage 12).
- README: Safety section states the three RAW-patch instructions and when card recovery works;
  where to get the stock 2.014 file; the 2.024 downgrade note.
- Options without an add-on, and with `--info`, are unchanged (same hashes as v0.4.0).

| Build | SHA-256 | Tested on a camera |
|---|---|---|
| 1 `raw-menu` | `f6589c41a583d1a44fbce77c4acda707640d255acec97a0d2e1ac829c2e70396` | yes (2026-10-19) |
| 2 `dng` | `55264b11f86dd66e61f1412c5c341afdaa8553ce0d10ade270e52de1f24c944c` | yes (2026-10-21) |
| 1 `raw-menu --info` | `fa4ae63a22e2df9749e989ccc570808ac24dabe1a3992593c4c37d27ad6c1c43` | yes (2026-10-23) |
| 2 `dng --info` | `32e6854ec0bc451667ef4f8f6b40dfb4c8af406a43db84e94b90abeb380408f8` | yes (2026-10-23) |
| 1 `raw-menu --profiles` | `e170f4493f8562cf7ce67bdb286b27bdc9a089898f12b48b1916af99a4fb8f9d` | yes (2026-10-27) |
| 2 `dng --profiles` | `d7a17ef25309af7780f24bc2bf240bfd8e68cb6e4edb6aa0845e07524d273b14` | yes (2026-10-27) |

## v0.4.0 — 2026-10-23

- **New add-on, `--info` (experimental), for either option:** in shooting mode the INFO button (which
  does nothing on a stock M8) shows a Camera stats screen: shots taken (the body's shutter counter),
  battery, temperature and lens code, the values of Leica's hidden service page "Body Debug Data".
  INFO or SET closes it. Service mode is unchanged. Picture in the README
  (`docs/assets/info-camera-stats.png`).
- Options 1 and 2 without `--info` are unchanged (same hashes as v0.3.0).
- Developers: emulator tests for the INFO builds (`m8_infotest.py`, every key in every GUI state;
  `m8_inforender.py`, renders the screen with the camera's own drawing code); README lists how long
  each test takes.

| Build | SHA-256 | Tested on a camera |
|---|---|---|
| 1 `raw-menu` | `f6589c41a583d1a44fbce77c4acda707640d255acec97a0d2e1ac829c2e70396` | yes (2026-10-19) |
| 2 `dng` | `55264b11f86dd66e61f1412c5c341afdaa8553ce0d10ade270e52de1f24c944c` | yes (2026-10-21) |
| 1 `raw-menu --info` | `fa4ae63a22e2df9749e989ccc570808ac24dabe1a3992593c4c37d27ad6c1c43` | yes (2026-10-23) |
| 2 `dng --info` | `32e6854ec0bc451667ef4f8f6b40dfb4c8af406a43db84e94b90abeb380408f8` | yes (2026-10-23) |

## v0.3.0 — 2026-10-23

- **One command for users:** `m8patch.py` builds either option from Leica's stock 2.014 file:
  - `raw-menu` (Option 1): "JPG fine+RAW" in SET → Compression, kept after power-off.
  - `dng` (Option 2): Option 1 plus a 14-bit DNG written by the camera.
  It only reads the stock file, never overwrites anything, and only writes results identical to
  the camera-tested builds.
- **Option 2: black level now follows the ISO** (92 at ISO 160, doubling per step to 1472 at ISO
  2500). High-ISO files no longer open lifted / washed out in Lightroom. Camera-tested at ISO 160,
  320, 640, 1250 and 2500.
- Firmware 2.024 is no longer offered (it was never tested on a camera).
- README: "Why 14-bit?", options table, step-by-step build and flash.

| Option | SHA-256 | Tested on a camera |
|---|---|---|
| 1 `raw-menu` | `f6589c41a583d1a44fbce77c4acda707640d255acec97a0d2e1ac829c2e70396` | yes (2026-10-19) |
| 2 `dng` | `55264b11f86dd66e61f1412c5c341afdaa8553ce0d10ade270e52de1f24c944c` | yes (2026-10-21) |

## v0.2.0 — 2026-10-20

- First in-camera 14-bit DNG (`tools/m8_dngpatch.py --stage 4`): JPG fine+RAW writes a JPG plus a
  `.RAW` file whose contents are a 14-bit DNG that Lightroom opens, with exposure, ISO and date.
  Build `59aff4a35f5c8fea4ca1fc8ab962ac3e0ac171131bd82410cf67c9231665273c`, camera-tested.
  BlackLevel was 92 at every ISO (fixed in v0.3.0).
- `.DNG` file names (stage 5) were tried and rolled back: in-camera review could not show the JPG.

## v0.1.0 — 2026-10-19

- Persistent "JPG fine+RAW" (`tools/m8_rawpatch.py`): listed in the SET menu without the button
  sequence and kept after power-off. Build
  `f6589c41a583d1a44fbce77c4acda707640d255acec97a0d2e1ac829c2e70396`, camera-tested.
