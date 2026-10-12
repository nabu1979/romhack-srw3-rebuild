# SPDX-License-Identifier: MIT
"""Derive read-only native title/cache observers from the immutable cache07 sources.

Only fresh dedicated outputs are allowed. The source transforms keep original
cache guards and add a separate copied400B title-code owner plus native job checks.
"""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'episode-title/index-cache-native/private/frozen-07'
def need(x,m):
 if not x:raise ValueError(m)
def swap(s,a,b):
 need(s.count(a)==1,'Unique source anchor '+a[:70]);return s.replace(a,b)
def sha(x):return hashlib.sha256(x).hexdigest()
def cache_source():
 s=(SOURCE/'observe_native_cache.lua').read_text();need(sha(s.encode())=='afb7d1d61af8dba6e033f09bf49d3a22d68ee91f37226daad93039b43f739b23','Pinned cache observer07')
 s=swap(s,' local ready=false;', ''' local T={base=0x8015e174,n=400,carrier=0x8013be70,code_bytes=360,copied=false,stores=0,reads=0,clears=0,released=false}
 T.expected=C.expectedExe:sub(0x12be70+1,0x12c000)
 assert(#T.expected==400 and T.expected:sub(361)==string.rep(string.char(0),40),'Title carrier360 pluszero40')
 local function codeOwner(pc)
  if pc>=HELPER and pc+4<=HELPER+M.helper.bytes and pc%4==0 then return expectedHelper,pc-HELPER,'cache'end
  if pc>=T.base and pc+4<=T.base+T.code_bytes and pc%4==0 then return T.expected,pc-T.base,'title'end
 end
 local ready=false;''')
 s=swap(s,'overlap(p,n,phys(ARENA),N))or', 'overlap(p,n,phys(ARENA),N+T.n))or')
 s=swap(s,"  if candidate and copied then assert(bytes(HELPER,M.helper.copy_bytes)==expectedCopy,'Copied native helper and padding changed')end", "  if candidate and copied then assert(bytes(HELPER,M.helper.copy_bytes)==expectedCopy,'Copied native helper and padding changed')end\n  if candidate and T.copied then assert(bytes(T.base,T.n)==T.expected,'Title helper and zero tail changed')end")
 s=swap(s,'for off=0,#expectedHelper-4,4 do\n   local a,b,c,d=expectedHelper:byte(off+1,off+4)', 'for off=0,#expectedHelper+T.code_bytes-4,4 do\n   local joined=expectedHelper..T.expected:sub(1,T.code_bytes);local a,b,c,d=joined:byte(off+1,off+4)')
 s=swap(s,'local inside=epc>=HELPER and epc+4<=HELPER+M.helper.bytes and epc%4==0','local inside=codeOwner(epc)~=nil')
 s=swap(s,"assert(a==v1 and v1==epc and epc%4==0 and epc>=HELPER and epc+4<=HELPER+M.helper.bytes,'BIOS EPC reader is aligned helper instruction only')", "assert(a==v1 and v1==epc and codeOwner(epc),'BIOS EPC reader is aligned exact cache/title helper instruction only')")
 s=swap(s,'local off=epc-HELPER;local a1,b1,c1,d1=expectedHelper:byte(off+1,off+4)', 'local code,off,owner=codeOwner(epc);local a1,b1,c1,d1=code:byte(off+1,off+4)')
 s=swap(s,'if not overlap(p,n,phys(ARENA),N)then return end','if not overlap(p,n,phys(ARENA),N+T.n)then return end')
 s=swap(s,"assert(copied and flushed and p>=phys(HELPER)and p+4<=phys(HELPER)+M.helper.bytes and n==4,'Execution outside copied/flushed helper')\n   local off=p-phys(HELPER);local a1,b1,c1,d1=expectedHelper:byte(off+1,off+4)", "local code,off,code_owner=codeOwner(0x80000000+p)\n   assert(copied and flushed and T.copied and code and n==4,'Execution outside copied/flushed cache/title helper')\n   local a1,b1,c1,d1=code:byte(off+1,off+4)")
 s=swap(s,"  else\n   assert(pc>=HELPER and pc<HELPER+M.helper.bytes,'Metadata writer outside native helper')", "  elseif overlap(p,n,phys(T.base),T.n)then\n   assert(not T.copied and bootstrapSeen and pc==M.title.copy_store,'Title code writer outside exact bootstrap store');T.stores=T.stores+1\n  else\n   assert(pc>=HELPER and pc<HELPER+M.helper.bytes,'Metadata writer outside native helper')")
 for a,b in [('watch(phys(ARENA),\'Read\',N,','watch(phys(ARENA),\'Read\',N+T.n,'),('watch(phys(ARENA)-4,\'Write\',N+4,','watch(phys(ARENA)-4,\'Write\',N+T.n+4,'),('watch(phys(ARENA),\'Exec\',N,','watch(phys(ARENA),\'Exec\',N+T.n,')]:s=swap(s,a,b)
 s=swap(s,"  bp(M.labels.flush_call,function()", '''  bp(M.title.copy_begin,function()if not bootMarkers.title_copy_begin then assert(copied and not T.copied,'Second copy after cache copy');mark('title_copy_begin')end end)
  bp(M.title.copy_end,function()
   assert(not T.copied and T.stores==100 and T.reads==100,'Exactly100 title copy read/store pairs')
   assert(bytes(T.base,T.n)==T.expected,'Whole title helper400B copy');T.copied=true;C.save('native-title-helper-copied.bin',bytes(T.base,T.n));mark('title_copy_end')
  end)
  watch(phys(T.carrier),'Read',T.n,function(a,n,c)
   if not ready or T.released then return end
   assert(c=='Lua Breakpoint'and not T.copied and n==4 and tonumber(regs.pc)==M.title.copy_load,'Exclusive title carrier reader before original BSS clear')
   assert(phys(a)==phys(T.carrier)+T.reads*4,'Sequential full carrier reads');T.reads=T.reads+1
  end)
  watch(phys(T.carrier)-4,'Write',T.n+4,function(a,n,c)
   local p=phys(a);if c=='DMA channel 6 write'then p=p+4 end
   if not ready or T.released or not overlap(p,n,phys(T.carrier),T.n)then return end
   assert(c=='Lua Breakpoint'and T.copied and flushed and tonumber(regs.pc)==0x80054284 and n==4,'Only original post-copy BSS writer')
   assert(p==phys(T.carrier)+T.clears*4 and g('r0')==0,'Sequential original zero clear');T.clears=T.clears+1
  end)
  watch(phys(T.carrier),'Exec',T.n,function()if ready and not T.released then error('Title carrier executed rather than copied')end end)
  bp(0x80054298,function()
   assert(T.copied and T.clears==100 and bytes(T.carrier,T.n)==string.rep(string.char(0),T.n),'Original BSS cleared full carrier after copy')
   T.released=true;emit('title_carrier_released',{copied_words=T.stores,read_words=T.reads,cleared_words=T.clears,bytes=T.n})
  end)
  bp(M.labels.flush_call,function()''')
 s=swap(s,"assert(copied and not flushed,'Flush after completed copy')", "assert(copied and T.copied and not flushed,'Flush after completed cache and title copies')")
 s=swap(s,"    calls[f.name]={contract=f,cycles=cycles()", "    if f.name=='title47'then snapshot.v0=u16(g('a1')+2)end -- Original lhu in hook delay commits at shim entry.\n    calls[f.name]={contract=f,cycles=cycles()")
 s=swap(s,"C.save('native-helper-after-bss.bin',bytes(HELPER,M.helper.bytes));C.save('native-arena-after-init.bin',bytes(ARENA,N));mark('init_return')", "C.save('native-helper-after-bss.bin',bytes(HELPER,M.helper.bytes));C.save('native-arena-after-init.bin',bytes(ARENA,N));assert(T.released and bytes(T.base,T.n)==T.expected,'Title code retained after BSS and heap init');C.save('native-title-helper-after-bss.bin',bytes(T.base,T.n));mark('init_return')")
 s=swap(s,'local base=candidate and ARENA+N or ARENA;local size=candidate and 0x99e90 or 0x9a690','local base=candidate and ARENA+N+T.n or ARENA;local size=candidate and 0x99d00 or 0x9a690')
 s=swap(s,'reserved_bytes=candidate and N or 0','reserved_bytes=candidate and N+T.n or 0')
 s=swap(s,'candidate and 0x2484e170 or 0x2484d970','candidate and 0x2484e300 or 0x2484d970')
 s=swap(s,"C.save('native-arena-final.bin',bytes(ARENA,N))", "C.save('native-arena-final.bin',bytes(ARENA,N));assert(T.released and T.copied and bytes(T.base,T.n)==T.expected,'Title owner intact at finish');C.save('native-title-helper-final.bin',bytes(T.base,T.n))")
 s=swap(s,"emit('summary',{candidate=candidate,host_word_writes=0", "emit('summary',{title_code_bytes=T.code_bytes,title_owner_bytes=T.n,title_copy_stores=T.stores,title_carrier_reads=T.reads,title_carrier_clears=T.clears,title_owner_intact=T.copied and bytes(T.base,T.n)==T.expected,title_carrier_released=T.released,candidate=candidate,host_word_writes=0")
 need(not re.search(r'writeU|writeAt|loadSaveState|loadExe',s),'Read-only cache/title observer')
 return s

