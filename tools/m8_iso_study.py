"""Offline 2.014 ISO experiment. No firmware output and no device access."""
from pathlib import Path
import math
from hashlib import sha256

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R6, UC_ARM_REG_R2
import m8_dngpatch as d
from m8_emutest import Emu, SCRATCH, SENTINEL, STACK, STOCK_SHA

ROOT = Path(__file__).resolve().parents[1]
STOCK = ROOT / 'firmware/stock/m8-2_014.upd'
DROP = round(20*math.log10(160/100)/.035)


def check_cache(pxa):
    """Exercise the firmware reader with synthetic register shadows, without I/O."""
    e = Emu(pxa, real=[(0x8f090, 0x8f0c8), (0x8eeec, 0x8ef20),
                       (0x8eb48, 0x8eb70), (0x8efac, 0x8efd4)], stubs={})
    writes = []

    def record(uc, access, addr, size, value, user):
        writes.append((addr, size))

    e.uc.hook_add(UC_HOOK_MEM_WRITE, record)
    for channel in (0, 1):
        base = 0x176b00 + channel * 0x400
        for code in range(512):
            offset = (code + channel) % 256
            e.w32(base + 0xe8 * 4, code << 3)
            e.w32(base + 8, offset)
            writes.clear()
            status = e.call(0x8f090, channel, SCRATCH, SCRATCH+4)
            assert status == 0
            assert (e.u32(SCRATCH), e.u32(SCRATCH+4)) == (code, offset)
            assert all(STACK <= addr and addr+size <= STACK+0x10000
                       or SCRATCH <= addr and addr+size <= SCRATCH+8
                       for addr, size in writes)
    print('Gain and offset cache reader passed 1,024 synthetic checks.')


def trial(pxa):
    check_cache(pxa)
    packets, writes = [], []

    def body(e, ctx, ptr, length):
        packets.append(e.read(ptr, length))
        e.uc.reg_write(UC_ARM_REG_LR, SENTINEL)

    def register(e, reg, a, b):
        writes.append((reg, a, b))

    e = Emu(pxa, real=[(0x35334, 0x3536c), (0x3de58, 0x3dec0), (0x3ea48, 0x3ea8c),
                       (0x3f484, 0x3f688), (0x3fab0, 0x3fc88),
                       (0x8ef20, 0x8f090), (0xc0000, 0xd4000)],
            stubs={0x93ba8: body, 0x8ebcc: register})

    def remap(uc, pc, size, user):
        # At the settings call only. AUTO has already become -1 here.
        if uc.reg_read(UC_ARM_REG_R2) == 160:
            uc.reg_write(UC_ARM_REG_R2, 100)

    for experiment in (False, True):
        if experiment:
            e.uc.hook_add(UC_HOOK_CODE, remap, begin=0x35368, end=0x35368)
        print('Request override' if experiment else 'Original')
        for i, sv in enumerate([0x5ad, 0x6ad, 0x7ad, 0x8ad, 0x9ad, 0x85ad]):
            if experiment and i == 0:
                sv = 0x500
            e.uc.reg_write(UC_ARM_REG_R6, SCRATCH)
            e.call(0x35334, SCRATCH, i if i < 5 else 0xffff)
            index = i if i < 5 else 0
            assert e.u16(SCRATCH+0x4400) == index
            assert len(packets) == 1
            pkt = packets.pop()
            assert pkt == bytes([0x23, 6, sv & 255, sv >> 8])
            # Assume manual Sv comes back unchanged. AUTO has no fixed response.
            if i < 5:
                e.call(0x3ea48, 0, SCRATCH, sv)
                assert e.u32(SCRATCH) == i
            print(i if i < 5 else 'auto', pkt.hex(' '))
    assert not writes
    gains = [e.u32(0xf09d8+i*4) >> 3 for i in (0, 1)]
    print('Initial gain table', gains)
    assert gains == [181, 181]
    # The driver masks to nine bits. Reject underflow rather than wrapping.
    for a, b in [(181, 181), (173, 192), (117, 118), (116, 181), (181, 10)]:
        if min(a, b) < DROP:
            continue
        for channel, code in enumerate((a, b)):
            e.call(0x8ef20, channel, code-DROP)
        assert writes[-1] == (0xe8, (a-DROP)<<3, (b-DROP)<<3)
    print('Gain drop', DROP, 'ratio', 10**(-.035*DROP/20))
    print('Both channel fields verified at stubbed register writer.')


def clipping():
    import rawpy
    import numpy as np
    for n in range(2936, 2940):
        path = ROOT / f'fromcameraimports/L103{n}.RAW'
        if not path.exists():
            continue
        with rawpy.imread(str(path)) as r:
            assert r.black_level_per_channel == [92]*4 and r.white_level == 16383
            x = r.raw_image_visible[8:2632, 16:3952]
            threshold = 92+(16383-92)*100/160
            print(n, 'at ceiling %.3f%%, predicted at 1.6x %.3f%%' %
                  (100*np.mean(x >= 16383), 100*np.mean(x >= threshold)))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable verification.')
    stock = STOCK.read_bytes()
    assert sha256(stock).hexdigest() == STOCK_SHA
    trial(d.pxa_of(stock))
    release = ROOT / 'build/v0.15.0/m8-2_014-patched-info-dial-lens-nr-menu.upd'
    if release.exists():
        import m8_nrmenu
        image = release.read_bytes()
        assert sha256(image).hexdigest() == m8_nrmenu.TRIAL_SHA
        print('v0.15.0')
        trial(d.pxa_of(image))
    clipping()
