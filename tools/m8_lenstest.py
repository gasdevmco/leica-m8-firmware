#!/usr/bin/env python3
"""
Emulator test of `--lens` (docs/LENS_PLAN.md): the test build `dng --meta --serial --info --dial-ev
--red --lens --bia` (camera-tested bf802d12, offered since v0.13.0) against the same build without --lens (v0.12.0).

  0. Sources reassemble to the frozen bytes; the fixed addresses each part uses of the others match the
     symbols; the entries are stubs; vt_lens = vt_iso except the content; the lens build differs from
     v0.12.0 only in eviso, evtimer, ldrcomp, checktrans and the 4 resolve calls; references into the
     new regions are the debug-shell registrations, the 4 calls and the dial code's own.
  1. resolve wrapper on Leica's real resolve 0x3E56C (+ lens_entry 0x3E29C; notify 0x3E504 stubbed):
     no pick (as after every start): for every byte 0..255, Lens Detection off / on, UV/IR off / on and
     stored results, exactly stock's result, memory writes, calls and registers at resolve's entry;
     coded bytes with a pick: identical to stock; uncoded bytes with each lens picked: stock resolve on
     the substituted byte, Detection off -> 0, a fixed-focal pick -> the picked byte (zooms: Leica's own
     result, e.g. the 16-18-21 0x41 -> 0x42), other frame lines -> uncoded.
  2. Application key handler, every key in every GUI state (m8_evtest.STATES): identical to v0.12.0
     (the opened page's table address aside).
  3. Page keys on the EV, ISO and Lens pages, every key: DOWN EV -> ISO -> Lens -> EV, UP the other
     way; the dial steps the shown page (Lens: real lens_step); other keys close.
  4. lens_step (real): `w` walks None -> every lens in table order -> clamps at the last; `c` back to
     None; writes only the state byte.
  5. Timer (event 0x271E) with the Lens page open / hidden.
  6. Paint (real dialog paint, GUI code, fonts): None, picks, Detection off / Auto / UV/IR, a lens in
     use; our code stores only to the framebuffer and the stack. PNGs work/lens-*.png.

--pad (test build 2026-12-13): the same on `dng --meta --serial --info --dial-ev --red --lens --pad --bia`
(UP / DOWN in shooting mode open the EV page), plus: vs the camera-tested lens build only the dial code
(two key tests moved behind the code, literal offsets) and the `u` switch-table word changed; section 2:
UP / DOWN behave exactly as the dial key `c` of v0.12.0 (first click opens the EV page), every other key
(LEFT / RIGHT: service-mode button sequence) as v0.12.0.

Usage:  work/venv/bin/python tools/m8_lenstest.py [-v] [--out DIR] [--pad]
"""
import os, struct, sys
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
                               UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
                               UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m8_asm
import m8_dngpatch as d
import m8_evtest as ev
import m8_infotest as it
import m8_inforender as ir
from m8_emutest import Emu, Escape, Results, load_pxa, STOCK_SHA, SCRATCH, STACK
from m8_rawpatch import PXA_BASE

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ASM = os.path.join(ROOT, 'tools/asm')
LENS_SRC, PAGE_SRC = os.path.join(ASM, 'm8_lens.s'), os.path.join(ASM, 'm8_lenspage.s')
EVL_SRC, RED_SRC = os.path.join(ASM, 'm8_infoeviso_lens.s'), os.path.join(ASM, 'm8_infoeviso_red.s')
LO, HI = d.REGIONS['ldrcomp']
PLO, PHI = d.REGIONS['checktrans']
ELO, EHI = d.REGIONS['eviso']
BODY_DATA = 0x3E238                     # Camera stats' body request (command 0x33), as m8_infostats.s
RESOLVE, LENS_ENTRY, NOTIFY = 0x3E56C, 0x3E29C, 0x3E504
STATE = 0x1531FC
TABLE = 0xD7D90
L = SCRATCH                            # the lens-detection state object (ctx+0x4544)
REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5,
        UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
        UC_ARM_REG_SP, UC_ARM_REG_LR)
