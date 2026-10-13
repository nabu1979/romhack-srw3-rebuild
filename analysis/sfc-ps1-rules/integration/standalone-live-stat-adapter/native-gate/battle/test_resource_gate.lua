-- SPDX-License-Identifier: MIT
-- Table-backed observer tests. No emulator/native CPU invocation.
local root=assert(os.getenv('PHASE76_TEST_ROOT'));local base=assert(os.getenv('PHASE76_ORIGINAL'));local ours=assert(os.getenv('PHASE76_SOURCE'))
local C=dofile(base..'/resource_contract.lua');local assertions=0
local function eq(a,b,msg)assertions=assertions+1;assert(a==b,(msg or'check')..':'..tostring(a)..'/'..tostring(b))end
local function serialize(t)local a={};for k,v in pairs(t)do a[#a+1]='['..k..']='..v end;return '{'..table.concat(a,',')..'}'end
local function scenario(name,mode)
 local work=root..'/'..name;local mem,hooks,events={},{},{};local paused,exitcode=false,nil
 local function put(a,n,v)for i=0,n-1 do mem[a+i]=math.floor(v/2^(8*i))%256 end end
 local function read(a,n)local v=0;for i=0,n-1 do v=v+(mem[a+i]or 0)*2^(8*i)end;return v end
 local code={};for _,p in ipairs(C.points)do code[p.pc]=0 end
 code[0x80095A90]=0x92840000;code[0x80095A98]=0x34A50080;code[0x80095DA8]=0
 for _,s in ipairs(C.stores)do code[s.pc]=(s.width==1 and 40 or 41)*2^26+({v1=3,a0=4})[s.base]*2^21+2*2^16+s.offset;code[s.post_pc]=0 end
 for a,v in pairs(code)do put(a,4,v)end
 put(0x8013BD28,4,0x8019A218);put(0x8013BD34,4,0x8019AC28);put(0x8013BD3C,4,0x8019B9C0)
 for _,t in ipairs({{62,22,224,800,91},{7,9,211,900,80}})do local u=0x8019A218+t[1]*16;local r=0x8019AC28+t[2]*30;put(u+2,1,t[2]);put(r,2,t[3]);put(r+16,1,t[2]);put(r+22,2,t[4]);put(r+24,2,t[5])end
 put(0x8013BFFC,1,62);put(0x8013BFFD,1,7);put(0x8013C0AC,1,1);put(0x8013C0AD,1,2)
 put(0x8013C110,2,3);put(0x8013C112,2,325);put(0x8013C108,2,2);put(0x8013C10A,2,357)
 for i,a in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278})do put(0x80052818+4*(i-1),4,a)end
 put(0x8019BB49,1,8);put(0x8019B000,1,1)
 local f=assert(io.open(work..'/config.lua','w'));f:write('return {coldboot=true,frames=3,event_cap=1000,expected_commit_count=1,actions={},screenshots=false,raw_index_width=1,contract_path='..string.format('%q',base..'/resource_contract.lua')..',code_words='..serialize(code)..',provenance={redux_build="396",bios="OpenBIOS"}}');f:close()
 local regs={pc=0,GPR={n={}}};local r=regs.GPR.n
 for _,n in ipairs({'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'})do r[n]=0 end
 local mock={getRegisters=function()return regs end,getMemoryAsFile=function()return{readU8At=function(_,a)return read(a,1)end,readU16At=function(_,a)return read(a,2)end,readU32At=function(_,a)return read(a,4)end,readAt=function(_,n,a)return string.rep('\0',n)end}end,getCPUCycles=function()return 0 end,
 addBreakpoint=function(pc,kind,width,label,fn)eq(kind,'Exec');eq(width,4);assert(not hooks[pc]);hooks[pc]=fn;return{}end,
 pauseEmulator=function()paused=true end,quit=function(c)exitcode=c end,createSaveState=function()return'mock'end,
 SIO0={slots={{pads={{setOverride=function()error('unexpected input')end,clearOverride=function()end}}}}},CONSTS={PAD={BUTTON={}}},Events={createEventListener=function(e,fn)events[e]=fn;return{}end}}
 local env=setmetatable({PCSX=mock,os=setmetatable({getenv=function(k)if k=='PS1_RESOURCE_RUN'then return work end;return os.getenv(k)end},{__index=os})},{__index=_G})
 local handle=assert(loadfile(ours..'/resource_observer.lua','t',env))().install(dofile(work..'/config.lua'),function()end,function(reason,detail)paused=true;exitcode=72 end);handle.activate()
 local function hit(pc,vals)for k,v in pairs(vals or{})do r[k]=v end;regs.pc=pc;assert(hooks[pc])()end
 hit(0x800957A8);hit(0x800958D8)
 if mode=='wrong_value'then hit(0x80095A64,{v1=0x8019AD36,v0=574})
 elseif mode=='wrong_address'then hit(0x80095A64,{v1=0x8019AEBC,v0=575})
 elseif mode=='helper_en'then hit(0x8007A0A8,{v1=0x8019AD36,v0=80})
 else
  hit(0x80095A64,{v1=0x8019AD36,v0=575});eq(paused,false);put(0x8019AD4C,2,575);hit(0x80095A68)
  if mode=='duplicate'then hit(0x80095A64,{v1=0x8019AD36,v0=575})
  else
   hit(0x80095C0C,{a0=0x8019AD36,v0=80});hit(0x80095C10);hit(0x80095C4C,{v1=0x8019AD36,v0=80});hit(0x80095C50)
   hit(0x80095D20);hit(0x800958D8)
   hit(0x80095A64,{v1=0x8019AEBC,v0=443});put(0x8019AED2,2,443);hit(0x80095A68)
   hit(0x80079FC4,{a0=7,a1=130,ra=0x80095A9C});hit(0x8007A02C,{s0=0x8019B000})
   hit(0x8007A068,{v1=0x8019BB49,v0=7});put(0x8019BB49,1,7);hit(0x8007A06C,{s4=128});hit(0x8007A0AC)
   hit(0x80095C0C,{a0=0x8019AEBC,v0=91});hit(0x80095C10);hit(0x80095C4C,{v1=0x8019AEBC,v0=91});hit(0x80095C50)
   hit(0x80095D20);hit(0x80095D78);hit(0x80095DA4);for _=1,3 do handle.vsync()end;eq(handle.check_complete(),true);exitcode=0
  end
 end
 if mode=='positive'then eq(paused,false);eq(exitcode,0);eq(read(0x8019BB49,1),7)
 else eq(paused,true);eq(exitcode,72)end
end
for _,name in ipairs({'positive','wrong_value','wrong_address','helper_en','duplicate'})do scenario(name,name)end
print('resource_fixed_gate: 5 scenarios, '..assertions..' checks passed')
