-- SPDX-License-Identifier: MIT
-- One paused snapshot-install phase only. No CPU register/PC writes.
local ffi=require('ffi');local bit=require('bit')
local M={}
function M.install(cfg,mem,ram)
 for a,w in pairs(cfg.gates)do assert(tonumber(mem:readU32At(a))==w,'Original instruction gate')end
 for i,v in ipairs(cfg.expected)do assert(tonumber(mem:readU8At(cfg.base+cfg.begin+i-1))==v,'Original scene gate')end
 for i,v in ipairs(cfg.original_code)do assert(ram[bit.band(cfg.code_start,0x1fffff)+i-1]==v,'Original callback gate')end
 local before=ffi.string(ram,0x200000);local wanted={}
 for _,p in ipairs(cfg.patch)do local off=bit.band(cfg.base+p[1],0x1fffff);ram[off]=p[3];wanted[off+1]=true end
 for i,v in ipairs(cfg.native_code)do local off=bit.band(cfg.code_start,0x1fffff)+i-1;ram[off]=v;wanted[off+1]=true end
 local after=ffi.string(ram,0x200000);local changes=0;local code=0;local scenario=0
 for i=1,#before do if before:byte(i)~=after:byte(i)then assert(wanted[i],'RAM change outside explicit ownership');changes=changes+1;if i>bit.band(cfg.code_start,0x1fffff)and i<=bit.band(cfg.code_start,0x1fffff)+#cfg.native_code then code=code+1 else scenario=scenario+1 end end end
 assert(scenario==6 and code==cfg.code_changed_bytes,'Unexpected installation diff')
 return {changed_bytes=scenario,code_changed_bytes=code,total_changed_bytes=changes,installation='paused_snapshot_copy',cpu_register_writes=0}
end
return M