PAD = '--pad' in sys.argv
LENS_BUILD = ('dng', 'info', 'lens', 'serial', True)   # bf802d12, camera-tested (m8_dngpatch.BUILDS since v0.13.0)
BUILD = LENS_BUILD[:2] + ('lenspad',) + LENS_BUILD[3:] if PAD else LENS_BUILD
BASE_BUILD = BUILD[:2] + ('red',) + BUILD[3:]
if PAD:
    EVL_SRC = os.path.join(ASM, 'm8_infoeviso_lenspad.s')
EVL_CODE = d.EV_LENSPAD_CODE if PAD else d.EV_LENS_CODE


class Run:
    """Leica's resolve (or the wrapper) on a fake lens-detection object."""
    def __init__(self, pxa):
        real = [(LO, HI), (RESOLVE, 0x3E690), (LENS_ENTRY, 0x3E2B0)]
        self.emu = Emu(pxa, real=real, stubs={NOTIFY: self._notify})
        self.writes, self.notes, self.entry_regs = [], [], None
        self.emu.uc.hook_add(UC_HOOK_MEM_WRITE, self._write)
        self.emu.uc.hook_add(UC_HOOK_CODE, self._at_resolve, begin=RESOLVE, end=RESOLVE)

    def _notify(self, emu, r0, r1, r2):
        self.notes.append((r0, r1))

    def _write(self, uc, access, addr, size, value, _):
        if not STACK <= addr < STACK + 0x10000:
            self.writes.append((addr, size, value))

    def _at_resolve(self, uc, addr, size, _):
        if self.entry_regs is None:
            self.entry_regs = [uc.reg_read(r) for r in REGS]

    def go(self, fn, byte, enabled, uvir, cur, pick):
        e = self.emu
        e.uc.mem_write(L, bytes(0x20))
        e.w32(L, 0x12345678)
        e.uc.mem_write(L + 4, bytes([enabled, uvir]))
        e.w32(L + 8, cur)
        e.uc.mem_write(STATE, bytes([pick, 0, 0, 0]))
        self.writes, self.notes, self.entry_regs = [], [], None
        r = e.call(fn, L, byte)
        return r, self.writes, self.notes, self.entry_regs


def lens_table(pxa):
    """code -> (frame-line pair, focal, name) for the entries the firmware accepts (+0x18 != 0)."""
    out = {}
    for code in range(1, 64):
        ent = pxa[TABLE - PXA_BASE + code * 0x48:][:0x48]
        pair, focal = struct.unpack_from('<I', ent, 0x18)[0], struct.unpack_from('<I', ent, 4)[0]
        if pair:
            out[code] = (pair, focal, ent[0x1D:0x48].split(b'\0')[0].decode('latin1'))
    return out


