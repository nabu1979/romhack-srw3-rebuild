// SPDX-License-Identifier: MIT
// Bounded local decompilation of explicitly supplied function entry addresses.
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import java.nio.file.*;
public class TargetFunctions extends GhidraScript {
 public void run() throws Exception {
  String[] args=getScriptArgs();StringBuilder out=new StringBuilder();
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  for(int k=1;k<args.length;k++) {
   Address a=toAddr(Long.decode(args[k]));disassemble(a);
   Function f=getFunctionAt(a);if(f==null)f=createFunction(a,"target_"+a.toString());
   out.append("\n// ").append(a).append("\n");
   if(f==null){out.append("No function\n");continue;}
   DecompileResults r=d.decompileFunction(f,15,monitor);
   out.append(r.decompileCompleted()?r.getDecompiledFunction().getC():r.getErrorMessage());
  }
  d.dispose();Files.writeString(Path.of(args[0]),out.toString());
 }
}
