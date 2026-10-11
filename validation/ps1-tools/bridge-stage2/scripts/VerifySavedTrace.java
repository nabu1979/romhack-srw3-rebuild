// SPDX-License-Identifier: MIT
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import com.google.gson.*;
import ghidra.app.script.GhidraScript;
import ghidra.trace.model.Trace;
import ghidra.trace.model.memory.*;
import ghidra.program.model.address.*;

public class VerifySavedTrace extends GhidraScript {
    @Override public void run() throws Exception {
        Path root=Path.of(getScriptArgs()[0]);
        JsonObject old=JsonParser.parseString(Files.readString(root.resolve("results/trace-readback.json"))).getAsJsonObject();
        String path=old.get("trace_path").getAsString();
        var file=state.getProject().getProjectData().getFile(path);
        Trace trace=(Trace)file.getDomainObject(this,false,false,monitor);
        Map<String,Object> result=new LinkedHashMap<>();boolean passed=true;
        try {
            result.put("trace_path",path);result.put("reopened_in_new_ghidra_process",true);
            Map<String,Long> expected=new LinkedHashMap<>();
            expected.put("pc",0x8001008cL);expected.put("s0",0x80010e00L);expected.put("a0",0x80010f00L);
            expected.put("v0",5L);expected.put("t0",0x504f4331L);expected.put("ra",0x80010078L);
            AddressSpace regs=trace.getBaseAddressFactory().getAddressSpace("Inferiors[1].Threads[1].Stack[0].Registers");
            TraceMemorySpace rm=trace.getMemoryManager().getMemorySpace(regs,false);
            Map<String,String> actual=new LinkedHashMap<>();
            for(var e:expected.entrySet()) {
                var value=rm.getValue(0,trace.getBaseLanguage().getRegister(e.getKey())).getUnsignedValue();
                actual.put(e.getKey(),"0x"+value.toString(16));passed &= value.longValue()==e.getValue();
            }
            result.put("registers",actual);
            List<Long> wanted=List.of(17L,34L,34L,7L,8L,5L,0x80010078L,0x504f4331L);
            for(long start:new long[]{0x80010e00L,0x10e00L}) {
                var a=trace.getBaseAddressFactory().getDefaultAddressSpace().getAddress(start);
                var b=ByteBuffer.allocate(32).order(ByteOrder.LITTLE_ENDIAN);
                int count=trace.getMemoryManager().getBytes(0,a,b);
                List<Long> words=new ArrayList<>();for(int i=0;i<8;i++) words.add(Integer.toUnsignedLong(b.getInt(i*4)));
                boolean known=true;for(int i=0;i<32;i++)known &= trace.getMemoryManager().getState(0,a.add(i))==TraceMemoryState.KNOWN;
                boolean ok=known&&count==32&&words.equals(wanted);passed &= ok;
                result.put("ram_"+Long.toHexString(start),Map.of("all_bytes_known",known,"count",count,"words",words,"match",ok));
            }
            result.put("pass",passed);
            Files.writeString(root.resolve("results/saved-trace-validation.json"),new GsonBuilder().setPrettyPrinting().create().toJson(result)+"\n");
            println("SAVED_TRACE_VALIDATION "+result);
            if(!passed)throw new AssertionError("Saved trace mismatch");
        } finally {trace.release(this);}
    }
}
