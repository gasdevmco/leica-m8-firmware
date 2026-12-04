// Write a plain-text listing of every instruction (with "; function ADDR" lines where functions start,
// and the references each instruction makes) to the file given as the script argument. Read-only.
// @category M8
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.Reference;
import java.io.PrintWriter;

public class M8Listing extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String out = getScriptArgs()[0];
        int n = 0;
        try (PrintWriter w = new PrintWriter(out)) {
            Listing l = currentProgram.getListing();
            for (Instruction i : l.getInstructions(true)) {
                Function f = getFunctionAt(i.getAddress());
                if (f != null)
                    w.printf("%n; function %s%n", f.getEntryPoint());
                StringBuilder refs = new StringBuilder();
                for (Reference r : i.getReferencesFrom())
                    refs.append(' ').append(r.getToAddress());
                w.printf("%s  %-40s%s%n", i.getAddress(), i.toString(),
                         refs.length() > 0 ? "  ;" + refs : "");
                n++;
            }
        }
        println("M8Listing: " + n + " instructions");
    }
}
