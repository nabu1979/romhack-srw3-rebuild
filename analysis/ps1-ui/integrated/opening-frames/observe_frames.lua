-- SPDX-License-Identifier: MIT
-- Native disc observation only. Game memory, PC/GPR and GPU are read-only.
-- No CPU register, PC, game code, direct GPU, original file, or save-state writes.
local root=assert(os.getenv('PS1_FRAME_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters()
local ram=ffi.cast('const uint8_t*',PCSX.getMemPtr());local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local U=0x80153798;local S=0xed4;local frame=0;local seq=0;local finished=false;local exe=false;local atlascount=0;local writes=0;local current=nil;local pendingmap=nil;local upper=false;local lower=false;local loweractive=false;local closed=nil;local facecount=0;local mapcount=0;local capture_pending=false;local captures=0;local laststate='';local lastmap={};local transfers={};local conflict=0
runtime_bps={};runtime_listeners={}
local startup=assert(io.open(root..'/startup-primitives.bin','wb'))
local events=assert(io.open(root..'/events.jsonl','wb'));local prims=assert(io.open(root..'/primitives.bin','wb'))
local function read(name)local f=assert(io.open(root..'/'..name,'rb'));local b=f:read('*a');f:close();return b end
local oa=read('original_atlas.bin');local ca=read('candidate_atlas.bin');local om=read('original_map.bin');local cm=read('candidate_map.bin')
assert(#oa==17252 and #ca==#oa and #om==656 and #cm==#om)
local expected_payload=read('expected-exe.payload');local expected_maps={}
for k,v in pairs(cfg.records)do expected_maps[k]=read(v.file) end
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function g(n)return tonumber(regs.GPR.n[n])end
local function valid(a,n)return a>=0x80000000 and a+n<=0x80200000 end
local function bytes(a,n)assert(valid(a,n),'RAM range');return ffi.string(ram+bit.band(a,0x1fffff),n)end
local function save(n,b)local f=assert(io.open(root..'/'..n,'wb'));f:write(b);f:close()end
local function j(v)
 if type(v)=='number'then return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 if type(v)=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"'end
 if type(v)=='table'then local a={};for k,x in pairs(v)do a[#a+1]=j(tostring(k))..':'..j(x)end;table.sort(a);return '{'..table.concat(a,',')..'}'end
 return 'null'
end
local function state()
 local l={};for i=0,1 do local b=U+i*S;local f=u32(b+0x1134);l[i]={flags=f,active=bit.band(f,0x1000000)~=0,extra_gate=bit.band(u32(b+0x1138),4),adjust=u16(b+0x1134)}end
 return {layers=l,dialogue_flags=u16(0x8013bff0),ui_flags=u32(U+0x20),clut7=u16(U+0x252),font=u32(U+0x24),raster=u32(U+0x28),palette_base=u32(0x8013bd24)+0x1200,db=u32(0x8013c060)}
end
local function emit(kind,x)
 seq=seq+1;local o={seq=seq,frame=frame,kind=kind,pc=tonumber(regs.pc)}
 if frame>=8400 then o.vm_argument=u32(0x8013bf78);o.vm_opcode=u32(0x8013bf7c);o.vm_depth=u32(0x8013bf98);o.pad_pressed=u16(0x801557e2);o.pad_held=u16(0x801557e4);o.bgm={bank=u8(0x801565f8),state=u8(0x801565fb),sequence=u16(0x801565fc),soundbank=u16(0x801565fe),left=u16(0x801565f4),right=u16(0x801565f6)}end
 if x then for k,v in pairs(x)do o[k]=v end end;events:write(j(o)..'\n');events:flush()
end
local function args()return {a0=g('a0'),a1=g('a1'),a2=g('a2'),a3=g('a3'),ra=g('ra')}end
local function capture(name)
 if frame>=8400 then assert(u32(U+0x24)==0x80038148,'Native rawfont pointer');assert(bytes(0x80038148,90112)==expected_payload:sub(0x28149,0x3e148),'Native full rawfont')end
 local ss=PCSX.GPU.takeScreenShot();save(name..'.pixels',tostring(ss.data));save(name..'.json',j({frame=frame,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),state=state()})..'\n')
 save(name..'.ui',bytes(U,0x2100));local p=u32(0x8013bd24);if valid(p,16384)then save(name..'.palette',bytes(p,16384))end
 local fp=u32(U+0x28);if valid(fp,8192)then save(name..'.font',bytes(fp,8192))end
end
local function finish(reason,code)
 if finished then return end;finished=true;capture('final');save('final.ram',bytes(0x80000000,0x200000));emit('complete',{reason=reason,atlas_loads=atlascount,write_bytes=writes,map_copies=mapcount,portrait_calls=facecount,upper_seen=upper,lower_seen=lower,closed=closed,transfer_counts=transfers,conflicts=conflict,state=state()});events:close();prims:close();startup:close();PCSX.quit(code or 0)
end
local function safe(cb)local ok,err=pcall(cb);if not ok then print('FRAME ERROR '..tostring(err));emit('observer_error',{error=tostring(err)});finish('observer error',3)end end
local function bp(a,n,cb)runtime_bps[#runtime_bps+1]=PCSX.addBreakpoint(a,'Exec',4,n,function()if not finished then safe(cb)end;return true end)end
bp(0x80054274,'natural EXE entry',function()assert(not exe);exe=true;emit('exe_entry',args());save('loaded-exe.payload',bytes(0x80010000,1228800));assert(bytes(0x80010000,1228800)==expected_payload,'Natural whole EXE differs')end)
bp(0x8006a324,'atlas loader entry',function()assert(exe);emit('atlas_loader',args())end)
bp(0x8006a354,'atlas natural post-decode',function()
 atlascount=atlascount+1;assert(atlascount<=2,'Third atlas acquisition unsupported');assert(bytes(0x801d0000,#ca)==ca,'Native decoded atlas identity')
 save('atlas-natural-'..atlascount..'.bin',bytes(0x801d0000,#ca));emit('atlas_native_postdecode',{bytes=#ca,loader=atlascount,pixelbase=0x801d0364})
end)
bp(0x80071720,'template entry',function()
 assert(current==nil,'Nested template unsupported');current=g('a0');if current==4 then lower=true elseif current==5 then upper=true end
 if frame>=8400 then local a=args();a.state=state();emit('template',a);capture_pending=true end
end)
bp(0x800718e0,'template exit',function()current=nil end)
bp(0x80070734,'map resolved',function()
 pendingmap={record=g('v0'),originx=g('s1'),originy=g('s0'),template=current,pointer=u32(U),buffer=g('s2')}
 emit('resource_resolved',pendingmap)
end)
bp(0x80070740,'map natural post-decode',function()
 assert(pendingmap,'Missing resolved map');local m=pendingmap;pendingmap=nil
 local expect=expected_maps[m.record];assert(expect,'Unknown map address');assert(bytes(m.buffer,#expect)==expect,'Native map decode mismatch');emit('native_map_verified',{record=m.record,bytes=#expect,template=m.template})
 if m.template==4 or m.template==5 then
  assert(m.record==0x8004e148 and m.originx==0 and m.originy==(m.template==4 and 19 or 1),'Target dispatch contract')
  assert(m.pointer==(m.template==4 and 0x80035380 or 0x8003539e),'Template argument pointer')
  local layer=m.template==4 and 0 or 1;assert(u16(U+layer*S+0x1134)==0,'Map adjustment would alter bank/path')
  assert(bytes(m.buffer,#cm)==cm,'Native target map identity');mapcount=mapcount+1
  local n=0
  emit('target_map_postdecode',{template=m.template,buffer=m.buffer,changed_bytes=n});capture_pending=true
 else
  local b=m.buffer;local off=u8(b+4)*16777216+u8(b+5)*65536+u8(b+6)*256+u8(b+7)-4;local n=u8(b+10)*u8(b+11)
  if off>=0 and n<=4096 and valid(b+off,n*2)then for i=0,n-1 do local c=u8(b+off+i*2)*256+u8(b+off+i*2+1);local t=c%4096;if (t>=259 and t<=281)or math.floor(c/4096)==7 then conflict=conflict+1;emit('non_target_asset_reference',{record=m.record,template=m.template,cell=i,tile=t,bank=math.floor(c/4096)})end end end
 end
end)
bp(0x8007089c,'map copy completed',function()if frame>=8400 then emit('map_copy_completed',{state=state()})end end)
bp(0x8006eac8,'portrait setup',function()if frame>=8400 then facecount=facecount+1;local a=args();a.state=state();emit('portrait_setup',a);capture_pending=true end end)
bp(0x80074818,'dialogue setup',function()if frame>=8400 then emit('dialogue_setup',args())end end)
bp(0x80069d30,'VM fetch',function()if frame>=8400 then local p=g('v0');if valid(p,1)then emit('vm_fetch',{fetch=p,opcode=u8(p)})end end end)
bp(0x80069af4,'VM handler return',function()if frame>=8400 then emit('vm_return',{value=g('v0'),ra=g('ra')})end end)
for _,q in ipairs({{0x80055410,'sound_enqueue'},{0x80055d20,'sequence_play'},{0x80055dc4,'sequence_volume'},{0x800dcf28,'voice_handler'},{0x800dd070,'voice_stop_handler'}})do bp(q[1],q[2],function()if frame>=8400 then emit(q[2],args())end end)end
local function transfer(name)
 local p=g('a0');if not valid(p,8)then return end;local x,y,w,h=u16(p),u16(p+2),u16(p+4),u16(p+6);local key=string.format('%s:%d:%d:%d:%d:%08x',name,x,y,w,h,g('ra'));transfers[key]=(transfers[key]or 0)+1
 local atlas=x<1024 and x+w>960 and y<368 and y+h>256
 if atlas or (frame>=8400 and y<=491 and y+h>489)then local a=args();a.api=name;a.x=x;a.y=y;a.w=w;a.h=h;a.atlas=atlas;emit('gpu_transfer',a)end
 if atlas and name=='LoadImage'and valid(g('a1'),w*h*2)then save('atlas-upload-'..frame..'.bin',bytes(g('a1'),w*h*2))end
end
for _,q in ipairs({{0x80104d78,'LoadImage'},{0x80104dd8,'StoreImage'},{0x80104e38,'MoveImage'}})do bp(q[1],q[2],function()transfer(q[2])end)end
local function packed(v)return string.char(bit.band(v,255),bit.band(bit.rshift(v,8),255),bit.band(bit.rshift(v,16),255),bit.band(bit.rshift(v,24),255))end
bp(0x80109750,'primitive append',function()
 local p=g('a1');if not valid(p,8)then return end;local n=u8(p+3)*4;if n>0 and n<=64 and valid(p+4,n)then local stream=frame>=8400 and prims or startup;stream:write(packed(frame)..packed(g('ra'))..packed(p)..packed(n)..bytes(p+4,n))end
end)
local fixed={{3900,'START',true},{3930,'START',false},{4500,'START',true},{4530,'START',false},{5400,'CIRCLE',true},{5430,'CIRCLE',false},{6200,'R1',true},{6260,'R1',false},{8400,'R1',true},{8450,'R1',false},{8430,'START',true},{8445,'START',false}}
local function button(b,d)if d then pad.setOverride(B[b])else pad.clearOverride(B[b])end;emit('controller',{button=b,down=d})end
runtime_listeners[#runtime_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()if finished then return end;safe(function()
 frame=frame+1
 for _,a in ipairs(fixed)do if frame==a[1]then button(a[2],a[3])end end
 if frame>=8700 and not closed then if frame%150==0 then button('CIRCLE',true)elseif frame%150==15 then button('CIRCLE',false)end end
 if frame==4800 or frame==5355 or frame==5390 then capture('menu-'..frame);emit('menu_capture',{state=state()}) end
 if frame==8400 then capture('initial');save('initial.ram',bytes(0x80000000,0x200000))end
 if frame>=8400 then
  local st=state();local sig=j(st);if sig~=laststate then laststate=sig;emit('state_change',{state=st});capture_pending=true end
  for i=0,1 do local b=bytes(U+i*S+0x870,2240);if b~=lastmap[i]then lastmap[i]=b;save(string.format('map-%06d-layer%d.bin',frame,i),b);emit('map_change',{layer=i});capture_pending=true end end
  if lower and st.layers[0].active then loweractive=true end
  if upper and loweractive and not st.layers[0].active and not st.layers[1].active and not closed then closed=frame;button('CIRCLE',false);emit('both_closed',{state=st})end
  if capture_pending and frame%15==0 and captures<180 then capture_pending=false;captures=captures+1;capture(string.format('capture-%06d',frame))end
 end
 if frame%600==0 then emit('progress')end
 if closed and frame>=closed+120 then finish('upper/lower/face progression, both closed plus120');return end
 if frame>=cfg.frames then finish('frame bound',2)end
end)end)
emit('observer_armed',{mode=cfg.mode,cpu_register_writes=0,disc_patch=true,snapshot_restore=false,ram_writes=0,native_opening_and_frames=true})
