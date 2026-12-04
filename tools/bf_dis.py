#!/usr/bin/env python3
"""
Blackfin (BF lump) disassembly helper on top of GNU binutils' bfin-elf-objdump. Read-only.

Needs the blocks from tools/bf_split.py and bfin-elf-objdump (default work/bfin/install/bin; set
BFIN_OBJDUMP to override). Code = the L1 instruction blocks and the L2 blocks of each core
(L2 0xFEB00000-0xFEB1FFFF is shared by both cores); L1 data blocks are data only.

objdump prints the full register value after each .L/.H load ("P0=0xffc01c50"), so constants
are taken from those comments.

    python3 tools/bf_dis.py [--dir work/bf-2.014] funcs [A|B]          function starts (LINK)
    python3 tools/bf_dis.py dis ADDR [N]                               N lines from ADDR
    python3 tools/bf_dis.py func ADDR                                  the function holding ADDR
    python3 tools/bf_dis.py callers ADDR                               CALL / JUMP sites to ADDR
    python3 tools/bf_dis.py xref LO [HI]                               constants / targets in [LO, HI]
    python3 tools/bf_dis.py find REGEX                                 instructions matching REGEX
"""
import bisect, glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJDUMP = os.environ.get('BFIN_OBJDUMP', os.path.join(ROOT, 'work/bfin/install/bin/bfin-elf-objdump'))
LINE = re.compile(r'^([0-9a-f]{8}):\t((?:[0-9a-f]{2} )+)\s*\t?(.*)$')
TARGET = re.compile(r'\b(CALL|JUMP(?:\.[SL])?)\s+0x(?:0x)?([0-9a-f]+)')
VALUE = re.compile(r'\b[RP][0-7]=0x([0-9a-f]+)|\b(?:SP|FP|[IMBL][0-3])=0x([0-9a-f]+)')


def is_code(name):
    a = int(name.split('_')[1], 16)
    return 0xFEB00000 <= a < 0xFEB20000 or 0xFFA00000 <= a < 0xFFA14000 or 0xFF600000 <= a < 0xFF614000


class Bf:
    def __init__(self, d):
        self.dir = d
        self.ins = {}                     # addr -> (core, hex, text)
        for path in sorted(glob.glob(os.path.join(d, '[AB]_*.bin'))):
            name = os.path.basename(path)[:-4]
            if not is_code(name):
                continue
            core, vma = name.split('_')
            cache = path[:-4] + '.dis'
            if not os.path.exists(cache) or os.path.getmtime(cache) < os.path.getmtime(path):
                txt = subprocess.run([OBJDUMP, '-D', '-b', 'binary', '-m', 'bfin',
                                      '--adjust-vma=0x' + vma, path],
                                     capture_output=True, text=True, check=True).stdout
                open(cache, 'w').write(txt)
            for line in open(cache):
                m = LINE.match(line.rstrip('\n'))
                if m:
                    self.ins[int(m.group(1), 16)] = (core, m.group(2).strip(), m.group(3).strip())
        self.addrs = sorted(self.ins)
        self.funcs = [a for a in self.addrs if self.ins[a][2].startswith('LINK')]

    def lines(self, start, n):
        i = bisect.bisect_left(self.addrs, start)
        for a in self.addrs[i:i + n]:
            core, hx, txt = self.ins[a]
            yield a, '%s %08x:  %-24s %s' % (core, a, hx, txt)

    def func_of(self, addr):
        i = bisect.bisect_right(self.funcs, addr) - 1
        return self.funcs[i] if i >= 0 else None

    def func_lines(self, addr):
        start = self.func_of(addr)
        out = []
        for a, s in self.lines(start, 100000):
            if a != start and a in self.funcs:
                break
            out.append(s)
            # stop at the RTS that follows the function's UNLINK
            if self.ins[a][2].startswith('RTS') and any('UNLINK' in x for x in out[-3:]):
                break
        return start, out

    def refs(self, lo, hi):
        for a in self.addrs:
            txt = self.ins[a][2]
            for m in TARGET.finditer(txt):
                if lo <= int(m.group(2), 16) <= hi:
                    yield a
            for m in VALUE.finditer(txt):
                v = int(m.group(1) or m.group(2), 16)
                if lo <= v <= hi:
                    yield a
                    break


def num(s):
    return int(s, 0)


def main():
    args = sys.argv[1:]
    d = os.path.join(ROOT, 'work/bf-2.014')
    if args[:1] == ['--dir']:
        d, args = args[1], args[2:]
    bf = Bf(d)
    cmd = args[0]
    if cmd == 'funcs':
        core = args[1] if len(args) > 1 else None
        fs = [f for f in bf.funcs if core is None or bf.ins[f][0] == core]
        for f in fs:
            print('%s %08x' % (bf.ins[f][0], f))
        print(len(fs), 'functions')
    elif cmd == 'dis':
        for _, s in bf.lines(num(args[1]), num(args[2]) if len(args) > 2 else 40):
            print(s)
    elif cmd == 'func':
        start, out = bf.func_lines(num(args[1]))
        print('; function %08x' % start)
        print('\n'.join(out))
    elif cmd == 'callers':
        t = num(args[1])
        for a in sorted(set(bf.refs(t, t))):
            print('%08x (in %08x)  %s' % (a, bf.func_of(a) or 0, bf.ins[a][2]))
    elif cmd == 'xref':
        lo = num(args[1])
        hi = num(args[2]) if len(args) > 2 else lo
        for a in sorted(set(bf.refs(lo, hi))):
            print('%s %08x (in %08x)  %s' % (bf.ins[a][0], a, bf.func_of(a) or 0, bf.ins[a][2]))
    elif cmd == 'find':
        r = re.compile(args[1])
        for a in bf.addrs:
            if r.search(bf.ins[a][2]):
                print('%s %08x (in %08x)  %s' % (bf.ins[a][0], a, bf.func_of(a) or 0, bf.ins[a][2]))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
