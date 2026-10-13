-- SPDX-License-Identifier: MIT
-- Self-authored host data only. No emulator/game process or guest instruction.
local M=dofile(assert(os.getenv('PHASE76_SOURCE'))..'/state_route_gate.lua')
local ranges,rows=M.selected_ranges(),M.boundaries()
local checks,cases=0,0
local function check(ok,why)checks=checks+1;assert(ok,why)end
local function clone(v)if type(v)~='table'then return v end;local c={};for k,x in pairs(v)do c[k]=clone(x)end;return c end
local function spans()
 local s={};for i,r in ipairs(ranges)do s[i]={name=r.name,address=r.address,bytes=r.bytes,actual=string.rep('s',r.bytes),reference=string.rep('s',r.bytes)}end;return s
end
local function evaluate(i,change)
 cases=cases+1;local r=clone(rows[i]);local geometry={width=r.width,height=r.height,bpp=r.bpp};local n=r.width*r.height*2
 local args={row=r,frame=r.end_frame,geometry=geometry,pixels=string.rep('\0',n),reference=string.rep('\0',n),selected=r.state_required and spans() or nil}
 if change then change(args)end
 return M.evaluate(args.row,args.frame,args.geometry,args.pixels,args.reference,args.selected)
end
local function accept(i,change)local r=evaluate(i,change);check(r.accepted,r.reason);return r end
local function reject(i,change,reason)local r=evaluate(i,change);check(not r.accepted and r.reason==reason,tostring(r.reason)..' expected '..reason);return r end
local count=0
for i,r in ipairs(rows)do
 local got=accept(i);check(got.reference_equal and got.different_bytes==0 and got.different_pixels==0 and got.difference_bbox==false,'exact image measurement')
 check(M.requires_state(r)==(i<=41 or i==49),'fixed route selection')
 if r.state_required then count=count+1;check(got.selected_state_all_equal and got.selected_state_checked and got.selected_state_total_bytes==207096,'exact nine state byte ranges')
 else check(got.selected_state_checked==false and got.selected_state_all_equal==nil,'animation does not claim state equality')end
end
check(count==42 and #rows-count==7,'exact 42/7 partition')
-- Exact image equality is never sufficient to accept state mismatch.
for i,r in ipairs(ranges)do
 for _,pos in ipairs({1,r.bytes})do
  local out=reject(5,function(a)local v=a.selected[i].actual;a.selected[i].actual=v:sub(1,pos-1)..'x'..v:sub(pos+1)end,'state_route_selected_state_mismatch')
  check(out.reference_equal and not out.selected_state_all_equal and out.selected_ranges[i].different_bytes==1,'every range and both byte edges enforced')
 end
 for _,field in ipairs({'name','address','bytes'})do reject(5,function(a)a.selected[i][field]=field=='name' and 'bad' or a.selected[i][field]+1 end,'state_route_state_range_identity')end
 for _,field in ipairs({'actual','reference'})do
  reject(5,function(a)a.selected[i][field]=a.selected[i][field]:sub(2)end,'state_route_state_size_mismatch')
  reject(5,function(a)a.selected[i][field]=a.selected[i][field]..'x'end,'state_route_state_size_mismatch')
  reject(5,function(a)a.selected[i][field]=nil end,'state_route_state_size_mismatch')
 end
end
for _,change in ipairs({function(a)a.selected=nil end,function(a)a.selected[9]=nil end,function(a)a.selected[10]=clone(a.selected[1])end,function(a)a.selected.extra={}end,function(a)a.selected[0]={}end,function(a)a.selected[2]=nil end,function(a)a.selected[1.5]={}end})do reject(5,change,'state_route_state_range_count')end
reject(5,function(a)a.selected[1],a.selected[2]=a.selected[2],a.selected[1]end,'state_route_state_range_identity')
-- No configurable region: any valid-image difference is retained as an observation.
for _,i in ipairs({1,5,6,41,42,48,49})do
 for _,xy in ipairs({{0,0},{319,0},{0,rows[i].height-1},{319,rows[i].height-1},{160,100}})do
  local x,y=xy[1],xy[2];local out=accept(i,function(a)local n=(y*320+x)*2+1;a.pixels=a.pixels:sub(1,n-1)..'\1\2'..a.pixels:sub(n+2)end)
  check(not out.reference_equal and out.different_pixels==1 and out.different_bytes==2,'truthful one-pixel difference')
  local b=out.difference_bbox;check(b.x_min==x and b.x_max==x and b.y_min==y and b.y_max==y,'exact one-pixel bbox')
 end
end
local all=accept(49,function(a)a.pixels=string.rep('\1',#a.pixels)end)
check(all.different_pixels==320*232 and all.different_bytes==320*232*2 and not all.reference_equal,'all pixels measured, no visual tolerance claim')
check(all.difference_bbox.x_min==0 and all.difference_bbox.x_max==319 and all.difference_bbox.y_min==0 and all.difference_bbox.y_max==231,'full image bounding box')
for _,i in ipairs({1,42,49})do
 for _,key in ipairs({'width','height','bpp'})do reject(i,function(a)a.geometry[key]=a.geometry[key]+1 end,'state_route_geometry_mismatch')end
 for _,key in ipairs({'pixels','reference'})do
  reject(i,function(a)a[key]=a[key]:sub(2)end,'state_route_pixel_size_mismatch');reject(i,function(a)a[key]=a[key]..'x'end,'state_route_pixel_size_mismatch');reject(i,function(a)a[key]=nil end,'state_route_pixel_size_mismatch')
 end
 for _,change in ipairs({function(a)a.row.label='bad'end,function(a)a.row.end_frame=a.row.end_frame+1 end,function(a)a.frame=a.frame+1 end,function(a)a.row.index=50 end})do reject(i,change,'state_route_wrong_boundary')end
end
for i=42,48 do reject(i,function(a)a.selected=spans()end,'state_route_unexpected_state_selection')end
reject(49,function(a)a.selected=nil end,'state_route_state_range_count')
local r=M.selected_ranges();r[1].address=0;check(M.selected_ranges()[1].address==0x8013BD28,'caller cannot mutate fixed ranges')
local r=M.boundaries();r[49].state_required=false;check(M.boundaries()[49].state_required==true,'caller cannot change terminal requirement')
print(string.format('state route gate mocks: %d cases, %d checks passed; no native/game execution',cases,checks))
