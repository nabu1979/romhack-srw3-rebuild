-- SPDX-License-Identifier: MIT
-- Derived unchanged title/UI/placement predicates, now with injected host adapters.
-- No old direct-BOOT media schedule, audio recording or controller loop is imported.
return function(C)
 local bit=require('bit');local regs=C.regs;local cfg=C.cfg;local cache=C.cache
 local g,u8,u16,u32,valid,bytes=C.g,C.u8,C.u16,C.u32,C.valid,C.bytes
 local save,emit,safe,state,gprs=C.save,C.emit,C.safe,C.state,C.gprs
 local expectedExe,expectedJob,expectedAtlas,expectedMaps=C.expected_boot,C.expected_job,C.expected_atlas,C.expected_maps
 local ready=false;local nativeExe=false;local fullJob=false;local frame=0;local titleStart=nil;local titleReturn=nil;local loopFrame=nil
 local beforePalette=nil;local currentTemplate=nil;local pendingMap=nil;local atlasCount=0;local counts={};local lastJob={};local pendingPlacement=nil
 local holdRoot=nil;local holdActive=false;local holdSteps=0;local holdLoadedFrame=nil;local pendingHold=nil
 local fadeActive=nil;local fadeRestore=nil;local fadeCalls={};local fadeCompleted={};local fadeWordWrites=0;local writes=0
 local prototype_bps={};local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
 local function bp(a,n,fn)C.bp(a,n,function()if ready and not loopFrame then fn()end end)end
 local function hit(n,x)counts[n]=(counts[n]or 0)+1;x=x or{};x.ordinal=counts[n];emit(n,x)end
 local function capture(n,full)C.capture('integrated-'..n,{full=full})end
 local function finish(reason,code)C.stop(reason,code)end
local titleJobEnded=false
local englishResourceReleased=false
local englishPatched=false
local englishDefinitions=nil
local fadeSites={[0x80010c7e]={sub=0x46,depth=0,calls=3},[0x801c182f]={sub=0x47,depth=3,calls=2},[0x80010c90]={sub=0x46,depth=0,calls=3}}
local nativeWords={[2148374964]=134576221,[2148374968]=614881280,[2148375000]=9572389,[2148375008]=39850017,[2148375592]=134576234,[2148375640]=37754913}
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
local nativeEnglish={created={},creation_count=0,render_decisions=0,draw_passes=0,toggles=0,committed=0,pending=nil}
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

