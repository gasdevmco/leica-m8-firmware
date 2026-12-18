"""Camera-tested 2.014 native JPEG NR switch. Developer-only, with stock JPEG curves."""
import argparse
from hashlib import sha256
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from m8_nrmenu import ARM, BF, CODE, ENTRY, TRIAL_SHA, apply, check
import m8_asm
import m8_dngpatch as d
import m8_inforender as ir

ROOT = Path(__file__).resolve().parents[1]
STATE = 0x153210
SRC = ROOT / 'tools/asm/m8_nrmenu.s'
OUT = ROOT / 'build/test-nr-menu-stock'
OUTPUT = OUT / 'm8-2_014-stock-curves-nr-menu.upd'
MENU = ir.APP + 0x4a84

def verify_bfin():
    prefix = str(ROOT / 'work/bfin/install/bin/bfin-elf-')
    with TemporaryDirectory() as tmp:
        obj = Path(tmp) / 'nr.o'
        raw = Path(tmp) / 'nr.bin'
        subprocess.run([prefix+'as', '-o', obj, SRC.with_name('m8_nrmenu_bfin.s')], check=True)
        subprocess.run([prefix+'objcopy', '-O', 'binary', '-j', '.text', obj, raw], check=True)
        data = raw.read_bytes()
    slices = [data[:28], data[28:40], data[64:70], data[60:64]]
    check(slices == [bytes.fromhex(new) for _, _, _, new in BF], 'Blackfin assembly')


def setup(image):
    s = ir.Screen(d.pxa_of(image), ir.gui_lumps(image), None)
    e = s.e
    e.real += [(CODE, 0x2a75c), (0x4fc74, 0x50520), (0x50670, 0x53498), (0x40360, 0x403e4),
               (0x56000, 0x60100), (0x9a400, 0x9d000), (0xcd000, 0xd3000),
               (0x20f9c, 0x2105c), (0x21128, 0x21724), (0x21724, 0x21848),
               (0xb1964, 0xb1974), (0xd3f14, 0xd3f34), (0xc6290, 0xc6e08)]
    e.uc.mem_map(0x3d00000, 0x300000)
    e.w32(0x40, 0x3fc0000)
    e.w32(0x181e94, 0x1e0000)
    e.call(0xb8b84)
    e.w32(0xd4230, 0x14c910)
    e.call(0x21798, e.settings)
    e.w16(e.settings, 1)
    e.w16(e.profile()+0x2c, 5)
    e.w32(ir.DISP+8, 320)
    e.w32(ir.DISP+12, 240)
    e.stubs[0x8e694] = lambda *_: ir.DISP
    for stub in (0x415bc, 0x88890, 0x3a010, 0x389c8, 0x4568c, 0xb4874, 0xb4880, 0x40d20):
        e.stubs[stub] = lambda *_: 0
    e.call(0x4fc74,MENU)
    return s


def children(e):
    x = e.u32(MENU+0x2c)
    result = []
    for _ in range(e.u32(MENU+0x28)):
        check(x and e.u32(x+0x30) == MENU and e.u32(x+0x40) == (result[-1] if result else 0), 'menu links')
        result.append(x)
        x = e.u32(x+0x3c)
    check(not x, 'child count')
    return result


def packet_capture(e):
    from unicorn.arm_const import UC_ARM_REG_LR
    packets = []

    def send(emu, channel, ptr, length):
        packets.append(emu.read(ptr, length))
        emu.uc.reg_write(UC_ARM_REG_LR, ir.SENTINEL)

    e.real += [(0x3b430, 0x3b558), (0x907d0, 0x909c8)]
    e.uc.mem_map(0x40a00000, 0x1000)
    e.uc.mem_map(0x24c1000, 0x40000)
    for stub in (0x900e4, 0xb4998, 0xb485c):
        e.stubs[stub] = lambda *_: 0
    e.stubs[0x93050] = send
    return packets


def shots(e, ref, on, packets):
    job = ir.CTX2 + 0x8000
    block = job + 0x21c
    for compression in range(6):
        for sharp in range(5):
            for cpu in (ref, e):
                cpu.uc.mem_write(job, bytes(0x300))
                cpu.w16(cpu.profile()+4, sharp)
                cpu.w16(cpu.profile()+0x2c, compression)
                cpu.call(0x211e4, cpu.settings, block)
            expected = bytearray(ref.read(block, 78))
            if compression:
                check(expected[22:24] == bytes([sharp, 0]), 'stock sharpening')
                expected[23] = on
            check(e.read(block, 78) == expected, f'NR {on}, compression {compression}, sharp {sharp}')
            e.call(0x3b430, job, 0)
            check(len(packets) == 1 and packets.pop()[6:] == expected, 'develop packet')


