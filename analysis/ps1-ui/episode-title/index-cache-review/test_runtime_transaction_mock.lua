-- SPDX-License-Identifier: MIT
-- Host-only mocked callbacks. Uses no PCSX process, original RAM or game media.
-- Usage: texlua test_runtime_transaction_mock.lua /path/to/revised/observe_cache.lua
package.preload.bit=function()return require('bit32')end
local runtime=assert(arg[1],'Runtime source required')
local ARENA,DATA,SLOT=0x8015d974,0x8015d998,0x8011d0fc
local BIAS=DATA-179*8
local function model(candidate)
 local mem,bps,events,gpr={},{},{},{}
 local regs={pc=0}
 local function phys(x)return x%0x200000 end
 local function u8(a)return mem[phys(a)]or 0 end
 local function u32(a)local n=0;for i=0,3 do n=n+u8(a+i)*256^i end;return n end
 local function put(a,v)for i=0,3 do mem[phys(a+i)]=math.floor(v/256^i)%256 end end
 local function bytes(a,n)local t={};for i=0,n-1 do t[#t+1]=string.char(u8(a+i))end;return table.concat(t)end
 for i=0,63 do mem[phys(ARENA+i)]=123 end
 local original=bytes(ARENA,64)
 local expectedExe=string.rep('\0',0x12c000)
 for ordinal,source in ipairs({0x8012ab14,0x8012ab98})do
  local t={};for i=0,127 do t[#t+1]=string.char((i*7+ordinal*11)%256)end
  local value=table.concat(t);local offset=source-0x80010000
  expectedExe=expectedExe:sub(1,offset)..value..expectedExe:sub(offset+129)
  for i=0,127 do mem[phys(source+i)]=value:byte(i+1)end
  put(source-4,ordinal==1 and 0x40000001 or 0x60000000)
 end
 put(SLOT,0xffffffff);put(0x800542c8,0x2484d970);put(0x80054280,0x2463d970)
 put(0x80150e58,3008393);put(0x80150dd6,0x00561847)
 local expected={{2263351,24587},{2287938,15178},{2303116,3909}}
 for i=0,2 do local first=expected[i+1][1]-(179+i)*8;put(0x801c0000+(179+i)*8,first);put(0x801c0004+(179+i)*8,first+expected[i+1][2]-4)end
 PCSX={settings={emulator={Debug={Debug=true,PCdrv=false},Dynarec=false,FastBoot=false,['8Megs']=false}},addBreakpoint=function(a,k,n,label,fn)bps[#bps+1]={a=a,k=k,n=n,fn=fn};return {}end}
 local C={expectedExe=expectedExe,mem={writeU32At=function(_,v,a)put(a,v)end},regs=regs,g=function(n)return gpr[n]or 0 end,u8=u8,u16=function(a)return u8(a)+u8(a+1)*256 end,u32=u32,bytes=bytes,cfg={cache_candidate=candidate},safe=function(f)f()end,emit=function(k,v)events[#events+1]={kind=k,value=v}end,save=function()error('No file save permitted')end,valid=function()return true end}
 local hook=assert(loadfile(runtime))()(C)
 local function exec(pc,changes)
  regs.pc=pc;for k,v in pairs(changes or {})do gpr[k]=v end
  for _,b in ipairs(bps)do if b.k=='Exec'and phys(b.a)==phys(pc)then b.fn(pc,4,'Lua Breakpoint')end end
 end
 local function access(kind,a,n,pc,cause)
  regs.pc=pc
  for _,b in ipairs(bps)do if b.k==kind and phys(a)<phys(b.a)+b.n and phys(b.a)<phys(a)+n then b.fn(a,n,cause or 'Lua Breakpoint')end end
 end
 local function store(a,value,pc,extra)
  regs.pc=pc;put(pc,0xad090000);gpr.t0=a;gpr.t1=value
  for k,v in pairs(extra or {})do gpr[k]=v end
  access('Write',a,4,pc)
  put(a,value)
 end
 local function resetMdec(options)
  options=options or {};gpr.sp=0x801f7000
  put(0x801f7010,options.inner or 0x80109954);put(0x801f702c,options.outer or 0x800694c8)
  store(0x1f801824,0x80000000,0x80109c20)
  store(0x1f801824,0x60000000,0x80109c58)
 end
 local function upload(ordinal,options)
  options=options or {}
  local source=ordinal==1 and 0x8012ab14 or 0x8012ab98
  local command=ordinal==1 and 0x40000001 or 0x60000000
  local ret=ordinal==1 and 0x80109c5c or 0x80109c6c
  store(0x1f801820,options.command or command,0x80109d48)
  put(0x1f8010f0,8);put(0x1f801080,options.source or phys(source));put(0x1f801084,options.bcr or 0x10020)
  put(0x801f7018,options.ret or ret)
  if options.corrupt then put(source,0)end
  store(0x1f801088,options.chcr or 0x01000201,options.pc or 0x80109d58,{s1=source-4,s0=0x10020,sp=0x801f7000})
  if not options.skip_next then exec(0x80109d5c)end
  if not options.keep_busy then put(0x1f801088,0);hook.tick()end
 end
 local function startup()
  hook.boot();exec(0x8010b130,{a0=ARENA+64,a1=0x9a650});exec(0x80054308)
 end
 local function start()
  hook.boot();assert(u32(ARENA+24)==0 and u32(0x800542c8)==0x2484d9b0)
  exec(0x8010b130,{a0=ARENA+64,a1=0x9a650});exec(0x80054308)
  assert(u32(0x800542c8)==0x2484d970)
  resetMdec();upload(1);upload(2)
  hook.vm(0x80010be9)
  exec(0x800589bc,{s5=17,s2=189,v0=0,s3=0xffffffff,s6=3,s4=3,s7=0x801c0000})
  assert(u32(ARENA+24)==7)
 end
 local function enter(kind,index,mode)
  exec(kind=='async'and 0x80058d8c or 0x80058fe8,{a0=mode or 17,a2=index,sp=0x801f7000,ra=0x80077770})
  exec(kind=='async'and 0x80058dfc or 0x80059044,{s1=mode or 17,s4=index,v1=SLOT})
 end
 local function leave(kind,result)
  exec(kind=='async'and 0x80058fe0 or 0x8005915c,{v0=result or 0,sp=0x801f7000})
 end
 local function finish()
  hook.vm(0x80010c77);assert(u32(ARENA+24)==0)
  hook.cleanup();assert(bytes(ARENA,64)==original and u32(SLOT)==0xffffffff and u32(0x800542c8)==0x2484d970)
 end
 return {store=store,resetMdec=resetMdec,upload=upload,startup=startup,u32=u32,put=put,bytes=bytes,original=original,hook=hook,events=events,start=start,exec=exec,access=access,enter=enter,leave=leave,finish=finish}
end
local tests=0
local function test(name,fn)local ok,err=pcall(fn);if not ok then error(name..': '..tostring(err))end;tests=tests+1 end
test('control keeps original table',function()local m=model(false);m.start();m.enter('async',179);assert(m.u32(SLOT)==0xffffffff);m.leave('async');m.finish()end)
for _,kind in ipairs({'async','sync'})do
 for index=179,181 do
  test(kind..' bounded hit '..index,function()
   local m=model(true);m.start();m.enter(kind,index);assert(m.u32(SLOT)==BIAS)
   local load=kind=='async'and 0x80058dfc or 0x80059044
   m.access('Read',SLOT,4,load)
   m.exec(load+4);assert(m.u32(SLOT)==0xffffffff)
   m.exec(load+8,kind=='async'and {s0=BIAS}or {t0=BIAS})
   for j=0,7 do m.access('Read',DATA+(index-179)*8+j,1,kind=='async'and 0x80058ed8 or 0x800590c4)end
   m.leave(kind);m.finish()
  end)
 end
end
for _,case in ipairs({{178,17},{182,17},{179,0x2011},{179,0x8011},{179,18}})do
 test('out-of-scope fallback '..case[1]..' '..case[2],function()local m=model(true);m.start();m.enter('async',case[1],case[2]);assert(m.u32(SLOT)==0xffffffff);m.leave('async');m.finish()end)
end
test('existing full index preserved',function()local m=model(true);m.start();m.put(SLOT,0x80100000);m.enter('async',179);assert(m.u32(SLOT)==0x80100000);m.leave('async');m.put(SLOT,0xffffffff);m.finish()end)
test('interrupt before load restores fallback',function()local m=model(true);m.start();m.enter('async',179);m.exec(0x80000080);assert(m.u32(SLOT)==0xffffffff);m.exec(0x80058e04,{s0=0xffffffff});m.leave('async');m.finish()end)
test('interrupt after load retains local pointer only',function()local m=model(true);m.start();m.enter('async',179);m.exec(0x80000080);assert(m.u32(SLOT)==0xffffffff);m.exec(0x80058e04,{s0=BIAS});m.leave('async');m.finish()end)
test('directory write invalidates before next hit',function()local m=model(true);m.start();m.access('Write',0x80150dd6,4,0x80012340);assert(m.u32(ARENA+24)==0);m.enter('async',179);assert(m.u32(SLOT)==0xffffffff);m.leave('async');m.finish()end)
test('foreign read restores then rejects',function()local m=model(true);m.start();m.enter('async',179);local ok=pcall(function()m.access('Read',SLOT,4,0x80012340)end);assert(not ok and m.u32(SLOT)==0xffffffff);m.hook.cleanup()end)
test('nested wrapper restores then rejects',function()local m=model(true);m.start();m.enter('async',179);local ok=pcall(function()m.enter('sync',180)end);assert(not ok and m.u32(SLOT)==0xffffffff);m.hook.cleanup()end)
test('corrupted arena cleanup restores and fails closed',function()local m=model(true);m.start();m.put(DATA,0);local ok=pcall(m.hook.cleanup);assert(not ok);assert(m.bytes(ARENA,64)==m.original and m.u32(SLOT)==0xffffffff and m.u32(0x800542c8)==0x2484d970)end)
test('heap reinit invalidates and rejects',function()local m=model(true);m.start();local ok=pcall(function()m.exec(0x8010b130,{a0=ARENA+64,a1=0x9a650})end);assert(not ok and m.u32(ARENA+24)==0);m.hook.cleanup()end)
test('boot-stage abort restores pending startup patch',function()local m=model(true);m.hook.boot();m.hook.cleanup();assert(m.u32(0x800542c8)==0x2484d970 and m.bytes(ARENA,64)==m.original)end)
test('foreign slot mutation does not block other cleanup',function()local m=model(true);m.start();m.enter('async',179);m.put(SLOT,0x80100000);local ok=pcall(m.hook.cleanup);assert(not ok);assert(m.u32(SLOT)==0x80100000 and m.bytes(ARENA,64)==m.original and m.u32(0x800542c8)==0x2484d970)end)
test('foreign startup mutation is reported and arena restored',function()local m=model(true);m.hook.boot();m.put(0x800542c8,0);local ok=pcall(m.hook.cleanup);assert(not ok);assert(m.u32(0x800542c8)==0 and m.bytes(ARENA,64)==m.original)end)
test('EXE reentry invalidates before rejecting',function()local m=model(true);m.start();local ok=pcall(m.hook.boot);assert(not ok and m.u32(ARENA+24)==0);m.hook.cleanup()end)
test('startup requires both completed table uploads before fill',function()
 local m=model(true);m.startup();m.resetMdec();m.upload(1);m.hook.vm(0x80010be9)
 local ok=pcall(function()m.exec(0x800589bc,{s5=17,s2=189,v0=0,s3=0xffffffff,s6=3,s4=3,s7=0x801c0000})end)
 assert(not ok and m.u32(ARENA+24)==0);m.hook.cleanup()
end)
for label,options in pairs({wrong_bcr={bcr=0x10021},wrong_source={source=0x12ab18},wrong_chcr={chcr=0x01000200},wrong_caller={ret=0x80109c60},wrong_pc={pc=0x80109d60},corrupt_table={corrupt=true},decode_command={command=0x30000000}})do
 test('MDEC rejects '..label,function()local m=model(true);m.startup();m.resetMdec();local ok=pcall(function()m.upload(1,options)end);assert(not ok);m.hook.cleanup()end)
end
test('busy DMA0 blocks next upload',function()local m=model(true);m.startup();m.resetMdec();m.upload(1,{keep_busy=true});local ok=pcall(function()m.upload(2)end);assert(not ok);m.hook.cleanup()end)
test('armed but unissued DMA0 blocks next upload',function()local m=model(true);m.startup();m.resetMdec();m.upload(1,{skip_next=true});local ok=pcall(function()m.upload(2)end);assert(not ok);m.hook.cleanup()end)
test('DMA1 always rejected',function()local m=model(true);m.startup();m.put(0x1f8010f0,0x80);local ok=pcall(function()m.store(0x1f801098,0x01000200,0x80109d58)end);assert(not ok);m.hook.cleanup()end)
test('DMA0 before verified EXE rejected',function()local m=model(true);m.put(0x1f8010f0,8);local ok=pcall(function()m.store(0x1f801088,0x01000201,0x80109d58)end);assert(not ok);m.hook.cleanup()end)
test('reverse table order rejected',function()local m=model(true);m.startup();m.resetMdec();local ok=pcall(function()m.upload(2)end);assert(not ok);m.hook.cleanup()end)
test('third table upload rejected',function()local m=model(true);m.startup();m.resetMdec();m.upload(1);m.upload(2);local ok=pcall(function()m.upload(2)end);assert(not ok);m.hook.cleanup()end)
test('DMA1 busy bit blocks fill',function()local m=model(true);m.startup();m.resetMdec();m.upload(1);m.upload(2);m.put(0x1f801098,0x01000000);local ok=pcall(m.hook.tick);assert(not ok);m.hook.cleanup()end)
test('two completed initialization transactions permitted',function()
 local m=model(true);m.startup();m.resetMdec();m.upload(1);m.upload(2);m.resetMdec();m.upload(1);m.upload(2)
 m.hook.vm(0x80010be9);m.exec(0x800589bc,{s5=17,s2=189,v0=0,s3=0xffffffff,s6=3,s4=3,s7=0x801c0000});m.finish()
 local summary=m.events[#m.events].value
 assert(summary.mdec_epochs==2 and summary.mdec_table_uploads==4 and summary.mdec_table_completions==4)
end)
test('three completed transactions retain exact per-epoch order',function()
 local m=model(true);m.startup();for i=1,3 do m.resetMdec();m.upload(1);m.upload(2)end
 m.hook.cleanup();local summary=m.events[#m.events].value
 assert(summary.mdec_epochs==3 and summary.mdec_table_uploads==6 and summary.mdec_table_completions==6)
end)
for label,setup in pairs({one_table=function(m)m.upload(1)end,busy=function(m)m.upload(1,{keep_busy=true})end,armed=function(m)m.upload(1,{skip_next=true})end})do
 test('reset rejects unfinished transaction '..label,function()local m=model(true);m.startup();m.resetMdec();setup(m);local ok=pcall(m.resetMdec);assert(not ok);m.hook.cleanup()end)
end
for label,options in pairs({wrong_inner={inner=0x80109958},wrong_outer={outer=0x800694cc}})do
 test('reset rejects '..label,function()local m=model(true);m.startup();local ok=pcall(function()m.resetMdec(options)end);assert(not ok);m.hook.cleanup()end)
end
test('reset rejected during active cache window',function()local m=model(true);m.start();local ok=pcall(m.resetMdec);assert(not ok);m.finish()end)
test('reset rejected after window end',function()local m=model(true);m.start();m.hook.vm(0x80010c77);local ok=pcall(m.resetMdec);assert(not ok);m.hook.cleanup()end)
test('reset rejects nonzero valid state before window',function()local m=model(true);m.startup();m.resetMdec();m.upload(1);m.upload(2);m.put(ARENA+24,7);local ok=pcall(m.resetMdec);assert(not ok);pcall(m.hook.cleanup)end)
test('reset refuses pending DMA1',function()local m=model(true);m.startup();m.resetMdec();m.upload(1);m.upload(2);m.put(0x1f801098,0x01000000);local ok=pcall(m.resetMdec);assert(not ok);m.hook.cleanup()end)
test('second epoch must finish before fill',function()local m=model(true);m.startup();m.resetMdec();m.upload(1);m.upload(2);m.resetMdec();m.upload(1);m.hook.vm(0x80010be9);local ok=pcall(function()m.exec(0x800589bc,{s5=17,s2=189,v0=0,s3=0xffffffff,s6=3,s4=3,s7=0x801c0000})end);assert(not ok and m.u32(ARENA+24)==0);m.hook.cleanup()end)
print('PASS: '..tests..' transaction host-only mocked runtime scenarios; no emulator launched')
