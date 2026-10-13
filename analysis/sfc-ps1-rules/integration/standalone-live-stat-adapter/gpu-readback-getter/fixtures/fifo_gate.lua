-- Finite fixture gate. No GPU access or writes; reads only supplied observations.
-- This is not installed into the game observer.
local M={}
local function uint(v,max)return type(v)=='number'and v==v and v>=0 and v<=max and v%1==0 end
local function fail(why)return false,why end
function M.check(v)
 if type(v)~='table'then return fail('missing_observation')end
 if v.enabled~=true then return fail('disabled_handle')end
 if v.width~=4 or v.address~=0x1f8010a8 or v.cause~='Lua Breakpoint' or v.opcode~=0xad090008 then return fail('not_starting_sw')end
 if v.pending~=0x01000200 then return fail('chcr_mode')end
 if v.dpcr_enabled~=true then return fail('dma_disabled')end
 if v.mode_ok~=true then return fail('emulator_mode')end
 if not uint(v.bcr,0xffffffff)then return fail('bcr_domain')end
 local W=math.floor(v.bcr/65536)*(v.bcr%65536)
 if W==0 then return fail('zero_count')end
 if W>math.floor(0x7fffffff/4)then return fail('count_overflow')end
 if not uint(v.madr,0xffffffff)then return fail('madr_domain')end
 local seg=math.floor(v.madr/0x10000000)
 local low=v.madr%0x10000000
 if not(seg==0 or seg==8 or seg==10)or low>=0x800000 then return fail('madr_domain')end
 if v.madr%4~=0 then return fail('madr_alignment')end
 local A=low%0x200000;local L=4*W
 if A+L>0x200000 then return fail('ram_wrap')end
 if type(v.fifo)~='table'or v.fifo.ok~=true then return fail('fifo_unknown_or_error')end
 local f=v.fifo
 if type(v.token)~='string'or v.token=='' then return fail('fifo_stale')end
 if f.token~=v.token or f.confirm_token~=v.token then return fail('fifo_stale')end
 if not uint(f.value,0x1fffffffffffff)or not uint(f.confirm,0x1fffffffffffff)then return fail('fifo_invalid')end
 if f.value~=f.confirm then return fail('fifo_changed')end
 if f.value%4~=0 then return fail('fifo_alignment')end
 if f.value>L then return fail('fifo_excess')end
 if type(v.protected)~='table'or #v.protected==0 then return fail('protected_missing')end
 for _,r in ipairs(v.protected)do
  if type(r)~='table'or not uint(r.start,0x1fffff)or not uint(r.stop,0x200000)or r.start>=r.stop then return fail('protected_invalid')end
  if A<r.stop and r.start<A+L then return fail('protected_overlap')end
 end
 return true,{start=A,stop=A+L,words=W,bytes=L,fifo_bytes=f.value}
end
return M