def test(trial, base, build):
    s = setup(trial)
    e = s.e
    ref = setup(base).e
    packets = packet_capture(e)
    e.w32(0x1531fc, 0x12345678)
    before = children(e)
    e.call(0x530f8, MENU, 0, 0)
    e.stubs[0xb8880] = lambda *_: 0
    e.call(0x52518, MENU)
    check(children(e) == before and not e.u32(STATE), 'allocation failure')
    del e.stubs[0xb8880]
    e.call(0x52518, MENU)
    item = e.u32(STATE)
    popup = item + 0x58
    contrast = MENU + 0x758
    pos = before.index(contrast) + 1
    after = before[:pos] + [item, popup] + before[pos:]
    check(item and children(e) == after and not e.u32(STATE+4), 'initial insertion')
    e.w32(MENU+0xb0, 4)
    e.call(0x59804, MENU)
    for x in after:
        if e.u32(x+0x20) & 0x2c or x == MENU+0xe4:
            continue
        e.call(e.u32(e.u32(x)+0x24), x)
    if build:
        OUT.mkdir(parents=True, exist_ok=True)
        s.png(OUT/'menu.png')
    focus = 0x17fe44
    e.w32(focus, contrast)
    for start, key, end in [(contrast, 'd', item), (item, 'd', MENU+0x838), (MENU+0x838, 'u', item)]:
        e.call(0x56b2c, start, ord(key))
        check(e.u32(focus) == end, 'navigation')
    for key, confirm, on in [('d', 'm', 0), ('d', 's', 1), ('u', 's', 0)]:
        saved = e.read(e.settings, 0x400)
        e.call(0x56b2c, item, ord('s'))
        e.call(0x5c978, popup)
        if build and confirm == 'm':
            s.png(OUT/'popup.png')
        e.call(0x5c9ec, popup, ord(key))
        e.call(0x5c9ec, popup, ord(confirm))
        check(e.u32(STATE+4) == on, 'commit or cancel')
        check(e.read(e.settings, 0x400) == saved, 'settings unchanged')
        e.call(0x52518, MENU)
        check(children(e) == after and e.u32(item+0x44) == on, 'reopen')
        shots(e, ref, on, packets)
    for hidden in (1, 0):
        e.call(0x530f8, MENU, hidden, 0)
        e.call(0x52518, MENU)
        check((e.u32(item+0x20) ^ e.u32(contrast+0x20)) & 0x30 == 0, 'row flags')
    e.w16(e.settings+2, 5)
    e.w32(MENU+0x598+0x44, 3)
    e.call(0x52470, MENU, MENU+0x598, 0)
    check(e.u16(e.profile()+4) == 3, 'native sharpening commit')
    check(e.u32(0x1531fc) == 0x12345678, 'lens state')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build', action='store_true')
    args = ap.parse_args()
    stock = (ROOT / 'firmware/stock/m8-2_014.upd').read_bytes()
    _, base = d.build_file(stock, 'dng', 'info', 'lenspad', 'serial', True)
    verify_bfin()
    check(m8_asm.assemble(str(SRC)) == ARM, 'ARM assembly')
    symbols = m8_asm.symbols(str(SRC))
    check(all(symbols[k] == v for k, v in ENTRY.items()), 'ARM entry points')
    trial = apply(base)
    pos, size = d.find_lump(stock, b'LUTS')
    check(trial[pos:pos+size] == stock[pos:pos+size], 'stock LUTS including all 15 curves')
    check(sha256(trial).hexdigest() == TRIAL_SHA, 'trial hash')
    test(trial, base, args.build)
    print('PXA menu and 90 packet checks passed. Blackfin static checks only.', TRIAL_SHA)
    if args.build:
        if not OUTPUT.exists():
            with OUTPUT.open('xb') as f:
                f.write(trial)
        check(OUTPUT.read_bytes() == trial, 'firmware readback')
        print(OUTPUT)
