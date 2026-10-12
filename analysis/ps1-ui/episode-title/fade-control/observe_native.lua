-- SPDX-License-Identifier: MIT
-- First-scene candidate: six geometry bytes plus scoped reversible fade-instruction RAM patches.
-- No PC/GPR, GPU, saved-state, or on-disc EXE modifications.
local root=assert(os.getenv('PS1_NATIVE_TITLE_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile()
local ram=ffi.cast('const uint8_t*',PCSX.getMemPtr());local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local ready=false;local finished=false;local nativeExe=false;local videoIndex=0;local fullJob=false;local beforePalette=nil;local currentTemplate=nil;local pendingMap=nil;local atlasCount=0;local holdRoot=nil;local holdActive=false;local holdSteps=0;local holdLoadedFrame=nil;local pendingHold=nil;local frame=0;local seq=0;local titleStart=nil;local titleReturn=nil;local loopFrame=nil;local writes=0;local counts={};local lastJob={};local pendingPlacement=nil
prototype_bps={};prototype_listeners={}
local fadeRestore=nil;local fadeActive=nil;local fadeCalls={};local fadeCompleted={};local fadeWordWrites=0;local fadeChangedBytes=0
local expectedExe;local expectedJob;local expectedAtlas;local expectedMaps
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
 local depth=u32(0x8013bf98);local st=u32(0x8013bd3c);if not valid(st,0x20) or depth>16 then return {initialized=false}end;local stack={};for i=0,depth-1 do stack[i]=u32(0x80150d08+i*4)end
 local st=u32(0x8013bd3c)
 return {vm_argument=u32(0x8013bf78),vm_opcode=u32(0x8013bf7c),vm_depth=depth,vm_stack=stack,unit_pointer=u32(0x8013bd28),state_pointer=st,scenario_pointer=u32(0x8013bd40),raw_pointer=u32(0x8013bd34),selector=u8(st+0x12),map=u8(st+0x10),map_flags=u32(0x801503d8),overlay_enable0=bit.band(u8(0x80157b23),1),overlay_enable1=bit.band(u8(0x80157c4f),1),pad_pressed=u16(0x801557e2),pad_held=u16(0x801557e4),palette_pointer=u32(0x8013bd24),signals=u32(0x80153554),event_continuation=u32(0x80156488),queue_count=u8(0x801565f9),cd_pending=u32(0x80150d54),cd_state=u32(0x80150d50),bgm={bank=u8(0x801565f8),state=u8(0x801565fb),sequence=u16(0x801565fc),soundbank=u16(0x801565fe),left=u16(0x801565f4),right=u16(0x801565f6)}}
end
local function emit(kind,x)
 seq=seq+1;local o={seq=seq,frame=frame,cycles=tonumber(PCSX.getCPUCycles()),kind=kind,cpu_pc=tonumber(regs.pc),state=ready and state()or nil}
 if x then for k,v in pairs(x)do o[k]=v end end;events:write(j(o)..'\n');events:flush();assert(seq<40000,'Event bound');return seq
end
-- Recording is host-only: flush the SDL disk stream and observe its byte offset.
-- No game RAM, registers, media, or audio are changed by this timestamp path.
ffi.cdef('int fflush(void *stream); int clock_gettime(int clk, void *ts);')
local hostTime=ffi.new('int64_t[2]')
local function audioMark()
 assert(ffi.C.fflush(nil)==0,'Host output flush failed')
 assert(ffi.C.clock_gettime(1,hostTime)==0,'Monotonic timestamp failed')
 local ns=tonumber(hostTime[0])*1000000000+tonumber(hostTime[1])
 local f=assert(io.open(assert(os.getenv('SDL_AUDIO_DISK_OUTPUT_FILE')),'rb'))
 local n=assert(f:seek('end'));f:close();assert(n%8==0,'PCM frame alignment')
 return {bytes=n,sample_frame=n/8,host_monotonic_ns=ns}
end
local function capture(n,full)
 if ready and frame>=8400 then assert(u32(0x801537bc)==0x80038148,'Native rawfont pointer');assert(bytes(0x80038148,90112)==expectedExe:sub(0x28149,0x3e148),'Native full rawfont')end
 local markBefore=audioMark();local ss=PCSX.GPU.takeScreenShot();local markAfter=audioMark();save(n..'.pixels',tostring(ss.data));save(n..'.json',j({frame=frame,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),state=state(),audio_before=markBefore,audio_after=markAfter})..'\n')
 local palette=u32(0x8013bd24);if valid(palette,0x4000)then save(n..'.map-palette',bytes(palette,0x200));save(n..'.title-palette',bytes(palette+0x2000,0x60))end
 if full then save(n..'.ram',bytes(0x80000000,0x200000))end
end
local function finish(reason,code)
 if finished then return end;finished=true;if fadeRestore and fadeActive then fadeRestore('abort')end;pad.clearOverride(B.CIRCLE);local ok,err=pcall(function()capture('final',true)end);if not ok then code=3;reason=reason..'; final capture error '..tostring(err)end;emit('complete',{reason=reason,counts=counts,injected_write_bytes=writes,fade_word_write_operations=fadeWordWrites,fade_byte_write_operations=fadeWordWrites*4,fade_changed_byte_operations=fadeChangedBytes,fade_completed=fadeCompleted,pending_placement=pendingPlacement,native_exe_verified=nativeExe,native_job_verified=fullJob,atlas_loads=atlasCount,host_circle_override_cleared=true});events:close();PCSX.quit(code or 0)
end
local function safe(cb)local ok,err=pcall(cb);if not ok then print('TITLE ERROR '..tostring(err));emit('observer_error',{error=tostring(err)});finish('observer error',3)end end
local function bp(a,n,cb)prototype_bps[#prototype_bps+1]=PCSX.addBreakpoint(a,'Exec',4,n,function()if ready and not finished then safe(cb)end;return true end)end
local function read(n)local f=assert(io.open(root..'/'..n,'rb'));local b=f:read('*a');f:close();return b end
expectedExe=read('expected-exe.payload');expectedJob=read('expected-job.bin');expectedAtlas=read('expected-atlas.bin');expectedMaps={};for k,v in pairs(cfg.records)do expectedMaps[k]=read(v.file)end
local function hit(n,x)counts[n]=(counts[n]or 0)+1;x=x or {};x.ordinal=counts[n];emit(n,x)end
local titleJobEnded=false
local englishResourceReleased=false
local englishPatched=false
local englishDefinitions=nil
local fade46={{0x800d99b8,0x10400004,0x10000004},{0x800d99d8,0x34822000,0x34820001},{0x800d99e0,0x24020100,0x24020010}}
local fade47={{0x800d9c28,0x90430001,0x24030100},{0x800d9c58,0x2403fffe,0x2403ffff}}
local fadeSites={[0x80010c7e]={sub=0x46,depth=0,calls=3},[0x801c182f]={sub=0x47,depth=3,calls=2},[0x80010c90]={sub=0x46,depth=0,calls=3}}
local function verifyFadeOriginal()
 for _,p in ipairs(fade46)do assert(u32(p[1])==p[2],'Original46 word gate')end
 for _,p in ipairs(fade47)do assert(u32(p[1])==p[2],'Original47 word gate')end
end
local function fadeWrite(p,which)
 local before=bytes(p[1],4);mem:writeU32At(p[which],p[1]);fadeWordWrites=fadeWordWrites+1
 local after=bytes(p[1],4);for i=1,4 do if before:byte(i)~=after:byte(i)then fadeChangedBytes=fadeChangedBytes+1 end end
 assert(u32(p[1])==p[which],'Fade word write committed')
end
fadeRestore=function(reason)
 assert(fadeActive,'Fade restore without active call');local a=fadeActive
 for _,p in ipairs(a.patches)do assert(u32(p[1])==p[3],'Scoped patch changed unexpectedly');fadeWrite(p,2)end
 fadeActive=nil;verifyFadeOriginal();emit('fade_patch_restored',{site=a.site,phase_before=a.phase,reason=reason})
end
local function enterFade(sub)
 assert(not fadeActive,'Nested fade invocation while patched');verifyFadeOriginal()
 local a=u32(0x8013bf78);local site=fadeSites[a];if not site then return end
 assert(site.sub==sub and not fadeCompleted[a],'Fade site/sub or duplicate completion')
 assert(bytes(a-1,3)==string.char(0x70,sub,0x10),'Exact three-byte fade command')
 local st=state();assert(st.selector==1 and st.map==1 and st.vm_depth==site.depth,'First-episode fade scope')
 assert(st.cd_pending==0 and st.cd_state==2 and bit.band(st.map_flags,1)==1,'Fade readiness/map gate')
 assert(st.overlay_enable0==0 and st.overlay_enable1==0,'Native-map overlay gate')
 if sub==0x47 then assert(titleJobEnded and englishPatched and holdSteps==179,'47 only after original root job and hold')end
 if a==0x80010c90 then assert(fadeCompleted[0x801c182f] and titleReturn,'Following46 after original title return')end
 local phase=u32(0x8013bfa0);fadeCalls[a]=(fadeCalls[a]or 0)+1
 assert(fadeCalls[a]<=site.calls,'Scoped call count bound')
 local expected=sub==0x46 and fadeCalls[a]-1 or(fadeCalls[a]==1 and 0 or 2)
 assert(phase==expected,'Original phase progression preserved')
 local patches=sub==0x46 and fade46 or fade47
 fadeActive={site=a,phase=phase,sub=sub,patches=patches}
 for _,p in ipairs(patches)do fadeWrite(p,3)end
 emit('fade_patch_applied',{site=a,sub=sub,phase=phase,call=fadeCalls[a],word_count=#patches,flags=u32(0x80155800)})
end
local function leaveFade(sub)
 if not fadeActive then verifyFadeOriginal();return end
 local a=fadeActive;assert(a.sub==sub and u32(0x8013bf78)==a.site,'Fade return scope')
 local ret=g('v0');local flags=u16(0x80155800);local coefficient=u16(0x80155802)
 assert(bit.band(flags,0x2001)==1,'Yield must keep display on and fade upload off')
 assert(ret==0 or ret==0x6002,'Original return protocol')
 if ret==0x6002 then assert(fadeCalls[a.site]==fadeSites[a.site].calls,'Terminal call count');fadeCompleted[a.site]=true end
 emit('fade_handler_return',{site=a.site,sub=sub,phase=u32(0x8013bfa0),call=fadeCalls[a.site],return_value=ret,flags=flags,coefficient=coefficient})
 fadeRestore('normal-return')
end
bp(0x800d9954,'scoped46 entry',function()enterFade(0x46)end)
bp(0x800d9b40,'scoped46 return',function()leaveFade(0x46)end)
bp(0x800d9b48,'scoped47 entry',function()enterFade(0x47)end)
bp(0x800d9cf8,'scoped47 return',function()leaveFade(0x47)end)
local function hideEnglishSprites()
 assert(not englishPatched,'Duplicate English patch')
 assert(u16(0x801533ae)==199 and u16(0x801533ee)==65,'Title sprite group identity')
 local base=u32(0x8015336c)+199*14
 assert(valid(base,65*14),'Title sprite definitions range')
 local before=bytes(base,65*14);local allowed={};local definitions={}
 for _,d in ipairs({{13,16,24},{22,80,24},{24,112,24}})do
  local a=base+d[1]*14
  assert(u16(a+2)==2 and u8(a+6)==d[2] and u8(a+7)==d[3],'English sprite geometry/palette gate')
  definitions[#definitions+1]={index=d[1],address=a,width=d[2],height=d[3]}
  for n=6,7 do mem:writeU8At(0,a+n);writes=writes+1;allowed[d[1]*14+n]=true end
 end
 local after=bytes(base,65*14);local difference=0
 for i=1,#before do if before:byte(i)~=after:byte(i)then assert(allowed[i-1],'Unexpected resource edit');difference=difference+1 end end
 assert(difference==6 and writes==6,'Exact six English geometry bytes')
 save('sprite-definitions-before.bin',before);save('sprite-definitions-after.bin',after)
 englishPatched=true;englishDefinitions={base=base,expected=after}
 hit('english_sprite_patch',{sprite_base=base,definitions=definitions,changed_bytes=difference,job_program_changed=false})
end

local selected={[0x80010c77]=true,[0x80010c7a]=true,[0x80010c87]=true,[0x80010c8c]=true,[0x80010cc8]=true,[0x80010ccd]=true,[0x8001710f]=true,[0x80010d02]=true,[0x801c1818]=true,[0x801c1824]=true,[0x801c1826]=true,[0x801c1828]=true,[0x801c182a]=true,[0x801c182c]=true,[0x801c182e]=true,[0x801c1831]=true}
bp(0x80069d30,'VM fetch',function()
 local p=g('v0');if not valid(p,1)then return end
 if selected[p] then hit('selected_vm_fetch',{fetch_pc=p,opcode=u8(p)})end
 if p==0x80010c77 then beforePalette=bytes(0x8019c000,512);assert(bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Pre-title background overlays must be disabled');capture('background-entry',true)end
 if p>=0x80010c00 and p<=0x80010d03 then emit('main_vm_fetch',{fetch_pc=p,opcode=u8(p)})end
 if p==0x80010c87 then assert(not titleStart,'Duplicate title call');titleStart=frame;capture('video-0000',false);if cfg.mode=='native'then assert(bit.band(u32(0x801503d8),1)==1,'Map bit at title entry');assert(bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Background overlays at title entry')end;capture('before-title',true)end
 if p==0x80010c8c then assert(titleStart and not titleReturn,'Title return contract');titleReturn=frame;capture('title-return',true);assert(beforePalette==bytes(0x8019c000,512),'Map palette at title return')end
 if p==0x80010cc8 or p==0x80010ccd then capture(p==0x80010cc8 and 'event-call' or 'event-return',true)end
end)
bp(0x8008881c,'first map-loop setup',function()
 if u32(0x8013bf78)==0x80010d03 then assert(not loopFrame,'Duplicate first loop');assert(not fadeActive,'No fade patch at loop');verifyFadeOriginal();for a,_ in pairs(fadeSites)do assert(fadeCompleted[a],'All three scoped fades completed')end;assert(fadeWordWrites==44 and fadeChangedBytes==80,'Exact bounded fade write totals');loopFrame=frame;pad.clearOverride(B.CIRCLE);hit('first_map_loop_setup',{gpr=gprs(),host_circle_override_cleared=true,circle_override_constant=tonumber(B.CIRCLE),pad_pressed=u16(0x801557e2),pad_held=u16(0x801557e4)});capture('loop-setup',true)end
end)
bp(0x800a578c,'fullscreen background loader',function()if beforePalette and not titleReturn then error('Unexpected standalone title background')end end)
bp(0x80087898,'map visibility handler',function()hit('map_visibility_handler',{gpr=gprs()})end)
bp(0x80086244,'map loader',function()hit('map_loader',{gpr=gprs()})end)
bp(0x800dd214,'title job enqueue handler',function()if u32(0x8013bf78)==0x801c1819 then assert(bytes(cfg.job_base,#expectedJob)==expectedJob,'Naturally loaded whole title job asset differs');fullJob=true;save('loaded-job.bin',bytes(cfg.job_base,#expectedJob));assert(u8(0x801c1ac5)==180,'Native title hold180');hit('title_job_handler',{gpr=gprs(),whole_job_bytes=#expectedJob,hold=180});hideEnglishSprites()end end)
bp(0x8005f2b4,'job enqueue',function()if titleStart and not titleReturn then hit('job_enqueue',{gpr=gprs()})end end)
bp(0x80060004,'title delay counter load',function()
 if g('a1')==0x801c1ac5 then assert(not holdRoot,'Duplicate title hold');assert(g('v1')==180 and g('v0')==179,'180-delay decode');holdRoot=g('s0');holdActive=true;holdLoadedFrame=frame;hit('title_hold_loaded',{object=holdRoot,delay_operand=g('v1'),counter_value=g('v0'),script_pc=g('a1')})end
end)
bp(0x80060008,'title delay store committed',function()if holdActive and g('a1')==0x801c1ac5 then assert(u8(holdRoot+25)==179,'Native delay store');hit('title_hold_load_committed',{object=holdRoot,actual=u8(holdRoot+25)})end end)
bp(0x8005c5e8,'title countdown update',function()
 if holdActive and g('s0')-13==holdRoot+25 then assert(not pendingHold,'Pending countdown');holdSteps=holdSteps+1;assert(holdSteps<=179 and g('v0')==179-holdSteps,'Countdown order');pendingHold=g('v0');emit('title_hold_decrement',{ordinal=holdSteps,object=holdRoot,before=u8(holdRoot+25),after=pendingHold})end
end)
bp(0x8005c5f8,'title countdown committed',function()if pendingHold~=nil then assert(u8(holdRoot+25)==pendingHold,'Countdown commit');pendingHold=nil end end)
bp(0x80060028,'job dispatch',function()
 local p=g('a1');if p==0x801c1adc then assert(not titleJobEnded,'Duplicate title root end');titleJobEnded=true;hit('title_root_ended',{job_pc=p})end;if p==0x801c1ac6 and holdActive then assert(g('s0')==holdRoot and holdSteps==179 and u8(holdRoot+25)==0,'180-update hold completion');hit('title_hold_complete',{object=holdRoot,decrement_steps=holdSteps,loaded_frame=holdLoadedFrame,elapsed_vsyncs=frame-holdLoadedFrame});holdActive=false end;if p>=0x801c1832 and p<=0x801c1b09 then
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
 if not titleReturn then return end;assert(not pendingPlacement,'Overlapping placement');local slot=bit.band(g('s0'),255);local addr=g('v1');assert(addr==u32(0x8013bd28)+slot*16,'Placement slot address')
 local d={slot=slot,address=addr,value=g('v0'),before=u32(addr),gpr=gprs()};hit(a[2],d);pendingPlacement={placement_kind=a[2],ordinal=counts[a[2]],slot=slot,address=addr,value=g('v0')}
end)end
bp(0x800a5c20,'placement post-delay store',function()if pendingPlacement then local d=pendingPlacement;pendingPlacement=nil;d.actual=u32(d.address);assert(d.actual==d.value,'Placement commit mismatch');emit('placement_committed',d)end end)
bp(0x80095758,'battle guard',function()finish('unexpected battle calculation',4)end)
prototype_bps[#prototype_bps+1]=PCSX.addBreakpoint(0x80054274,'Exec',4,'natural EXE entry',function()safe(function()
 assert(not nativeExe,'Duplicate EXE entry');assert(bytes(0x80010000,#expectedExe)==expectedExe,'Naturally loaded whole EXE differs');nativeExe=true;ready=true;save('loaded-exe.payload',bytes(0x80010000,#expectedExe));emit('native_exe_verified',{payload_bytes=#expectedExe,ram_writes=0});assert(u32(0x800a5c08)==0 and u32(0x800a5c0c)==0x00852025,'Native voice instructions');assert(u32(0x80060004)==0xa2020019 and u32(0x8005c5e8)==0xa202fff3,'Third delay consumers')
end);return true end)
bp(0x8006a354,'native atlas postdecode',function()atlasCount=atlasCount+1;assert(bytes(0x801d0000,#expectedAtlas)==expectedAtlas,'Native atlas mismatch');hit('native_atlas_verified',{bytes=#expectedAtlas})end)
bp(0x80071720,'UI template entry',function()assert(currentTemplate==nil,'Nested UI template');currentTemplate=g('a0')end)
bp(0x800718e0,'UI template exit',function()currentTemplate=nil end)
bp(0x80070734,'UI map resolved',function()pendingMap={record=g('v0'),buffer=g('s2'),template=currentTemplate}end)
bp(0x80070740,'UI map native postdecode',function()
 assert(pendingMap,'Missing UI map resolution');local m=pendingMap;pendingMap=nil;local ex=expectedMaps[m.record];assert(ex and bytes(m.buffer,#ex)==ex,'Native UI map mismatch');hit('native_ui_map_verified',{record=m.record,bytes=#ex,template=m.template})
end)
local fixed={{3900,'START',true},{3930,'START',false},{4500,'START',true},{4530,'START',false},{5400,'CIRCLE',true},{5430,'CIRCLE',false},{6200,'R1',true},{6260,'R1',false},{8400,'R1',true},{8450,'R1',false},{8430,'START',true},{8445,'START',false}}
prototype_listeners[#prototype_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 if finished then return end
 safe(function()
 frame=frame+1
 if frame>=9000 and frame%2==0 then capture(string.format('continuous-%05d',frame),false)end
 if loopFrame and frame>=loopFrame+1 then emit('post_setup_input_sample',{host_circle_override_cleared=true,circle_override_constant=tonumber(B.CIRCLE),pad_pressed=u16(0x801557e2),pad_held=u16(0x801557e4)});finish('first map-loop setup plus one VSync',0);return end
 for _,a in ipairs(fixed)do if frame==a[1]then if a[3]then pad.setOverride(B[a[2]])else pad.clearOverride(B[a[2]])end;emit('controller',{button=a[2],down=a[3]})end end
 if frame>=8700 then if frame%80==30 then pad.setOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=true})elseif frame%80==40 then pad.clearOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=false})end end
 if titleStart and not titleReturn and(frame-titleStart)%2==0 then if englishPatched and not titleJobEnded then assert(bytes(englishDefinitions.base,65*14)==englishDefinitions.expected,'English resource geometry changed before root cleanup')elseif titleJobEnded and not englishResourceReleased and u16(0x801533ee)==0 then assert(u16(0x801533ae)==65535,'Unexpected released resource marker');englishResourceReleased=true;hit('english_resource_released',{group=2,first=u16(0x801533ae),count=u16(0x801533ee),after_root_end=true})end; if cfg.mode=='native'then assert(bit.band(u32(0x801503d8),1)==1 and bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Map/title visibility gate')end;assert(beforePalette==bytes(0x8019c000,512),'Map palette during title');videoIndex=videoIndex+1;capture(string.format('video-%04d',videoIndex),false);if(frame-titleStart)%30==0 then capture(string.format('title-%04d',frame-titleStart),false)end end
 if ready and frame%600==0 then emit('sample');if frame>=8400 and(not titleStart or titleReturn)then capture(string.format('frame-%04d',frame),false)end end
 if frame>=cfg.frames then finish('frame bound before requested boundary',2)end
 end)
end)
emit('observer_armed',{mode=cfg.mode,snapshot_restore=false,ram_writes=0,pc_or_gpr_writes=0})