def display_source(patch_words):
 s=(SOURCE/'observe_native.lua').read_text();need(sha(s.encode())=='a61b316910660f39bae492c4ff17849746f7ea28d45e0d4a0b1abae03686e9e7','Pinned display observer07')
 lo=s.index('local fade46=');hi=s.index('local function hideEnglishSprites()',lo)
 phase='''local fadeSites={[0x80010c7e]={sub=0x46,depth=0,calls=3},[0x801c182f]={sub=0x47,depth=3,calls=2},[0x80010c90]={sub=0x46,depth=0,calls=3}}
local nativeWords=WORDS
local function verifyFadeOriginal()for a,w in pairs(nativeWords)do assert(u32(a)==w,'Permanent native fade word identity')end end
fadeRestore=function(reason)assert(fadeActive,'Closing inactive native fade');emit('native_fade_call_closed',{site=fadeActive.site,reason=reason});fadeActive=nil end
local function enterFade(sub)
 assert(not fadeActive,'Nested native fade invocation');verifyFadeOriginal()
 local a=u32(0x8013bf78);local site=fadeSites[a];if not site then return end
 assert(site.sub==sub and not fadeCompleted[a],'Native fade site/sub/one completion')
 assert(bytes(a-1,3)==string.char(0x70,sub,0x10),'Exact native fade command')
 local st=state();assert(st.selector==1 and st.map==1 and st.vm_depth==site.depth,'First-episode fade scope')
 assert(st.cd_pending==0 and st.cd_state==2 and bit.band(st.map_flags,1)==1 and st.overlay_enable0==0 and st.overlay_enable1==0,'Fade readiness/visibility')
 if sub==0x47 then assert(titleJobEnded and englishPatched and holdSteps==179,'47 after original root and hold')end
 if a==0x80010c90 then assert(fadeCompleted[0x801c182f]and titleReturn,'Following46 after title return')end
 local phase=u32(0x8013bfa0);fadeCalls[a]=(fadeCalls[a]or 0)+1
 assert(fadeCalls[a]<=site.calls and phase==(sub==0x46 and fadeCalls[a]-1 or(fadeCalls[a]==1 and 0 or 2)),'Native phase/call protocol')
 fadeActive={site=a,sub=sub,phase=phase,registers=gprs()};emit('native_fade_handler_enter',{site=a,sub=sub,phase=phase,call=fadeCalls[a]})
end
local function leaveFade(sub)
 if not fadeActive then verifyFadeOriginal();return end
 local a=fadeActive;assert(a.sub==sub and u32(0x8013bf78)==a.site,'Native fade return scope')
 for _,n in ipairs({'s0','s1','s2','s3','s4','s5','s6','s7','gp','sp','s8','ra'})do assert(g(n)==a.registers[n],'Native fade restores original callee-saved '..n)end
 local ret=g('v0');local flags=u16(0x80155800)
 assert(bit.band(flags,0x2001)==1 and(ret==0 or ret==0x6002),'Native yielded flags/return')
 if ret==0x6002 then assert(fadeCalls[a.site]==fadeSites[a.site].calls,'Native terminal calls');fadeCompleted[a.site]=true end
 emit('native_fade_handler_return',{site=a.site,sub=sub,phase=u32(0x8013bfa0),call=fadeCalls[a.site],return_value=ret,flags=flags,coefficient=u16(0x80155802)})
 fadeRestore('normal-return')
end
bp(0x800d9954,'native46 entry',function()enterFade(0x46)end)
bp(0x800d9b40,'native46 return',function()leaveFade(0x46)end)
bp(0x800d9b48,'native47 entry',function()enterFade(0x47)end)
bp(0x800d9cf8,'native47 return',function()leaveFade(0x47)end)
'''.replace('WORDS','{'+','.join('[%d]=%d'%(a,w)for a,w in sorted(patch_words.items()))+'}')
 s=s[:lo]+phase+s[hi:];lo=s.index('local function hideEnglishSprites()');hi=s.index('\nlocal selected=',lo)
 english='''local nativeEnglish={created={},creation_count=0,render_decisions=0,draw_passes=0,toggles=0,committed=0,pending=nil}
local englishEntries={[0x801c1bb2]=true,[0x801c1bee]=true,[0x801c1bf8]=true,[0x801c1c76]=true,[0x801c1cc8]=true,[0x801c1cd2]=true}
local function isEnglish(o)return valid(o,40)and bit.rshift(u16(o+8),8)==2 and(u8(o+8)==13 or u8(o+8)==22 or u8(o+8)==24)end
local function hideEnglishSprites()
 assert(not englishPatched and u16(0x801533ae)==199 and u16(0x801533ee)==65,'Native title group identity')
 local base=u32(0x8015336c)+199*14;assert(valid(base,65*14),'Native sprite definitions range')
 local before=bytes(base,65*14)
 for _,d in ipairs({{13,16,24},{22,80,24},{24,112,24}})do local a=base+d[1]*14;assert(u16(a+2)==2 and u8(a+6)==d[2]and u8(a+7)==d[3],'Original English geometry retained')end
 assert(u8(0x801c1bce)==0xc4 and u8(0x801c1ca8)==0xc4,'Two native draw-disable job bytes')
 save('sprite-definitions-before.bin',before);save('sprite-definitions-after.bin',before)
 englishPatched=true;englishDefinitions={base=base,expected=before}
 hit('english_native_job_verified',{sprite_base=base,geometry_changed_bytes=0,host_write_bytes=0,job_changed_bytes=2})
end
bp(0x8005c3c8,'native English creation committed',function()
 if not titleStart or titleReturn then return end
 local o=g('t0');if englishEntries[u32(o+0x10)]then
  assert(bit.band(u32(o),3)==1 and u16(o+12)==256 and u16(o+14)==256,'English starts active but non-drawing')
  nativeEnglish.creation_count=nativeEnglish.creation_count+1;nativeEnglish.created[o]=true;emit('english_creation_nondrawing',{object=o,script=u32(o+0x10),flags=u32(o)})
 end
end)
bp(0x8005c800,'native English renderer decision',function()
 if not titleStart or titleReturn then return end
 local o=g('t6');if isEnglish(o)and bit.band(g('a0'),1)==1 then
  assert(g('a0')==u32(o)and bit.band(g('a0'),2)==0 and g('v1')==1,'English never passes renderer, including before C4')
  nativeEnglish.render_decisions=nativeEnglish.render_decisions+1
 end
end)
bp(0x8005c808,'native English draw pass forbidden',function()
 if titleStart and not titleReturn and isEnglish(g('t6'))then nativeEnglish.draw_passes=nativeEnglish.draw_passes+1;error('English draw pass before/after C4')end
end)
bp(0x80060288,'native English C4',function()
 if not titleStart or titleReturn then return end
 local p=g('a1');if p==0x801c1bce or p==0x801c1ca8 then
  assert(isEnglish(g('a0'))and bit.band(u32(g('a0')),3)==1,'Only original English objects at C4')
  assert(not nativeEnglish.pending,'No overlapping C4');nativeEnglish.pending={object=g('a0'),flags=u32(g('a0'))};nativeEnglish.toggles=nativeEnglish.toggles+1;emit('english_c4',{object=g('a0'),script=p,index=u8(g('a0')+8),flags=u32(g('a0'))})
 end
end)
bp(0x80060298,'native English C4 committed',function()
 local p=nativeEnglish.pending;if not p then return end
 assert(g('a0')==p.object and u32(p.object)==bit.band(p.flags,0xfffffffd)%4294967296,'Only English draw bit cleared')
 nativeEnglish.pending=nil;nativeEnglish.committed=nativeEnglish.committed+1
end)
'''
 s=s[:lo]+english+s[hi:]
 s=swap(s,"assert(fadeWordWrites==44 and fadeChangedBytes==80,'Exact bounded fade write totals');loopFrame=frame", "assert(fadeWordWrites==0 and fadeChangedBytes==0 and writes==0,'Zero host display writes');assert(nativeEnglish.creation_count==15 and nativeEnglish.toggles==15 and nativeEnglish.committed==15 and nativeEnglish.pending==nil and nativeEnglish.draw_passes==0 and nativeEnglish.render_decisions>0,'All15 English jobs remain non-drawing');emit('english_native_summary',nativeEnglish);loopFrame=frame")
 need(not re.search(r'mem:write|loadSaveState|loadExe|regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',s),'Read-only display observer')
 return s

def prepare(destination,patch_words):
 destination=Path(destination);need(not destination.exists(),'Fresh observer directory');destination.mkdir(parents=True)
 for name,body in [('observe_native_cache.lua',cache_source()),('observe_native.lua',display_source(patch_words)),('observe_entry.lua',(SOURCE/'observe_entry.lua').read_text())]:
  (destination/name).write_text(body)
 return {p.name:sha(p.read_bytes())for p in destination.iterdir()}
if __name__=='__main__':
 import argparse
 from native_fades import generate
 p=argparse.ArgumentParser();p.add_argument('destination',type=Path);a=p.parse_args();print(json.dumps(prepare(a.destination,generate()['patch_words']),indent=2))
