// SPDX-License-Identifier: MIT
// Authored fixture: no commercial game or BIOS bytes.
import ghidra.app.script.GhidraScript;
import ghidra.app.emulator.EmulatorHelper;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.pcode.*;
import ghidra.program.model.mem.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import com.google.gson.GsonBuilder;

public class MipsProbe extends GhidraScript {
  List<Map<String,Object>> rows=new ArrayList<>();
  byte[] words(int... ws) { ByteBuffer b=ByteBuffer.allocate(ws.length*4).order(ByteOrder.LITTLE_ENDIAN);for(int w:ws)b.putInt(w);return b.array(); }
  void test(String name,long site,int[] code,int steps,long t0,long t1,Map<String,Long> expected) throws Exception {
    Address a=toAddr(site);byte[] bs=words(code);
    clearListing(a,a.add(0x3f));currentProgram.getMemory().setBytes(a,bs);disassemble(a);
    Map<String,Object> r=new LinkedHashMap<>();r.put("name",name);r.put("address",a.toString());r.put("expected_ps1_no_irq",expected);
    List<Map<String,Object>> ins=new ArrayList<>();
    for(int off=0;off<bs.length;off+=4){Instruction i=getInstructionAt(a.add(off));Map<String,Object> ir=new LinkedHashMap<>();ir.put("address",a.add(off).toString());ir.put("text",i==null?"undecoded":i.toString());List<String> pc=new ArrayList<>();if(i!=null)for(PcodeOp op:i.getPcode())pc.add(op.toString());ir.put("pcode",pc);ins.add(ir);}
    r.put("instructions",ins);
    EmulatorHelper e=new EmulatorHelper(currentProgram);
    try {e.writeRegister("pc",site);e.writeRegister("t0",t0);e.writeRegister("t1",t1);e.writeRegister("v0",0);e.writeRegister("v1",0);e.writeRegister("ra",0);e.writeRegister("a0",0x80010f00L);e.writeMemory(toAddr(0x80010f00L),words(0x22));
      boolean ok=true;List<String> pcs=new ArrayList<>();for(int s=0;s<steps;s++){ok=e.step(monitor);pcs.add(e.getExecutionAddress().toString());if(!ok)break;}
      r.put("step_ok",ok);r.put("error",e.getLastError());r.put("pcs_after_step",pcs);
      Map<String,Long> actual=new LinkedHashMap<>();boolean match=ok;for(String reg:expected.keySet()){long v=e.readRegister(reg).longValue()&0xffffffffL;actual.put(reg,v);match &= v==expected.get(reg);}
      r.put("observed",actual);r.put("matches_ps1_expectation",match);
    }catch(Exception ex){r.put("exception",ex.toString());r.put("matches_ps1_expectation",false);}finally{e.dispose();}
    rows.add(r);println("RESULT "+name+" "+r.get("observed")+" match="+r.get("matches_ps1_expectation"));
  }
  public void run() throws Exception {
    test("branch_taken",0x80010000L,new int[]{0x11090002,0x24020007,0x24020063,0x24030009},1,1,1,Map.of("v0",7L,"pc",0x8001000cL));
    test("branch_not_taken",0x80010040L,new int[]{0x11090002,0x24020007,0x24020063,0x24030009},1,1,2,Map.of("v0",7L,"pc",0x80010048L));
    test("jal_link_delay",0x80010080L,new int[]{0x0c004024,0x24020005,0,0,0x24030009},1,0,0,Map.of("v0",5L,"ra",0x80010088L,"pc",0x80010090L));
    test("load_delay_hazard",0x800100c0L,new int[]{0x8c880000,0x01001021,0x01001821,0},3,0x11,0,Map.of("v0",0x11L,"v1",0x22L));
    test("load_delay_nop_control",0x80010100L,new int[]{0x8c880000,0,0x01001021,0},3,0x11,0,Map.of("v0",0x22L));
    test("load_followed_by_same_register_write",0x80010140L,new int[]{0x8c880000,0x24080033,0x01001021,0},3,0x11,0,Map.of("v0",0x33L));
    test("gte_rtps",0x80010180L,new int[]{0x4a180001,0},1,0,0,Map.of("pc",0x80010184L));
    List<Map<String,Object>> overlays=new ArrayList<>();for(int n=1;n<=2;n++){MemoryBlock mb=currentProgram.getMemory().createInitializedBlock("overlay_"+n,toAddr(0x80018000L),16,(byte)n,monitor,true);overlays.add(Map.of("name",mb.getName(),"start",mb.getStart().toString(),"address_space",mb.getStart().getAddressSpace().getName(),"first_byte",currentProgram.getMemory().getByte(mb.getStart())&255));}
    Map<String,Object> result=new LinkedHashMap<>();result.put("language",currentProgram.getLanguageID().toString());result.put("scope","Ghidra standard MIPS P-code; mathematical PS1 expectations, not independent hardware or emulator validation");result.put("cases",rows);result.put("overlays",overlays);
    Files.writeString(Path.of(getScriptArgs()[0]),new GsonBuilder().setPrettyPrinting().create().toJson(result)+"\n");
  }
}
