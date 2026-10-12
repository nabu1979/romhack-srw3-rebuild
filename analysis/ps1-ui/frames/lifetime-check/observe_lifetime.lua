-- SPDX-License-Identifier: MIT
-- Bounded observation only. Snapshot restore and controller input; no RAM/PC/register edits.
local root=assert(os.getenv('PS1_PHASE_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters()
local ram=ffi.cast('uint8_t*',PCSX.getMemPtr());local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local ready=false;local finished=false;local frame=0;local seq=0;local U=0x80153798;local S=0xed4
local events=assert(io.open(root..'/events.jsonl','w'));local lastmap={};local laststate='';local palbase=nil;local counts={};local upper=false;local lower=false;local loweractive=false;local upperfaces={};local closeframe=nil
local pending=false;local capturecount=0;local uploads={};local writer={};local seenrect={}
lifetime_bps={};lifetime_listeners={}
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function g(n)return tonumber(regs.GPR.n[n])end
local function valid(a,n)return a>=0x80000000 and a+n<=0x80200000 end
local function bytes(a,n)assert(valid(a,n),'RAM bound');return ffi.string(ram+bit.band(a,0x1fffff),n)end
local function j(v)
 if type(v)=='number'then return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 if type(v)=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"'end
 if type(v)=='table'then local t={};for k,x in pairs(v)do t[#t+1]=j(tostring(k))..':'..j(x)end;table.sort(t);return '{'..table.concat(t,',')..'}'end
 return 'null'
end
local function state()
 local l={};for i=0,1 do local b=U+i*S;local f=u32(b+0x1134);l[i]={flags=f,active=bit.band(f,0x1000000)~=0,portrait_count=bit.rshift(f,27),map_pointer=b+0x870,font=u32(U+0x24),raster=u32(U+0x28)}end
 return {layers=l,dialogue_flags=u16(0x8013bff0),ui_flags=u32(U+0x20),clut0=u16(U+0x244),palette_base=u32(0x8013bd24)+0x1200,double_buffer=u32(0x8013c060)}
end
local function emit(kind,x)seq=seq+1;local o={seq=seq,frame=frame,kind=kind,pc=tonumber(regs.pc)};if x then for k,v in pairs(x)do o[k]=v end end;events:write(j(o)..'\n');events:flush()end
local function save(name,b)local f=assert(io.open(root..'/'..name,'wb'));f:write(b);f:close()end
local function capture(name)
 local ss=PCSX.GPU.takeScreenShot();save(name..'.pixels',tostring(ss.data));save(name..'.json',j({frame=frame,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),state=state()})..'\n')
 save(name..'.ui',bytes(U,0x2100));local p=u32(0x8013bd24);if valid(p+0x1200,0x600)then save(name..'.palette',bytes(p+0x1200,0x600))end
end
local function finish(reason,code)
 if finished then return end;finished=true;capture('final');save('final.ram',bytes(0x80000000,0x200000));emit('complete',{reason=reason,counts=counts,upper_seen=upper,lower_seen=lower,upper_portraits=upperfaces,upload_counts=uploads,palette_writer_counts=writer,state=state()});events:close();PCSX.quit(code or 0)
end
local function safe(cb)local ok,err=pcall(cb);if not ok then print('LIFETIME ERROR '..tostring(err));emit('observer_error',{error=tostring(err)});finish('observer error',3)end end
local function bp(a,name,cb)lifetime_bps[#lifetime_bps+1]=PCSX.addBreakpoint(a,'Exec',4,name,function()if ready and not finished then safe(function()counts[name]=(counts[name]or 0)+1;cb()end)end;return true end)end
local function args()return {a0=g('a0'),a1=g('a1'),a2=g('a2'),a3=g('a3'),arg4=u32(g('sp')+16),ra=g('ra')}end
bp(0x8006a324,'atlas_loader',function()emit('atlas_loader',args());pending=true end)
bp(0x8006a400,'atlas_uploaded',function()emit('atlas_uploaded',{palette_base=u32(0x8013bd24)+0x1200});pending=true end)
bp(0x80074818,'dialogue_setup',function()local a=args();a.state=state();emit('dialogue_setup',a);pending=true end)
bp(0x8006eac8,'portrait_setup',function()local a=args();a.state=state();emit('portrait_setup',a);if bit.band(a.a0,0x7f)==1 then upperfaces[tostring(a.a3)]=true end;pending=true end)
bp(0x80071720,'template',function()local a=args();a.state=state();emit('template',a);if a.a0==4 then lower=true end;if a.a0==5 then upper=true end;pending=true end)
bp(0x80070734,'resource_resolved',function()emit('resource_resolved',{record=g('v0'),x=g('s1'),y=g('s0'),state=state()})end)
bp(0x8007089c,'resource_map_copied',function()emit('resource_map_copied',{state=state()});pending=true end)
bp(0x80054538,'decompress',function()local a=args();if a.a0==0x80037040 or a.a0==0x8004dfa8 then emit('resource_decompress',a)end end)
local function upload(name)
 local p=g('a0');if not valid(p,8)then emit('gpu_rect_unreadable',args());return end
 local x,y,w,h=u16(p),u16(p+2),u16(p+4),u16(p+6);local key=string.format('%s:%d:%d:%d:%d:%08x',name,x,y,w,h,g('ra'));uploads[key]=(uploads[key]or 0)+1
 local atlas=x<1024 and x+w>960 and y<368 and y+h>256;local clut=y<=490 and y+h>489
 local a=args();a.x=x;a.y=y;a.w=w;a.h=h;a.ordinal=uploads[key];a.atlas_overlap=atlas;a.dialogue_palette_overlap=clut
 if atlas or clut or not seenrect[key]then emit('gpu_transfer',a);seenrect[key]=true end
 if name=='LoadImage'and (atlas or clut)and valid(a.a1,w*h*2)and w*h*2<=16384 then
  -- Raw transfer payload is private and only for first occurrence of identical rectangle/caller.
  if uploads[key]==1 then local fn='upload-'..seq..'.bin';save(fn,bytes(a.a1,w*h*2));emit('private_transfer_saved',{file=fn,bytes=w*h*2})end
 end
end
bp(0x80104d78,'LoadImage',function()upload('LoadImage')end)
bp(0x80104dd8,'StoreImage',function()upload('StoreImage')end)
bp(0x80104e38,'MoveImage',function()upload('MoveImage')end)
local function watchpalette()
 local p=u32(0x8013bd24)+0x1200;if p==palbase or not valid(p,0x600)then return end;palbase=p;emit('palette_watch',{base=p,bytes=0x600})
 lifetime_bps[#lifetime_bps+1]=PCSX.addBreakpoint(p,'Write',0x600,'bounded UI palette writers',function(a,n,cause)
  if ready and not finished then local pc=tonumber(regs.pc);local key=string.format('%08x:%s',pc,tostring(cause));writer[key]=(writer[key]or 0)+1
   if writer[key]<=3 then emit('palette_write',{address=a,width=n,cause=tostring(cause),writer_pc=pc,ra=g('ra'),timing='pre-store for CPU breakpoints'})end
  end;return true
 end)
end
lifetime_listeners[#lifetime_listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()ready=true;frame=0;emit('snapshot_restored',{state=state()});watchpalette();capture('initial');save('initial.ram',bytes(0x80000000,0x200000))end)
lifetime_listeners[#lifetime_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()if finished then return end;safe(function()
 if not ready then if not lifetime_load_requested then lifetime_load_requested=true;PCSX.loadSaveState(Support.File.open(cfg.snapshot,'READ'))end;return end
 frame=frame+1;watchpalette()
 for _,a in ipairs(cfg.actions)do if frame==a.frame then if a.down then pad.setOverride(B[a.button])else pad.clearOverride(B[a.button])end;emit('controller',{button=a.button,down=a.down})end end
 if frame==30 then pad.setOverride(B.START);emit('controller',{button='START',down=true})end
 if frame==45 then pad.clearOverride(B.START);emit('controller',{button='START',down=false})end
 if frame>=300 and not closeframe then if frame%150==0 then pad.setOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=true})elseif frame%150==15 then pad.clearOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=false})end end
 local st=state();local sig=j({l0=st.layers[0].flags,l1=st.layers[1].flags,dialogue_flags=st.dialogue_flags,clut0=st.clut0,palette_base=st.palette_base})
 if sig~=laststate then laststate=sig;emit('state_change',{state=st});pending=true end
 for i=0,1 do local m=bytes(U+i*S+0x870,2240);if m~=lastmap[i]then lastmap[i]=m;local fn=string.format('map-%06d-layer%d.bin',frame,i);save(fn,m);emit('map_change',{layer=i,file=fn});pending=true end end
 if lower and st.layers[0].active then loweractive=true end
 if upper and loweractive and not st.layers[0].active and not st.layers[1].active and not closeframe then closeframe=frame;pad.clearOverride(B.CIRCLE);emit('both_closed',{state=st})end
 if pending and frame%15==0 then pending=false;capturecount=capturecount+1;if capturecount<=180 then capture(string.format('capture-%04d-f%06d',capturecount,frame))end end
 if frame%300==0 then emit('progress',{state=st})end
 if closeframe and frame>=closeframe+120 then finish('upper and lower dialogue observed, both layers closed, plus 120 frames');return end
 if frame>=cfg.frames then finish('frame bound',2)end
end)end)
emit('observer_armed',{snapshot_restore=true,cpu_register_writes=0,ram_writes=0,controller_schedule='START at30..45; CIRCLE every150 frames from300 for15 frames; stop after upper/lower close'})
