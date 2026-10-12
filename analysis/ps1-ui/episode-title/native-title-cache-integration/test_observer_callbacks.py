# SPDX-License-Identifier: MIT
"""Extract three exact frozen Lua callbacks; exercise bounded positive/negative cases."""
import argparse,hashlib,json
from pathlib import Path
PRIVATE=Path(__file__).resolve().parent.parent/'private'
def part(s,start,end):
 if s.count(start)!=1:raise ValueError('Unique callback anchor')
 return s.split(start)[1].split(end,1)[0]
def prepare(source,label):
 source=Path(source);out=PRIVATE/label
 if out.exists():raise ValueError('Fresh test output')
 out.mkdir();display=(source/'observe_native.lua').read_text();cache=(source/'observe_native_cache.lua').read_text()
 carrier=part(cache,"watch(phys(T.carrier)-4,'Write',T.n+4,function(a,n,c)\n",'\n  end)')
 fade='local function leaveFade(sub)\n'+part(display,'local function leaveFade(sub)\n','\nend')+'\nend\n'
 english=part(display,"bp(0x80060298,'native English C4 committed',function()\n",'\nend)')
 lua='''local bit=require('bit');local count=0
local function case(name,want,fn)local ok,err=pcall(fn);assert(ok==want,name..': '..tostring(err));count=count+1 end
local T={carrier=0x8013be70,n=400,copied=true,clears=0,released=false};local ready=true;local flushed=true;local regs={pc=0x80054284};local r={r0=0}
local function g(n)return r[n]end
local function phys(a)return bit.band(a,0x1fffffff)end
local function overlap(a,n,b,m)return a<b+m and b<a+n end
local function carrier(a,n,c)
'''+carrier+'''
end
case('immediately before nonintersection',true,function()carrier(T.carrier-4,4,'Lua Breakpoint');assert(T.clears==0)end)
case('immediately before crossing',false,function()carrier(T.carrier-4,8,'Lua Breakpoint')end)
case('tail crossing',false,function()carrier(T.carrier+398,4,'Lua Breakpoint')end)
case('wrong PC',false,function()regs.pc=0x80054288;carrier(T.carrier,4,'Lua Breakpoint')end);regs.pc=0x80054284
case('before copy',false,function()T.copied=false;carrier(T.carrier,4,'Lua Breakpoint')end);T.copied=true
case('before flush',false,function()flushed=false;carrier(T.carrier,4,'Lua Breakpoint')end);flushed=true
case('nonzero source',false,function()r.r0=1;carrier(T.carrier,4,'Lua Breakpoint')end);r.r0=0
case('wrong order',false,function()carrier(T.carrier+4,4,'Lua Breakpoint')end)
case('foreign DMA',false,function()carrier(T.carrier,4,'DMA channel 3 write')end)
case('DMA6 address normalization crossing',false,function()carrier(T.carrier-4,4,'DMA channel 6 write')end)
case('DMA6 normalized nonintersection',true,function()carrier(T.carrier-8,4,'DMA channel 6 write');assert(T.clears==0)end)
case('exact100 original clear words',true,function()for i=0,99 do carrier(T.carrier+i*4,4,'Lua Breakpoint')end;assert(T.clears==100)end)
case('released owner',true,function()T.released=true;carrier(T.carrier,4,'Lua Breakpoint');assert(T.clears==100)end)
local fadeActive;local fadeCalls={[0x80010c7e]=3};local fadeSites={[0x80010c7e]={calls=3}};local fadeCompleted={};local words={[0x8013bf78]=0x80010c7e,[0x8013bfa0]=2,[0x80155800]=1,[0x80155802]=0};local emitted=0
local function u32(a)return assert(words[a])end
local function u16(a)return u32(a)end
local function verifyFadeOriginal()end
local function emit(...)emitted=emitted+1 end
local function fadeRestore(reason)assert(reason=='normal-return');fadeActive=nil end
local function active(ret)
 r.v0=ret;local saved={};for i,n in ipairs({'s0','s1','s2','s3','s4','s5','s6','s7','gp','sp','s8','ra'})do r[n]=i+10;saved[n]=r[n]end
 fadeActive={sub=0x46,site=0x80010c7e,registers=saved}
end
'''+fade+'''
case('fade ordinary yield',true,function()active(0);leaveFade(0x46);assert(not fadeActive and emitted==1)end)
case('fade terminal return',true,function()active(0x6002);leaveFade(0x46);assert(fadeCompleted[0x80010c7e]and not fadeActive and emitted==2)end)
case('fade wrong saved register',false,function()active(0);r.s2=r.s2+1;leaveFade(0x46)end)
case('fade wrong flags',false,function()active(0);words[0x80155800]=0x2001;leaveFade(0x46)end);words[0x80155800]=1
case('fade unrelated inactive',true,function()fadeActive=nil;leaveFade(0x47)end)
local nativeEnglish={pending=nil,committed=0}
local function english()
'''+english+'''
end
case('C4 positive high bit unsigned',true,function()r.a0=0x80160000;words[r.a0]=0x80000001;nativeEnglish.pending={object=r.a0,flags=0x80000003};english();assert(nativeEnglish.committed==1 and not nativeEnglish.pending)end)
case('C4 only drawbit',true,function()words[r.a0]=0x11;nativeEnglish.pending={object=r.a0,flags=0x13};english();assert(nativeEnglish.committed==2)end)
case('C4 other bit changed rejected',false,function()words[r.a0]=0x1;nativeEnglish.pending={object=r.a0,flags=0x13};english()end)
return count
'''
 p=out/'callback-tests.lua';p.write_text(lua)
 evidence={'source_sha256':{x.name:hashlib.sha256(x.read_bytes()).hexdigest()for x in source.glob('*.lua')},'extracted_callbacks':3,'expected_cases':21,'fixture_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 (out/'manifest.json').write_text(json.dumps(evidence,indent=2)+'\n');print(str(p));return p
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('label');a=p.parse_args();prepare(a.source,a.label)
