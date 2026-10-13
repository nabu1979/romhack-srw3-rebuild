-- SPDX-License-Identifier: MIT
-- Host fixtures only; never launches an emulator or modifies captured evidence.
local base=assert(os.getenv('PHASE76_SOURCE'))
local M=dofile(base..'/state_route_gate.lua')
local cfg=dofile(base..'/../phase80-state-route-gate/prepared-01/config.lua').native
local rows,ranges=M.boundaries(),M.selected_ranges()
local checks,cases=0,0
local function check(v,m)checks=checks+1;assert(v,m)end
local function clone(v)if type(v)~='table'then return v end;local c={};for k,x in pairs(v)do c[k]=clone(x)end;return c end
local function fixture(i)
 local memory={}
 if i==41 or i==49 then for _,f in ipairs(M.stage_fields(i,cfg))do for j=0,f.bytes-1 do local v=math.floor(f.expected/(256^j))%256;memory[f.address+j]=v end end end
 local function read(a,n)local v=0;for j=0,n-1 do v=v+(memory[a+j]or 0)*256^j end;return v end
 return memory,read
end
local function evaluate(i,change)
 cases=cases+1;local row=clone(rows[i]);local memory,read=fixture(i)
 local a={row=row,frame=row.end_frame,geometry={width=row.width,height=row.height,bpp=row.bpp},pixels=string.rep('\0',row.width*row.height*2),reference=string.rep('\0',row.width*row.height*2),selected={},read=read,cfg=cfg,memory=memory}
 for j,r in ipairs(ranges)do a.selected[j]={name=r.name,address=r.address,bytes=r.bytes,actual=string.rep('s',r.bytes),reference=string.rep('s',r.bytes)}end
 if change then change(a)end
 return M.evaluate(a.row,a.frame,a.geometry,a.pixels,a.reference,a.selected,a.read,a.cfg)
