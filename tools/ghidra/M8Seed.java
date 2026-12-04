// Disassemble at the hex addresses given as script arguments (code reached only through a jump
// table Ghidra did not decode). Read-only.
// @category M8
import ghidra.app.script.GhidraScript;

public class M8Seed extends GhidraScript {
    @Override
    protected void run() throws Exception {
        for (String a : getScriptArgs()) {
            disassemble(toAddr(Long.parseLong(a, 16)));
        }
        println("M8Seed: seeded " + getScriptArgs().length + " addresses");
    }
}