def main():
    verbose = '-v' in sys.argv
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'work')
    os.makedirs(out, exist_ok=True)
    R = Results(verbose)
    stock_upd = open(os.path.join(ROOT, 'firmware/stock/m8-2_014.upd'), 'rb').read()
    stock = load_pxa(os.path.join(ROOT, 'firmware/stock/m8-2_014.upd'), STOCK_SHA)
    _, fn = d.build_file(stock_upd, *BUILD)
    _, fb = d.build_file(stock_upd, *BASE_BUILD)
    pxa, pbase = d.pxa_of(fn), d.pxa_of(fb)
    lenses = lens_table(stock)
    picks = [c * 4 + (p & 3) for c, (p, f, n) in lenses.items()]
    print(f'{d.build_name(*BUILD)} vs {d.build_name(*BASE_BUILD)}; {len(picks)} lenses in Leica\'s table')

    print('0. sources, addresses, regions')
    R.check('m8_lens.s / m8_lenspage.s / m8_infoeviso_lens.s / _red.s reassemble to the frozen bytes',
            (m8_asm.assemble(LENS_SRC) == d.LENS_CODE, m8_asm.assemble(PAGE_SRC) == d.LENS_PAGE_CODE,
             m8_asm.assemble(EVL_SRC) == EVL_CODE, m8_asm.assemble(RED_SRC) == d.EV_RED_CODE), (True,) * 4)
    sl, sp, se, sr = (m8_asm.symbols(s) for s in (LENS_SRC, PAGE_SRC, EVL_SRC, RED_SRC))
    R.check('fixed addresses: m8_lens.s (entry, vt_lens, lens_step, neighbour, name_of, ctext)',
            [LO + sl[k] for k in ('lens_resolve', 'vt_lens', 'lens_step', 'neighbour', 'name_of', 'ctext')],
            [d.LENS_ENTRY, 0x2BB24, 0x2BB7C, 0x2BBB8, 0x2BC1C, 0x2BC3C])
    R.check('fixed addresses: content_lens; dial on_key, title, text, fill; ev_timer',
            [PLO + sp['content_lens']] + [ELO + se[k] for k in ('on_key', 'title', 'text', 'fill', 'ev_timer')],
            [0x2B4B8, 0x2C560, 0x2C2FC, 0x2C228, 0x2C260, d.EV_LENS_TIMER_ENTRY])
    R.check('dial: ev_key / ev_held / text / fill / title / on_key at the red build\'s addresses (key hooks reused)',
            [se[k] == sr[k] for k in ('ev_key', 'ev_held', 'text', 'fill', 'title', 'on_key')], [True] * 6)
    R.check('stubs at bf_ldrcomp and bf_checktrans', (d.LENS_CODE[:8].hex(), d.LENS_PAGE_CODE[:8].hex()),
            ('0000a0e31eff2fe1',) * 2)
    vt_lens = struct.unpack_from('<22I', d.LENS_CODE, sl['vt_lens'])
    vt_iso = struct.unpack_from('<22I', EVL_CODE, se['vt_iso'])
    R.check('vt_lens = vt_iso except the content (+0x4C = content_lens)',
            ([i for i in range(22) if vt_lens[i] != vt_iso[i]], vt_lens[19]), ([19], 0x2B4B8))
    pos, size = d.find_lump(fn, b'PXA')
    R.check('lens build vs v0.12.0: changes only in eviso, evtimer, ldrcomp, checktrans, lens1-4',
            d.region_violations(fb, fn, pos, size, {'eviso', 'evtimer', 'ldrcomp', 'checktrans',
                                                    'lens1', 'lens2', 'lens3', 'lens4'} | ({'evup'} if PAD else set())), [])
    if PAD:
        _, fl = d.build_file(stock_upd, *LENS_BUILD)
        plens = d.pxa_of(fl)
        R.check('pad build vs the lens build (bf802d12): changes only in eviso and evup',
                d.region_violations(fl, fn, pos, size, {'eviso', 'evup'}), [])
        R.check('`u` switch-table word 0x44F10: 0x44F8C (ignore) -> ev_key',
                (struct.unpack_from('<I', plens, 0x44F10 - PXA_BASE)[0], struct.unpack_from('<I', pxa, 0x44F10 - PXA_BASE)[0]),
                (0x44F8C, ELO + se['ev_key']))
        sL = m8_asm.symbols(os.path.join(ASM, 'm8_infoeviso_lens.s'))
        R.check('every code label at the lens build\'s address (only tables / strings after the code move)',
                [k for k in sL if sL[k] != se[k] and sL[k] < sL['vt_ev']], [])
        shift = se['vt_ev'] - sL['vt_ev']
        bad = []
        hp = ELO + se['held_pad']                         # end of the lens build's code = start of its pool
        for a in list(range(ELO, hp, 4)) + [(x, x + shift) for x in range(hp, ELO + sL['vt_ev'], 4)]:
            a, a2 = a if isinstance(a, tuple) else (a, a)  # code: same address; pool: moved by `shift`
            wa, wb = struct.unpack_from('<I', plens, a - PXA_BASE)[0], struct.unpack_from('<I', pxa, a2 - PXA_BASE)[0]
            if wa == wb or a in (ELO + se['ev_held'] + 4 * i for i in range(3)) or a in (ELO + se['ev_key'] + 4 * i for i in range(3)):
                continue
            if ELO + sL['vt_ev'] <= wa < EHI and wb == wa + shift:
                continue                                   # literal of a moved table / string
            if wa & 0x0E5F0000 == 0x041F0000 and wb == wa + shift:
                continue                                   # ldr rX, [pc, #imm]: the pool moved
            bad.append(hex(a))
        R.check(f'dial code = the lens build except ev_held / ev_key\'s key tests (now branches) and pool offsets '
                f'(+{shift})', bad, [])
        R.check('tables and strings identical after the shift',
                plens[ELO + sL['vt_ev'] - PXA_BASE:ELO + len(d.EV_LENS_CODE) - PXA_BASE] ==
                pxa[ELO + se['vt_ev'] - PXA_BASE:ELO + se['vt_ev'] + len(d.EV_LENS_CODE) - sL['vt_ev'] - PXA_BASE], True)
    refs = it.refs_into(pxa, LO, HI)
    src = lambda r: int(r.split()[1], 16)
    R.check('references into bf_ldrcomp: the 4 resolve calls; dial code -> vt_lens, lens_step; Lens page -> '
            'neighbour, name_of, ctext; the registration word',
            (sorted(r for r in refs if r.startswith('branch')),
             sorted({r.split(' = ')[1] for r in refs if r.startswith('word') and ELO <= src(r) < EHI}),
             sorted({r.split(' = ')[1] for r in refs if r.startswith('word') and PLO <= src(r) < PHI}),
             sorted(r for r in refs if r.startswith('word') and not (ELO <= src(r) < EHI or PLO <= src(r) < PHI))),
            (sorted(f'branch 0x{a:X}' for _, a in d.LENS_SITES.values()), ['0x2BB24', '0x2BB7C'],
             ['0x2BBB8', '0x2BC1C', '0x2BC3C'], ['word 0x2DAA0 = 0x2BAE4']))
    R.check('references into bf_checktrans: its registration + vt_lens\'s content word',
            sorted(r.split(' = ')[1] for r in it.refs_into(pxa, PLO, PHI)), ['0x2B4B0', '0x2B4B8'])

    print('1. resolve wrapper on Leica\'s resolve')
    s, w = Run(stock), Run(pxa)
    n = bad = 0
    for byte in range(256):
        for enabled in (0, 1):
            for uvir in (0, 1):
                for cur in (0, byte, 0x55):
                    a = s.go(RESOLVE, byte, enabled, uvir, cur, 0)
                    b = w.go(d.LENS_ENTRY, byte, enabled, uvir, cur, 0)
                    same = a[:3] == b[:3] and a[3] is not None and a[3] == b[3]
                    n += 1
                    bad += not same
    R.check(f'no pick: {n} cases identical to stock (result, writes, calls, registers at resolve)', bad, 0)
    n = bad = 0
    for byte in range(4, 256):
        for pick in picks[::4] + picks[-1:]:
            for enabled, uvir in ((1, 0), (1, 1), (0, 0)):
                a = s.go(RESOLVE, byte, enabled, uvir, 0, 0)
                b = w.go(d.LENS_ENTRY, byte, enabled, uvir, 0, pick)
                n += 1
                bad += a[:3] != b[:3]
    R.check(f'coded lens with a pick: {n} cases identical to stock', bad, 0)
    n = bad = 0
    for pick in picks:
        for bits in range(4):
            for enabled, uvir in ((1, 0), (1, 1), (0, 0)):
                subst = pick if bits == 0 else (pick & 0xFC) | bits
                a = s.go(RESOLVE, subst, enabled, uvir, 0, 0)
                b = w.go(d.LENS_ENTRY, bits, enabled, uvir, 0, pick)
                n += 1
                bad += a[:3] != b[:3]
                if not enabled:
                    bad += b[0] != 0
                elif bits in (0, pick & 3) and lenses[pick >> 2][1]:
                    bad += b[0] != pick
    R.check(f'uncoded lens + pick: {n} cases = stock on the substituted byte; Off -> 0; fixed focal -> pick', bad, 0)
    for pick in picks[:3]:
        c = pick >> 2
        R.check(f'uncoded, pick {lenses[c][2]!r} -> {pick:#04x}', w.go(d.LENS_ENTRY, 0, 1, 0, 0, pick)[0], pick)
        other = next(x for x in (1, 2, 3) if x != (pick & 3))
        R.check(f'uncoded, frame lines {other}, pick {lenses[c][2]!r} -> uncoded',
                w.go(d.LENS_ENTRY, other, 1, 0, 0, pick)[0], 0)
    zoom = next(p for p in picks if not lenses[p >> 2][1])
    R.check(f'zoom {lenses[zoom >> 2][2]!r}: as stock on its byte',
            w.go(d.LENS_ENTRY, 0, 1, 0, 0, zoom)[0], s.go(RESOLVE, zoom, 1, 0, 0, 0)[0])

    print('2. application key handler, every key and GUI state: as v0.12.0' + (' (UP / DOWN = its dial key `c`)' if PAD else ''))
    vt_ev_n, vt_ev_b = ELO + se['vt_ev'], ELO + sr['vt_ev']
    unknown, opened = set(), set()
    for state in ev.STATES:
        diffs = []
        for key in range(256):
            tb = ev.run_key(pbase, 'memtest12', state, key, unknown, (ELO, EHI))
            if PAD and key in (ord('u'), ord('d')):
                # where the dial key `c` opens our page, UP / DOWN must do exactly that (Leica's
                # button-sequence tracker sees the real key); elsewhere they stay stock
                tc = ev.run_key(pbase, 'memtest12', state, ord('c'), unknown, (ELO, EHI))
                if ('call', 'show', 'app+0x70A4', '0x1') in tc:
                    tb = [('call', 'dance_tracker', x[2], hex(key)) if x[:2] == ('call', 'dance_tracker') else x
                          for x in tc]
                    opened.add(state)
            tn = ev.run_key(pxa, 'memtest12', state, key, unknown, (ELO, EHI))
            tn = [('write', 'app+0x70A4', 4, vt_ev_b) if x == ('write', 'app+0x70A4', 4, vt_ev_n) else x for x in tn]
            if tb != tn:
                diffs.append(chr(key))
        R.check(f'{state}: identical for all 256 keys', diffs, [])
    R.check('no escapes to unlisted code', sorted(unknown), [])
    if PAD:
        R.check('UP / DOWN open the EV page in the states where the dial does (else stock)', sorted(opened),
                sorted(ev.OPEN_STATES))

    print('3. page keys')
    SETTINGS, DIALOG, APP = ev.SETTINGS, ev.DIALOG, ev.APP
    vt = {'EV': ELO + se['vt_ev'], 'ISO': ELO + se['vt_iso'], 'Lens': LO + sl['vt_lens']}
    CTXV, APPV = 0x1A0000, 0x1A4000

    def env(page_vt, pick=0, hidden=False):
        log = []
        def rec(name):
            def fn(emu, r0, r1, r2):
                if name == 'arm':
                    sp_ = emu.uc.reg_read(UC_ARM_REG_SP)
                    log.append(('arm', r0, r1, r2, emu.uc.reg_read(UC_ARM_REG_R3),
                                emu.u32(sp_), emu.u32(sp_ + 4), emu.u32(sp_ + 8)))
                elif name == 'body_data':           # Leica's 0x3FFE4 fills up to dest+0x3C
                    emu.uc.mem_write(r1, b'\xA5' * 0x3C)
                    log.append((name, r0))
                else:
                    log.append((name, r0, r1))
                return 0
            fn.__name__ = name
            return fn
        stubs = {ev.EV_STEP: rec('ev_step'), ev.ARM: rec('arm'), ev.DLG_KEY: rec('dialog_key'),
                 ev.LEICA_TIMER: rec('leica_timer'), ev.REDRAW: rec('redraw'), ev.CHANGED: rec('changed'),
                 BODY_DATA: rec('body_data')}
        e = Emu(pxa, real=[(ELO, EHI), (LO, HI), (ev.SETPROF, ev.SETPROF + 8)], stubs=stubs, ram=0x200000)
        e.uc.mem_map(APP, it.APP_SIZE)
        e.w32(DIALOG, page_vt)
        e.w32(DIALOG + 0x20, 4 if hidden else 0)
        ev.settings_block(e, iso=2)
        e.w32(ev.P_CTX, CTXV)
        e.w32(ev.P_APP, APPV)
        e.uc.mem_write(STATE, bytes([pick, 0, 0, 0]))
        def on_write(uc_, access, addr, size, value, _):
            if not STACK <= addr < STACK + 0x10000:
                log.append(('write', addr, value & ((1 << 8 * size) - 1)))
        e.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
        return e, log

    arm_w = ('arm', DIALOG + 0x60, 0x271E, 2000, 1, 0, 0, 0)
    BODY_CALL = ('body_data', CTXV + 0x50C0)
    nxt = {'EV': 'ISO', 'ISO': 'Lens', 'Lens': 'EV'}
    prv = {v: k for k, v in nxt.items()}
    prof4 = SETTINGS + 0x1C + 0x50 * 4
    for page in ('EV', 'ISO', 'Lens'):
        bad = []
        for key in range(256):
            e, log = env(vt[page], pick=picks[1])
            e.call(ELO + se['on_key'], DIALOG, key)
            if key == ord('d'):
                want = [('write', DIALOG, vt[nxt[page]]), arm_w, ('redraw', DIALOG, ord('u'))]
            elif key == ord('u'):
                want = [('write', DIALOG, vt[prv[page]]), arm_w, ('redraw', DIALOG, ord('u'))]
            elif key in (ord('c'), ord('w')) and page == 'EV':
                want = [('ev_step', DIALOG, key), arm_w, ('redraw', DIALOG, ord('u'))]
            elif key in (ord('c'), ord('w')) and page == 'ISO':
                want = [('write', SETTINGS, 4), ('write', prof4 + 0x20, 3 if key == ord('w') else 1),
                        ('changed', CTXV, APPV), arm_w, ('redraw', DIALOG, ord('u'))]
            elif key in (ord('c'), ord('w')):
                want = [('write', STATE, picks[2] if key == ord('w') else picks[0]), BODY_CALL, arm_w,
                        ('redraw', DIALOG, ord('u'))]
            else:
                want = [('write', DIALOG, ev.DLG_VT), ('dialog_key', DIALOG, ord('s'))]
            if log != want:
                bad.append((chr(key), log, want))
        R.check(f'{page} page: DOWN -> {nxt[page]}, UP -> {prv[page]}, dial steps this page, other keys close',
                bad[:2], [])

    print('4. lens_step')
    e, log = env(vt['Lens'])
    seen = []
    for _ in range(len(picks) + 3):
        e.call(LO + sl['lens_step'], ord('w'))
        seen.append(e.read(STATE, 1)[0])
    R.check('`w` from None: every lens in table order, then stays on the last', seen,
            picks + [picks[-1]] * 3)
    back = []
    for _ in range(len(picks) + 2):
        e.call(LO + sl['lens_step'], ord('c'))
        back.append(e.read(STATE, 1)[0])
    R.check('`c` back: every lens in reverse, then None, stays None', back,
            picks[-2::-1] + [0, 0, 0])
    R.check('lens_step writes only the state byte', sorted({x[1] for x in log if x[0] == 'write'}), [STATE])
    R.check('lens_step: Camera stats\' body request (command 0x33, link [0xD421C]+0x50C0) after each change, '
            'none when clamped', [x for x in log if x[0] != 'write'],
            [BODY_CALL] * (2 * len(picks)))

    print('5. timer')
    for label, hidden, want in (('open: closed as by SET', False, [('write', DIALOG, ev.DLG_VT), ('dialog_key', DIALOG, ord('s'))]),
                                ('hidden: only the method table', True, [('write', DIALOG, ev.DLG_VT)])):
        e, log = env(vt['Lens'], hidden=hidden)
        e.call(d.EV_LENS_TIMER_ENTRY, APP, 0x271E)
        R.check(f'Lens page {label}', log, want)
    e, log = env(ev.DLG_VT)
    e.call(d.EV_LENS_TIMER_ENTRY, APP, 0x271E)
    R.check('Leica\'s table: Leica\'s handler', log, [('leica_timer', APP, 0x271E)])

    print('6. paint')
    gui = ir.gui_lumps(stock_upd)
    old = ir.SRC, ir.LO, ir.HI
    ir.SRC, ir.LO, ir.HI = EVL_SRC, ELO, EHI
    noct = next((p for p in picks if 'Noctilux' in lenses[p >> 2][2]), picks[5])
    for label, pick, det, in_use in [('none', 0, 1, 0), ('first', picks[0], 1, 0), ('pick-in-use', picks[3], 1, picks[3]),
                                     ('uvir', picks[3], 2, picks[3]), ('off', picks[3], 0, 0),
                                     ('long-name', noct, 1, noct), ('last', picks[-1], 1, 0)]:
        sc = ir.Screen(pxa, gui, None)
        sc.e.real += [(LO, HI), (PLO, PHI)]
        bad_w = []
        def wr(uc, access, addr, size, value, _):
            pc = uc.reg_read(UC_ARM_REG_PC)
            if LO <= pc < HI or PLO <= pc < PHI:
                if not (ir.FB <= addr < ir.FB + 320 * 240 * 3 or STACK <= addr < STACK + 0x10000):
                    bad_w.append((hex(pc), hex(addr)))
        sc.e.uc.hook_add(UC_HOOK_MEM_WRITE, wr)
        ev.settings_block(sc.e)
        sc.e.uc.mem_write(SETTINGS + 0x1C + 0x50 * 4 + 0x4C, bytes([det]))
        sc.e.uc.mem_write(STATE, bytes([pick]))
        sc.e.uc.mem_write(ir.CTX2 + 0x95EC, bytes([in_use]))
        sc.e.w32(ir.DLG, vt['Lens'])
        try:
            sc.call(0x605AC, ir.DLG)
            err = None
        except Escape as x:
            err = str(x)
        R.check(f'paint {label}: runs to the end', err, None)
        R.check(f'paint {label}: our stores only framebuffer / stack', (sc.bad_writes[:3], bad_w[:3]), ([], []))
        fbuf = sc.e.read(ir.FB, 320 * 240 * 3)
        px = tuple(fbuf[(66 * 320 + 14) * 3:(66 * 320 + 14) * 3 + 3])     # inside the pick bar, off the text
        R.check(f'paint {label}: pick bar colour', px, (224, 4, 16) if pick else (40, 40, 40))
        sc.png(os.path.join(out, f'lens-{label}.png'))
    ir.SRC, ir.LO, ir.HI = old

    print(f'\n{R.ok} passed, {R.bad} failed; PNGs in {out}')
    sys.exit(1 if R.bad else 0)


if __name__ == '__main__':
    main()