end
local function accept(i,change)local o=evaluate(i,change);check(o.accepted,o.reason);return o end
local function reject(i,change,reason)local o=evaluate(i,change);check(not o.accepted and o.reason==reason,o.reason);return o end
for i=1,49 do
 local o=accept(i);check(o.reference_equal and o.different_bytes==0 and o.different_pixels==0,'exact image')
 check(o.selected_state_all_equal and o.selected_state_total_bytes==207096 and #o.selected_ranges==9,'all nine ranges retained')
 check(o.hard_range_count==(rows[i].state_required and 6 or 0) and o.hard_state_total_bytes==(rows[i].state_required and 20 or 0),'fixed narrow selection')
 check((o.stage_fields~=nil)==(i==41 or i==49),'only stage-valid fields')
end
for i,r in ipairs(ranges)do
 local hard=r.name~='main_pool' and r.name~='save_input' and r.name~='save_output'
 for _,pos in ipairs({1,r.bytes})do
  local change=function(a)local v=a.selected[i].actual;a.selected[i].actual=v:sub(1,pos-1)..'x'..v:sub(pos+1)end
  local o=hard and reject(5,change,'state_route_narrow_state_mismatch')or accept(5,change)
  check(not o.selected_state_all_equal and o.selected_ranges[i].different_bytes==1 and o.reference_equal,'truthful exact-image/state mismatch')
  check(o.selected_ranges[i].hard_required==hard,'fixed gate role')
  local span=o.selected_ranges[i].difference_spans[1];check(span.first==r.address+pos-1 and span.last==span.first and span.bytes==1,'range difference address')
  local animation=accept(42,change);check(not animation.selected_state_all_equal and animation.hard_state_all_equal,'animation measurements never become hard range gates')
 end
 for _,key in ipairs({'name','address','bytes'})do reject(5,function(a)a.selected[i][key]=key=='name' and 'bad' or a.selected[i][key]+1 end,'state_route_state_range_identity')end
 for _,key in ipairs({'actual','reference'})do
  for _,mode in ipairs({'short','long','nil'})do reject(5,function(a)local v=a.selected[i][key];a.selected[i][key]=mode=='short' and v:sub(2)or mode=='long' and v..'x'or nil end,'state_route_state_size_mismatch')end
 end
end
-- Arbitrary broad differences are fully recorded, with no address whitelist or equivalence claim.
local broad=accept(4,function(a)for i=4,6 do a.selected[i].actual=string.rep('x',a.selected[i].bytes)end end)
check(not broad.selected_state_all_equal and broad.hard_state_all_equal and not broad.visual_equivalence_claim,'broad record-only truthfulness')
check(broad.selected_ranges[4].different_bytes==191460 and broad.selected_ranges[5].different_bytes==7808 and broad.selected_ranges[6].different_bytes==7808,'all broad bytes measured')
for _,i in ipairs({1,41,42,49})do
 for _,key in ipairs({'width','height','bpp'})do reject(i,function(a)a.geometry[key]=a.geometry[key]+1 end,'state_route_geometry_mismatch')end
 for _,key in ipairs({'pixels','reference'})do reject(i,function(a)a[key]=a[key]:sub(2)end,'state_route_pixel_size_mismatch')end
 for _,change in ipairs({function(a)a.row.label='bad'end,function(a)a.row.end_frame=a.frame+1 end,function(a)a.frame=a.frame+1 end,function(a)a.row.index=50 end})do reject(i,change,'state_route_wrong_boundary')end
 for _,xy in ipairs({{0,0},{319,rows[i].height-1},{160,100}})do
  local o=accept(i,function(a)local p=(xy[2]*320+xy[1])*2+1;a.pixels=a.pixels:sub(1,p-1)..'ab'..a.pixels:sub(p+2)end)
  check(not o.reference_equal and o.different_bytes==2 and o.different_pixels==1,'truthful pixels');check(o.difference_bbox.x_min==xy[1] and o.difference_bbox.y_max==xy[2],'pixel bbox')
 end
end
for _,change in ipairs({function(a)a.selected=nil end,function(a)a.selected[9]=nil end,function(a)a.selected[10]={}end,function(a)a.selected.extra={}end,function(a)a.selected[0]={}end})do reject(5,change,'state_route_state_range_count')end
for _,i in ipairs({1,40,42,48})do accept(i,function(a)a.read=function()error('early/animation field read forbidden')end;a.cfg=nil end)end
for _,i in ipairs({41,49})do
 reject(i,function(a)a.read=nil end,'semantic_stage_invalid')
 reject(i,function(a)a.memory[0x8015DC80]=255 end,'semantic_stage_field_mismatch')
 local fields=M.stage_fields(i,cfg)
 for _,f in ipairs(fields)do
  cases=cases+1;local memory,read=fixture(i)
  -- Change the first covered byte enough to alter each masked predicate.
  local offset=f.divisor and f.divisor or 1;memory[f.address]=((memory[f.address]or 0)+offset)%256
  local o=M.evaluate_stage(i,read,cfg);check(not o.accepted and o.reason=='semantic_stage_field_mismatch','every stage field checked: '..f.name)
 end
end
-- Readiness uses saved zero result/display fields; later 3/2 flags are premature.
reject(41,function(a)a.memory[0x8013C110]=3 end,'semantic_stage_field_mismatch')
reject(41,function(a)a.memory[0x8015A436]=32 end,'semantic_stage_field_mismatch')
-- Terminal saved morale/selection changes are deliberately not entry prerequisites.
accept(49,function(a)a.memory[0x8019A7C9]=101;a.memory[0x8019A72D]=101;a.memory[0x8013BFFC]=63;a.memory[0x8013BFFD]=8 end)
-- Preserve precisely the original masks, not high-byte/fullword snapshot identity.
accept(41,function(a)a.memory[0x8019A7C3]=255;a.memory[0x8019A727]=255;a.memory[0x8019A5FC]=2;a.memory[0x8019AEC2]=2;a.memory[0x8019AEC3]=243 end)
local bad=clone(cfg);bad.source_stat_bytes[1]=0;local _,read=fixture(41);check(not M.evaluate_stage(41,read,bad).accepted,'old/current source table config cannot be substituted')
local bad=clone(cfg);bad.selected_table_spans[1].address=0;check(not M.evaluate_stage(41,read,bad).accepted,'original table identity')
local copy=M.selected_ranges();copy[1].address=0;check(M.selected_ranges()[1].address==0x8013BD28,'immutable fixed ranges')
print(string.format('semantic route gate mocks: %d cases, %d checks passed; no native/game execution',cases,checks))
