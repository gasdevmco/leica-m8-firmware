// Pre-analysis for the M8 body controller (M16C/62P flash image at 0xC0000, M16C/60:LE:16:default):
// seed disassembly at the fixed vectors (0xFFFDC-0xFFFFF) and at the 64 variable vectors (INTB =
// 0xD4000, set by LDINTB at reset; 4-byte entries) and at every ENTER prologue. Read-only analysis.
// @category M8
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;

public class M16CPre extends GhidraScript {
    @Override
    protected void run() throws Exception {
        seed(0xFFFDCL, 9);
        seed(0xD4000L, 64);
        // compiled functions start with ENTER #n (7C F2 nn): seed each one in the code areas
        byte[] img = getBytes(toAddr(0xC0000L), 0x40000);
        int n = 0;
        for (int i = 0x2B00; i + 1 < img.length; i++) {
            if ((img[i] & 0xFF) == 0x7C && (img[i + 1] & 0xFF) == 0xF2) {
                Address t = toAddr(0xC0000L + i);
                if (getInstructionContaining(t) == null) {
                    disassemble(t);
                    createFunction(t, null);
                    n++;
                }
            }
        }
        println("M16CPre: seeded " + n + " ENTER prologues");
    }

    private void seed(long table, int n) throws Exception {
        for (long a = table; a < table + 4L * n; a += 4) {
            long v = (getInt(toAddr(a)) & 0xFFFFFL);
            if (v >= 0xC0000L && v < 0x100000L) {
                Address t = toAddr(v);
                disassemble(t);
                createFunction(t, null);
                println(String.format("M16CPre: vector %05X -> %05X", a, v));
            }
        }
    }
}
