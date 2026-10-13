-- Native LuaJIT installation smoke only. No guest RAM/register writes or execution.
local root=assert(os.getenv('FIXTURE_RUN'));local ffi=require('ffi')
local function json(v)
 if type(v)=='table'then local out={};for k,x in pairs(v)do out[#out+1]=json(tostring(k))..':'..json(x)end;table.sort(out);return '{'..table.concat(out,',')..'}'end
 if type(v)=='string'then return '"'..v:gsub('[%z\1-\31\\"]',function(c)return string.format('\\u%04x',c:byte())end)..'"'end
 if type(v)=='number'then return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 return 'null'
end
local function dump(name,d)local f=assert(io.open(root..'/'..name,'wb'));f:write(type(d)=='string'and d or json(d)..'\n');f:close()end
local regs=PCSX.getRegisters();local ptr=PCSX.getMemPtr()
local function state()
 local r={pc=tonumber(regs.pc),cycles=tonumber(PCSX.getCPUCycles()),gpr={},cp0={}}
 for i=0,33 do r.gpr[tostring(i)]=tonumber(regs.GPR.r[i])end
 for i=0,31 do r.cp0[tostring(i)]=tonumber(regs.CP0.r[i])end
 return r
end
local result={schema='phase76-native-owner-install-smoke-v1',lua_version=_VERSION,luajit_version=jit.version,initial=state(),events={},stops={}}
dump('before.fullram',ffi.string(ptr,2097152))
local cfg=dofile(root..'/owner_manifest.lua');cfg.verify_session=function()return true end
local M=dofile(root..'/owner_observer.lua')
local h=M.install(cfg,function(kind,data)result.events[#result.events+1]={kind=kind,data=data}end,function(why)result.stops[#result.stops+1]=why end)
result.after_install=state();result.install_summary=h.summary();result.check_alive=h.check_alive()
local handles=assert(_G.standalone_owner_observer_handles)
result.hooks=#handles.hooks;result.listeners=#handles.listeners;result.all_hooks_enabled=true
for _,v in ipairs(handles.hooks)do result.all_hooks_enabled=result.all_hooks_enabled and v:isEnabled()end
collectgarbage('collect')
result.hooks_enabled_after_gc=true;for _,v in ipairs(handles.hooks)do result.hooks_enabled_after_gc=result.hooks_enabled_after_gc and v:isEnabled()end
dump('after_install.fullram',ffi.string(ptr,2097152))
PCSX.softResetEmulator()
result.immediate_after_reset=state();result.reset_summary=h.summary();result.reset_is_stopped=h.is_stopped()
PCSX.nextTick(function()
 result.next_tick=state();result.after_reset_alive=h.check_alive();result.next_tick_summary=h.summary()
 result.pass=result.install_summary.armed and not result.install_summary.stopped and result.check_alive and result.all_hooks_enabled and result.hooks_enabled_after_gc and result.reset_is_stopped and result.reset_summary.rejection=='reset_forbidden'and not result.after_reset_alive and result.next_tick.cycles==0
 dump('result.json',result);print('OWNER_NATIVE_INSTALL_SMOKE '..tostring(result.pass));PCSX.quit(result.pass and 0 or 7)
end)
