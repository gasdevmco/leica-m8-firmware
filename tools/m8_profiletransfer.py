"""In-memory check of the historical stage 13 ARM loader with four modeled tables."""
from pathlib import Path

import m8_inforender as ir


def check_transfer(gamma, models):
    assert len(gamma) == 31760 and len(models) == 4
    tables = {}
    for name, (matrix, curve) in zip(('LEICA', 'CAMSTD', 'GENERIC', 'UVIR'), models):
        data = bytearray(gamma)
        m = 0x1d0 + 7*36
        t = 0x410 + 7*2048
        data[m:m+36] = matrix.astype('<i2').tobytes()
        data[t:t+2048] = curve.tobytes()
        assert len(data) == len(gamma)
        assert data[:m]+data[m+36:t]+data[t+2048:] == gamma[:m]+gamma[m+36:t]+gamma[t+2048:]
        tables[name+'.LUT'] = bytes(data)
    assert tables['LEICA.LUT'] == gamma and len(set(tables.values())) == 4
    stock = Path('firmware/stock/m8-2_014.upd').read_bytes()
    ir.configure(13)
    pxa, _ = ir.build_pxa(stock)
    sym = ir.symbols()
    s = ir.Screen(pxa, ir.gui_lumps(stock), None)
    e = s.e
    e.uc.mem_map(ir.FBOBJ, 0x1000)
    e.uc.mem_map(ir.BUF, 0x10000)
    e.w32(0xd422c, ir.FBOBJ)
    e.w32(ir.DLG, ir.LO+sym['vt_info'])
    ir.card(s, [], [(key, 0x20, len(data)) for key, data in tables.items()])
    sent = []

    def open_file(emu, path, mode, _):
        nonlocal payload
        assert emu.cstr(mode) == 'rb'
        payload = tables[emu.cstr(path).split('\\')[-1]]
        return ir.FILE

    def read_file(emu, handle, ptr, size):
        assert (handle, size) == (ir.FILE, len(payload))
        emu.uc.mem_write(ptr, payload)
        return size

    def send(emu, lut, flag, size):
        assert (lut, flag, size) == (1, 1, len(gamma))
        sent.append(emu.read(emu.uc.reg_read(ir.UC_ARM_REG_R3), size))
        return 0

    e.stubs.update({0x20f18: lambda *_: ir.BUF, 0x20f64: lambda *_: 0,
                    0xa6428: open_file, 0xa4f6c: lambda *_: len(gamma),
                    0xa6a84: read_file, 0xa6498: lambda *_: 0, 0x906c4: send})
    payload = None
    sequence = [0, 1, 2, 3, 0]
    for i in sequence:
        e.uc.mem_write(ir.STATE, bytes([i, 0, 0, 4, 1]))
        s.call(ir.LO+sym['on_key'], ir.DLG, ord('s'))
        assert e.read(ir.STATE+2, 1) == b'\x01'
    assert sent == [list(tables.values())[i] for i in sequence]
    print('Stage 13 ARM loader sent all four tables and restored stock bytes at the stubbed DSP boundary.')
