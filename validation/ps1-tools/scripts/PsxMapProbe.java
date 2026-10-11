// SPDX-License-Identifier: MIT
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.lang.*;
import ghidra.program.model.mem.*;
import java.nio.file.*;
import java.util.*;
import com.google.gson.GsonBuilder;
public class PsxMapProbe extends GhidraScript {
 public void run() throws Exception {
  Map<String,Object> r=new LinkedHashMap<>();r.put("language",currentProgram.getLanguageID().toString());r.put("format",currentProgram.getExecutableFormat());
  List<String> entries=new ArrayList<>();AddressIterator it=currentProgram.getSymbolTable().getExternalEntryPointIterator();while(it.hasNext())entries.add(it.next().toString());r.put("entries",entries);
  List<Map<String,Object>> blocks=new ArrayList<>();for(MemoryBlock b:currentProgram.getMemory().getBlocks())blocks.add(Map.of("name",b.getName(),"start",b.getStart().toString(),"end",b.getEnd().toString(),"initialized",b.isInitialized(),"execute",b.isExecute(),"write",b.isWrite()));r.put("blocks",blocks);
  Map<String,Object> regs=new LinkedHashMap<>();for(String rn:new String[]{"gp","sp","pc"}){Register reg=currentProgram.getRegister(rn);regs.put(rn,reg==null?"missing":String.valueOf(currentProgram.getProgramContext().getValue(reg,toAddr(0x80010000L),false)));}r.put("entry_context",regs);
  byte[] bs=new byte[16];currentProgram.getMemory().getBytes(toAddr(0x80010000L),bs);List<Integer> vals=new ArrayList<>();for(byte b:bs)vals.add(b&255);r.put("entry_bytes",vals);
  disassemble(toAddr(0x80010000L));r.put("first_instruction",String.valueOf(getInstructionAt(toAddr(0x80010000L))));r.put("data_word",Integer.toUnsignedLong(currentProgram.getMemory().getInt(toAddr(0x80010f00L))));
  Files.writeString(Path.of(getScriptArgs()[0]),new GsonBuilder().setPrettyPrinting().create().toJson(r)+"\n");
 }
}
