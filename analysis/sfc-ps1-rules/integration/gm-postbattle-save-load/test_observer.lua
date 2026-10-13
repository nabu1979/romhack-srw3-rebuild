-- SPDX-License-Identifier: MIT
-- Table mocks only; no emulated instructions or controller execution.
local source=assert(os.getenv('PHASE67_SOURCE'));local cases,checks=0,0
local function eq(a,b)checks=checks+1;assert(a==b,tostring(a)..' ~= '..tostring(b))end
local function scenario(mode)
 cases=cases+1
 local bytes,hooks,events,files={},{},{},{};local pc,ra,paused,exitcode=0,0,false,nil
 local function put(a,n,v)for i=0,n-1 do bytes[a+i]=math.floor(v/2^(8*i))%256 end end
 local function read(a,n)local v=0;for i=0,n-1 do v=v+(bytes[a+i]or 0)*2^(8*i)end;return v end
 for _,v in ipairs({{0x8013BD28,4,0x8019A218},{0x8013BD34,4,0x8019AC28},{0x8013BD3C,4,0x8019B9C0},{0x8019A288+2,1,9},{0x8019A5F8+2,1,22},{0x8019AD36,2,211},{0x8019AD4C,2,575},{0x8019AD4E,2,80},{0x8019AEBC,2,224},{0x8019AED2,2,443},{0x8019AED4,2,91},{0x8019BB49,1,7}})do put(v[1],v[2],v[3])end
 local cfg={natural=mode=='cold_bad',frames=2,code_words={[0x8007B598]=0},base_observer='BASE'}
 local ro=setmetatable({},{__index=function(_,k)if k=='pc'then return pc elseif k=='GPR'then return {n=setmetatable({},{__index=function(_,n)if n=='ra'then return ra end end,__newindex=function()error('guest register write')end})}end end,__newindex=function()error('guest register write')end})
 local mock={getRegisters=function()return ro end,getMemoryAsFile=function()return{readU8At=function(_,a)return read(a,1)end,readU16At=function(_,a)return read(a,2)end,readU32At=function(_,a)return read(a,4)end,readAt=function(_,n)return string.rep('\0',n)end}end,
 addBreakpoint=function(a,kind,width,name,fn)eq(kind,'Exec');eq(width,4);hooks[a]=fn;return{}end,
 Events={createEventListener=function(name,fn)events[name]=fn;return{}end},pauseEmulator=function()paused=true end,quit=function(n)exitcode=n end,GPU={takeScreenShot=function()return{width=1,height=1,bpp=0,data='\0\0'}end}}
 local env=setmetatable({PCSX=mock,os={getenv=function()return'ROOT'end},io={open=function(path)files[path]='';return{write=function(_,x)files[path]=files[path]..x end,close=function()end}end},dofile=function(path)if path=='ROOT/config.lua'then return cfg else eq(path,'BASE')end end},{__index=_G})
 assert(loadfile(source..'/observer.lua','t',env))()
 if mode=='bad_restore'or mode=='cold_bad'then put(0x8007B598,4,1)end
 if mode~='dormant'and mode~='cold_bad'then events['ExecutionFlow::SaveStateLoaded']()end
 if mode=='actual'or mode=='dormant'then pc=0x8007B598;ra=0x80095284;hooks[pc]()
 elseif mode=='commit'then pc=0x800957A8;hooks[pc]()
 elseif mode=='cold_bad'then pc=0x800688D0;hooks[pc]()
 elseif mode=='prediction'then pc=0x8007B598;ra=0x8008D5A8;hooks[pc]();events['GPU::Vsync']();events['GPU::Vsync']()end
 if mode=='prediction'then
  eq(paused,false);eq(exitcode,nil);assert(files['ROOT/final-resources.json']:find('"prediction_entries":1',1,true));assert(files['ROOT/final-resources.json']:find('"ammo":7',1,true));checks=checks+2
 elseif mode=='dormant'then eq(paused,false);eq(exitcode,nil)
 else eq(paused,true);eq(exitcode,71);assert(files['ROOT/stop.json']:find('"before_instruction":true',1,true));checks=checks+1 end
end
for _,mode in ipairs({'prediction','actual','commit','bad_restore','cold_bad','dormant'})do scenario(mode)end
print('Postbattle observer table mocks: '..cases..' cases, '..checks..' checks; no game execution.')
