// SPDX-License-Identifier: MIT
// Real Ghidra Trace RMI protocol/DB validation without GUI services.
import java.net.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import com.google.gson.GsonBuilder;
import ghidra.app.script.GhidraScript;
import ghidra.app.services.DebuggerTraceManagerService;
import ghidra.debug.api.tracemgr.DebuggerCoordinates;
import ghidra.app.plugin.core.debug.service.tracermi.TraceRmiPlugin;
import ghidra.app.plugin.core.debug.service.tracermi.TraceRmiHandler;
import ghidra.framework.model.Project;
import ghidra.framework.plugintool.PluginTool;
import ghidra.framework.plugintool.util.ServiceListener;
import ghidra.framework.plugintool.util.PluginEventListener;
import ghidra.framework.plugintool.PluginEvent;
import ghidra.trace.model.Trace;
import ghidra.trace.model.target.*;
import ghidra.trace.model.target.path.KeyPath;
import ghidra.program.model.address.*;
import ghidra.trace.model.memory.*;

public class BridgeTraceProbe extends GhidraScript {
    // Only the UI/service host is stubbed. RMI wire implementation and DB are stock Ghidra.
    static class HeadlessHost extends PluginTool {
        final Project project;
        final DebuggerTraceManagerService manager=(DebuggerTraceManagerService)java.lang.reflect.Proxy.newProxyInstance(
            DebuggerTraceManagerService.class.getClassLoader(),new Class[]{DebuggerTraceManagerService.class},(proxy,method,args)-> {
                switch(method.getName()) {
                    case "getCurrent": case "getCurrentFor": return DebuggerCoordinates.NOWHERE;
                    case "getOpenTraces": return Collections.emptyList();
                    case "getCurrentTrace": return null;
                    case "openTrace": case "activate": return null;
                    case "isSaveTracesByDefault": return false;
                    case "toString": return "Headless UI activation sink";
                    default: throw new UnsupportedOperationException("Unexpected UI service call "+method.getName());
                }
            });
        HeadlessHost(Project p) { super(); project=p; }
        @Override public Project getProject() { return project; }
        @Override public <T> T getService(Class<T> c) { return c==DebuggerTraceManagerService.class?c.cast(manager):null; }
        @Override public void addServiceListener(ServiceListener listener) { }
        @Override public void removeServiceListener(ServiceListener listener) { }
        @Override public void addEventListener(Class<? extends PluginEvent> event, PluginEventListener listener) { }
    }
    @Override public void run() throws Exception {
        Path root=Path.of(getScriptArgs()[0]);
        Map<String,Object> result=new LinkedHashMap<>();
        result.put("mode","Stock TraceRmiPlugin/Handler and DBTrace with minimal headless service host; GUI not tested");
        TraceRmiPlugin plugin=new TraceRmiPlugin(new HeadlessHost(state.getProject()));
        var acceptor=plugin.acceptOne(new InetSocketAddress("127.0.0.1",0));
        InetSocketAddress address=(InetSocketAddress)acceptor.getAddress();
        Files.writeString(root.resolve("results/rmi-address.txt"),"127.0.0.1:"+address.getPort());
        println("BRIDGE_LISTEN "+address);
        TraceRmiHandler connection=(TraceRmiHandler)acceptor.accept();
        Trace trace=connection.waitForTrace(20000);
        trace.addConsumer(this);
        try {
            long until=System.currentTimeMillis()+25000;
            while (!Files.exists(root.resolve("results/gdb-done.json")) && System.currentTimeMillis()<until && !connection.isClosed()) Thread.sleep(100);
            if (!Files.exists(root.resolve("results/gdb-done.json"))) throw new IllegalStateException("No GDB completion marker");
            long snap=connection.getLastSnapshot(trace);
            result.put("trace_name",trace.getName());result.put("trace_path",trace.getDomainFile().getPathname());
            result.put("language",trace.getBaseLanguage().getLanguageID().toString());result.put("snapshot",snap);
            Map<String,Object> regs=new LinkedHashMap<>();
            TraceObject obj=trace.getObjectManager().getObjectByCanonicalPath(KeyPath.parse("Inferiors[1].Threads[1].Stack[0].Registers"));
            for(String name:List.of("pc","s0","a0","v0","t0","ra")) {
                TraceObjectValue v=obj==null?null:obj.getAttribute(snap,name);
                regs.put(name,v==null?null:v.getValue());
            }
            result.put("register_attributes",regs);
            AddressSpace regSpace=trace.getBaseAddressFactory().getAddressSpace("Inferiors[1].Threads[1].Stack[0].Registers");
            Map<String,Object> regValues=new LinkedHashMap<>();
            if(regSpace!=null) {
                TraceMemorySpace memory=trace.getMemoryManager().getMemorySpace(regSpace,false);
                for(String name:List.of("pc","s0","a0","v0","t0","ra")) {
                    var reg=trace.getBaseLanguage().getRegister(name);
                    var value=memory.getValue(snap,reg);
                    regValues.put(name,value==null?null:value.getUnsignedValue().toString(16));
                }
            }
            result.put("register_database",regValues);
            for(long start:new long[]{0x80010e00L,0x10e00L}) {
                Address a=trace.getBaseAddressFactory().getDefaultAddressSpace().getAddress(start);
                ByteBuffer bytes=ByteBuffer.allocate(32).order(ByteOrder.LITTLE_ENDIAN);
                int count=trace.getMemoryManager().getBytes(snap,a,bytes);
                List<Long> words=new ArrayList<>();for(int i=0;i<8;i++) words.add(Integer.toUnsignedLong(bytes.getInt(i*4)));
                result.put("ram_"+Long.toHexString(start),Map.of("count",count,"state",trace.getMemoryManager().getState(snap,a).toString(),"words",words));
            }
            trace.save("Verified live GDB fixture trace",monitor);
            result.put("saved",true);
            Files.writeString(root.resolve("results/trace-readback.json"),new GsonBuilder().setPrettyPrinting().create().toJson(result)+"\n");
            Files.writeString(root.resolve("results/trace-readback-done"),"done\n");
            println("BRIDGE_TRACE_READBACK "+result);
            long end=System.currentTimeMillis()+5000;while(!connection.isClosed()&&System.currentTimeMillis()<end) Thread.sleep(50);
        } finally { connection.close(); trace.release(this); acceptor.close(); }
    }
}
