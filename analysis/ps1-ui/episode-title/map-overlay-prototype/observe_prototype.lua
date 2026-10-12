-- SPDX-License-Identifier: MIT
-- First-scene RAM candidate only. No PC/GPR writes, external EXE or GPU injection.
local root=assert(os.getenv('PS1_TITLE_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile()
local ram=ffi.cast('uint8_t*',PCSX.getMemPtr());local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local ready=false;local finished=false;local frame=0;local seq=0;local titleStart=nil;local titleReturn=nil;local loopFrame=nil;local writes=0;local counts={};local lastJob={};local pendingPlacement=nil
prototype_bps={};prototype_listeners={}
local events=assert(io.open(root..'/events.jsonl','wb'))
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local function j(v)
 if type(v)=='number'then return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 if type(v)=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"'end
 if type(v)=='table'then local a={};for k,x in pairs(v)do a[#a+1]=j(tostring(k))..':'..j(x)end;table.sort(a);return '{'..table.concat(a,',')..'}'end
 return 'null'
end
local function g(n)return tonumber(regs.GPR.n[n])end
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function valid(a,n)return a>=0x80000000 and a+n<=0x80200000 end
local function bytes(a,n)assert(valid(a,n),'RAM range');return ffi.string(ram+bit.band(a,0x1fffff),n)end
local function save(n,b)local f=assert(io.open(root..'/'..n,'wb'));f:write(b);f:close()end
local function gprs()local t={};for _,n in ipairs(names)do t[n]=g(n)end;return t end
local function state()
 local depth=u32(0x8013bf98);assert(depth<=16,'VM stack bound');local stack={};for i=0,depth-1 do stack[i]=u32(0x80150d08+i*4)end
 local st=u32(0x8013bd3c)
 return {vm_argument=u32(0x8013bf78),vm_opcode=u32(0x8013bf7c),vm_depth=depth,vm_stack=stack,unit_pointer=u32(0x8013bd28),state_pointer=st,scenario_pointer=u32(0x8013bd40),raw_pointer=u32(0x8013bd34),selector=u8(st+0x12),map=u8(st+0x10),map_flags=u32(0x801503d8),overlay_enable0=bit.band(u8(0x80157b23),1),overlay_enable1=bit.band(u8(0x80157c4f),1),palette_pointer=u32(0x8013bd24),signals=u32(0x80153554),event_continuation=u32(0x80156488),queue_count=u8(0x801565f9),cd_pending=u32(0x80150d54),cd_state=u32(0x80150d50),bgm={bank=u8(0x801565f8),state=u8(0x801565fb),sequence=u16(0x801565fc),soundbank=u16(0x801565fe),left=u16(0x801565f4),right=u16(0x801565f6)}}
end
local function emit(kind,x)
 seq=seq+1;local o={seq=seq,frame=frame,cycles=tonumber(PCSX.getCPUCycles()),kind=kind,cpu_pc=tonumber(regs.pc),state=ready and state()or nil}
 if x then for k,v in pairs(x)do o[k]=v end end;events:write(j(o)..'\n');events:flush();assert(seq<40000,'Event bound');return seq
end
local function capture(n,full)
 local ss=PCSX.GPU.takeScreenShot();save(n..'.pixels',tostring(ss.data));save(n..'.json',j({frame=frame,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),state=state()})..'\n')
 local palette=u32(0x8013bd24);if valid(palette,0x4000)then save(n..'.map-palette',bytes(palette,0x200));save(n..'.title-palette',bytes(palette+0x2000,0x60))end
 if full then save(n..'.ram',bytes(0x80000000,0x200000))end
end
local function finish(reason,code)
 if finished then return end;finished=true;pad.clearOverride(B.CIRCLE);capture('final',true);save('final.snapshot',tostring(PCSX.createSaveState()));emit('complete',{reason=reason,counts=counts,injected_write_bytes=writes,pending_placement=pendingPlacement});events:close();PCSX.quit(code or 0)
end
local function safe(cb)local ok,err=pcall(cb);if not ok then print('TITLE ERROR '..tostring(err));emit('observer_error',{error=tostring(err)});finish('observer error',3)end end
local function bp(a,n,cb)prototype_bps[#prototype_bps+1]=PCSX.addBreakpoint(a,'Exec',4,n,function()if ready and not finished then safe(cb)end;return true end)end
local function hit(n,x)counts[n]=(counts[n]or 0)+1;x=x or {};x.ordinal=counts[n];emit(n,x)end
local selected={[0x80010c77]=true,[0x80010c7a]=true,[0x80010c87]=true,[0x80010c8c]=true,[0x80010cc8]=true,[0x80010ccd]=true,[0x8001710f]=true,[0x80010d02]=true,[0x801c1818]=true,[0x801c1824]=true,[0x801c1826]=true,[0x801c1828]=true,[0x801c182a]=true,[0x801c182c]=true,[0x801c182e]=true,[0x801c1831]=true}
bp(0x80069d30,'VM fetch',function()
 local p=g('v0');if not valid(p,1)then return end
 if selected[p] then hit('selected_vm_fetch',{fetch_pc=p,opcode=u8(p)})end
 if p==0x80010c77 then assert(bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Pre-title background overlays must be disabled');capture('background-entry',true)end
 if p>=0x80010c00 and p<=0x80010d03 then emit('main_vm_fetch',{fetch_pc=p,opcode=u8(p)})end
 if p==0x80010c87 then assert(not titleStart,'Duplicate title call');titleStart=frame;if cfg.mode=='candidate'then assert(bit.band(u32(0x801503d8),1)==1,'Map bit at title entry');assert(bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Background overlays at title entry')end;capture('before-title',true)end
 if p==0x80010c8c then assert(titleStart and not titleReturn,'Title return contract');titleReturn=frame;capture('title-return',true)end
 if p==0x80010cc8 or p==0x80010ccd then capture(p==0x80010cc8 and 'event-call' or 'event-return',true)end
end)
bp(0x8008881c,'first map-loop setup',function()
 if u32(0x8013bf78)==0x80010d03 then assert(not loopFrame,'Duplicate first loop');loopFrame=frame;pad.clearOverride(B.CIRCLE);hit('first_map_loop_setup',{gpr=gprs()});capture('loop-setup',true)end
end)
bp(0x800a578c,'fullscreen background loader',function()hit('fullscreen_background_loader',{gpr=gprs()})end)
bp(0x80087898,'map visibility handler',function()hit('map_visibility_handler',{gpr=gprs()})end)
bp(0x80086244,'map loader',function()hit('map_loader',{gpr=gprs()})end)
bp(0x800dd214,'title job enqueue handler',function()if u32(0x8013bf78)==0x801c1819 then hit('title_job_handler',{gpr=gprs()})end end)
bp(0x8005f2b4,'job enqueue',function()if titleStart and not titleReturn then hit('job_enqueue',{gpr=gprs()})end end)
bp(0x80060028,'job dispatch',function()
 local p=g('a1');if p>=0x801c1832 and p<=0x801c1b09 then
  local o=g('s0');local key=o..':'..p;if not lastJob[key]then lastJob[key]=true;hit('title_job_node',{job_pc=p,opcode=u8(p),argument=u8(p+1),object=o,object_script=u32(o+0x10),gpr=gprs()})end
 end
end)
for _,a in ipairs({{0x8005c4b4,'signal_set'},{0x8005c4e8,'signal_clear'}})do bp(a[1],a[2],function()if titleStart and not titleReturn then hit(a[2],{signal_argument=g('a0'),object=g('a1'),ra=g('ra')})end end)end
bp(0x800a5bdc,'title voice handler',function()hit('title_voice_handler',{gpr=gprs()})end)
bp(0x800a5c1c,'title voice return delay',function()hit('title_voice_return',{return_value=g('v0'),ra=g('ra')})end)
bp(0x80055410,'shared sound enqueue',function()hit('sound_enqueue',{command=g('a0'),a1=g('a1'),ra=g('ra')})end)
for _,a in ipairs({{0x80055d20,'bgm_sequence_play'},{0x80055dc4,'bgm_sequence_volume'}})do bp(a[1],a[2],function()hit(a[2],{gpr=gprs()})end)end
bp(0x800dcfac,'title audio wait passes',function()if u32(0x8013bf78)==0x801c1829 then hit('title_audio_wait_pass')end end)
for _,a in ipairs({{0x800c73ac,'generated_placement'},{0x800c61ec,'existing_placement'}})do bp(a[1],a[2],function()
 assert(not pendingPlacement,'Overlapping placement');local slot=bit.band(g('s0'),255);local addr=g('v1');assert(addr==u32(0x8013bd28)+slot*16,'Placement slot address')
 local d={slot=slot,address=addr,value=g('v0'),before=u32(addr),gpr=gprs()};hit(a[2],d);pendingPlacement={kind=a[2],ordinal=counts[a[2]],slot=slot,address=addr,value=g('v0')}
end)end
bp(0x800a5c20,'placement post-delay store',function()if pendingPlacement then local d=pendingPlacement;pendingPlacement=nil;d.actual=u32(d.address);assert(d.actual==d.value,'Placement commit mismatch');emit('placement_committed',d)end end)
bp(0x80095758,'battle guard',function()finish('unexpected battle calculation',4)end)
prototype_listeners[#prototype_listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()safe(function()
 assert(not ready,'Duplicate snapshot restore');ready=true;frame=0
 assert(u32(0x8013bf78)==0x80016507 and u8(0x8019b9d2)==1,'Snapshot boundary');assert(u32(0x801503d8)==0x804,'Snapshot map flags')
 local f=assert(io.open(root..'/expected-exe.payload','rb'));local ex=f:read('*a');f:close()
 local patches={{a=0x80010c77,n=3,replacement=string.char(3,2,0)},{a=0x80010c7c,n=1,replacement=string.char(1)},{a=0x800a5c08,n=4,replacement=string.char(0,0,0,0)}}
 for _,p in ipairs(patches)do local old=ex:sub(p.a-0x80010000+1,p.a-0x80010000+p.n);assert(#old==p.n and bytes(p.a,p.n)==old,'Original patch-site mismatch')end
 assert(u32(0x800a5c0c)==0x00852025 and u32(0x800a5c14)==0x24026001,'Voice delay/epilogue gates')
 capture('initial',true);emit('snapshot_restored',{mode=cfg.mode})
 if cfg.mode=='candidate'then
  for _,p in ipairs(patches)do for i=1,p.n do mem:writeU8At(p.replacement:byte(i),p.a+i-1);writes=writes+1 end;assert(bytes(p.a,p.n)==p.replacement,'Patch verify');emit('patch_applied',{address=p.a,length=p.n})end
 end
 assert(writes==(cfg.mode=='candidate'and 8 or 0),'Write budget');emit('patch_gate_pass',{injected_write_bytes=writes})
end)end)
prototype_listeners[#prototype_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 if finished then return end
 if not ready then if not prototype_restore_requested then prototype_restore_requested=true;PCSX.loadSaveState(Support.File.open(cfg.snapshot,'READ'))end;return end
 safe(function()
 frame=frame+1
 if loopFrame and frame>=loopFrame+1 then finish('first map-loop setup plus one VSync',0);return end
 if frame>=30 and(frame-30)%80==0 then pad.setOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=true})elseif frame>=40 and(frame-40)%80==0 then pad.clearOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=false})end
 if titleStart and not titleReturn and(frame-titleStart)%30==0 then if cfg.mode=='candidate'then assert(bit.band(u32(0x801503d8),1)==1 and bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Map/title visibility gate')end;capture(string.format('title-%04d',frame-titleStart),false)end
 if frame%300==0 then emit('sample');if not titleStart or titleReturn then capture(string.format('frame-%04d',frame),false)end end
 if frame>=cfg.frames then finish('frame bound before requested boundary',2)end
 end)
end)
emit('observer_armed',{mode=cfg.mode,snapshot_restore=true,pc_or_gpr_writes=0})