local selected={[0x80010c77]=true,[0x80010c7a]=true,[0x80010c87]=true,[0x80010c8c]=true,[0x80010cc8]=true,[0x80010ccd]=true,[0x8001710f]=true,[0x80010d02]=true,[0x801c1818]=true,[0x801c1824]=true,[0x801c1826]=true,[0x801c1828]=true,[0x801c182a]=true,[0x801c182c]=true,[0x801c182e]=true,[0x801c1831]=true}
bp(0x80069d30,'VM fetch',function()
 local p=g('v0');if not valid(p,1)then return end
 cache.vm(p)
 if selected[p] then hit('selected_vm_fetch',{fetch_pc=p,opcode=u8(p)})end
 if p==0x80010c77 then beforePalette=bytes(0x8019c000,512);assert(bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Pre-title background overlays must be disabled');capture('background-entry',true)end
 if p>=0x80010c00 and p<=0x80010d03 then emit('main_vm_fetch',{fetch_pc=p,opcode=u8(p)})end
 if p==0x80010c87 then assert(not titleStart,'Duplicate title call');titleStart=frame;capture('video-0000',false);if cfg.mode=='native'then assert(bit.band(u32(0x801503d8),1)==1,'Map bit at title entry');assert(bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Background overlays at title entry')end;capture('before-title',true)end
 if p==0x80010c8c then assert(titleStart and not titleReturn,'Title return contract');titleReturn=frame;capture('title-return',true);assert(beforePalette==bytes(0x8019c000,512),'Map palette at title return')end
 if p==0x80010cc8 or p==0x80010ccd then capture(p==0x80010cc8 and 'event-call' or 'event-return',true)end
end)
bp(0x8008881c,'first map-loop setup',function()
 if u32(0x8013bf78)==0x80010d03 then assert(not loopFrame,'Duplicate first loop');assert(not fadeActive,'No fade patch at loop');verifyFadeOriginal();for a,_ in pairs(fadeSites)do assert(fadeCompleted[a],'All three scoped fades completed')end;assert(fadeWordWrites==0 and fadeChangedBytes==0 and writes==0,'Zero host display writes');assert(nativeEnglish.creation_count==15 and nativeEnglish.toggles==15 and nativeEnglish.committed==15 and nativeEnglish.pending==nil and nativeEnglish.draw_passes==0 and nativeEnglish.render_decisions>0,'All15 English jobs remain non-drawing');emit('english_native_summary',nativeEnglish);loopFrame=frame;pad.clearOverride(B.CIRCLE);hit('first_map_loop_setup',{gpr=gprs(),host_circle_override_cleared=true,circle_override_constant=tonumber(B.CIRCLE),pad_pressed=u16(0x801557e2),pad_held=u16(0x801557e4)});capture('loop-setup',true);cache.cleanup();C.on_first_map(state())end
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
bp(0x80095758,'battle guard',function()if not loopFrame then finish('battle before first map',4)end end)
prototype_bps[#prototype_bps+1]=PCSX.addBreakpoint(0x80054274,'Exec',4,'natural EXE entry',function()safe(function()
 assert(not nativeExe,'Duplicate EXE entry');assert(bytes(0x80010000,#expectedExe)==expectedExe,'Naturally loaded whole EXE differs');nativeExe=true;ready=true;save('loaded-exe.payload',bytes(0x80010000,#expectedExe));emit('native_exe_verified',{payload_bytes=#expectedExe,ram_writes=0});assert(u32(0x800a5c08)==0 and u32(0x800a5c0c)==0x00852025,'Native voice instructions');assert(u32(0x80060004)==0xa2020019 and u32(0x8005c5e8)==0xa202fff3,'Third delay consumers');cache.boot()
end);return true end)
bp(0x8006a354,'native atlas postdecode',function()atlasCount=atlasCount+1;assert(bytes(0x801d0000,#expectedAtlas)==expectedAtlas,'Native atlas mismatch');hit('native_atlas_verified',{bytes=#expectedAtlas})end)
bp(0x80071720,'UI template entry',function()assert(currentTemplate==nil,'Nested UI template');currentTemplate=g('a0')end)
bp(0x800718e0,'UI template exit',function()currentTemplate=nil end)
bp(0x80070734,'UI map resolved',function()pendingMap={record=g('v0'),buffer=g('s2'),template=currentTemplate}end)
bp(0x80070740,'UI map native postdecode',function()
 assert(pendingMap,'Missing UI map resolution');local m=pendingMap;pendingMap=nil;local ex=expectedMaps[m.record];assert(ex and bytes(m.buffer,#ex)==ex,'Native UI map mismatch');hit('native_ui_map_verified',{record=m.record,bytes=#ex,template=m.template})
end)

 return {handles=prototype_bps,tick=function(f)
  frame=f;cache.tick()
  if titleStart and not titleReturn then
   if englishPatched and not titleJobEnded then assert(bytes(englishDefinitions.base,65*14)==englishDefinitions.expected,'English definitions unchanged')end
   assert(bit.band(u32(0x801503d8),1)==1 and bit.band(u8(0x80157b23),1)==0 and bit.band(u8(0x80157c4f),1)==0,'Original map remains visible behind title')
   assert(beforePalette==bytes(0x8019c000,512),'Original map palette unchanged')
  end
 end,at_map=function()return loopFrame~=nil end}
end
