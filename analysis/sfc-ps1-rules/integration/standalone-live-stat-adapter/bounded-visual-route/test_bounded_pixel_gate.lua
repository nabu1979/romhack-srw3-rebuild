-- SPDX-License-Identifier: MIT
-- Synthetic bytes only. No game, process, original code, or state execution.
local base=assert(os.getenv('PHASE76_SOURCE'))
local M=dofile(base..'/bounded_pixel_gate.lua')
local checks,cases=0,0
local function check(v,m)checks=checks+1;assert(v,m or 'bounded fixture failure')end
local function copy(v)if type(v)~='table'then return v end;local o={};for k,x in pairs(v)do o[k]=copy(x)end;return o end
local row={index=5,label='05-map-arrival',end_frame=13800}
local geometry={width=320,height=232,bpp=0}
local reference=string.rep('\0',148480)
local selected={}
for i,r in ipairs(M.selected_ranges())do selected[i]={name=r.name,address=r.address,bytes=r.bytes,actual=string.rep(string.char(i),r.bytes),reference=string.rep(string.char(i),r.bytes)}end
local function change(p,x,y,bytes)local n=(y*320+x)*2+1;return p:sub(1,n-1)..(bytes or '\1\2')..p:sub(n+2)end
local function run(p,expected,r,g,s,frame)
 cases=cases+1;return M.evaluate(r or row,frame or 13800,g or geometry,p,expected or reference,s or selected)
end
local out=run(reference)
check(out.accepted and out.reference_equal and out.different_pixels==0,'exact pixels still require state equality')
check(out.selected_state_all_equal and out.selected_state_total_bytes==207096 and #out.selected_ranges==9,'exact nine selected ranges')
local p=reference
for _,xy in ipairs({{240,0},{273,0},{240,21},{273,21}})do p=change(p,xy[1],xy[2])end
out=run(p)
check(out.accepted and not out.reference_equal and out.outside_box_byte_identical,'four inclusive corners allowed')
check(out.inside_different_pixels==4 and out.inside_different_bytes==8 and #out.inside_differences==4,'inside changes recorded exactly')
check(out.inside_differences[1].x==240 and out.inside_differences[1].y==0 and out.inside_differences[1].actual_u16==513 and out.inside_differences[1].reference_u16==0,'changed values and coordinates retained')
local all=reference
for y=0,21 do for x=240,273 do all=change(all,x,y)end end
out=run(all);check(out.accepted and out.inside_different_pixels==748 and #out.inside_differences==748,'whole fixed box retained without truncation')
for _,xy in ipairs({{239,0},{274,0},{240,22},{0,0},{319,231}})do
 out=run(change(p,xy[1],xy[2]));check(not out.accepted and out.reason=='bounded_gate_outside_pixel_mismatch','outside box rejects')
 check(out.outside_different_pixels==1 and out.inside_different_pixels==4,'outside rejection retains inside diff')
end
out=run(change(reference,239,0));check(not out.accepted,'no learned expansion after prior differences')
for i=1,9 do
 local s=copy(selected);s[i].actual='x'..s[i].actual:sub(2)
 out=run(p,nil,nil,nil,s);check(not out.accepted and out.reason=='bounded_gate_selected_state_mismatch' and out.selected_ranges[i].different_bytes==1,'every selected range remains exact')
 out=run(reference,nil,nil,nil,s);check(not out.accepted,'exact pixels cannot bypass state match')
end
for _,r in ipairs({{index=4,label='04',end_frame=13800},{index=4,label='05-map-arrival',end_frame=13800},{index=5,label='06-other',end_frame=13800},{index=5,label='05-map-arrival',end_frame=13801}})do
 out=run(p,nil,r);check(not out.accepted and out.reason=='bounded_gate_wrong_boundary','wrong boundary rejects')
end
out=run(p,nil,nil,nil,nil,13799);check(not out.accepted and out.reason=='bounded_gate_wrong_boundary','wrong execution frame rejects')
for _,g in ipairs({{width=319,height=232,bpp=0},{width=320,height=233,bpp=0},{width=320,height=232,bpp=16},{width=232,height=320,bpp=0},{width=320,height=232}})do
 out=run(p,nil,nil,g);check(not out.accepted and out.reason=='bounded_gate_geometry_mismatch','geometry mismatch rejects')
end
for _,length in ipairs({0,148479,148481})do
 out=run(string.rep('x',length));check(not out.accepted and out.reason=='bounded_gate_pixel_size_mismatch','actual size mismatch rejects')
 out=run(p,string.rep('x',length));check(not out.accepted and out.reason=='bounded_gate_pixel_size_mismatch','reference size mismatch rejects')
end
for _,field in ipairs({'actual','reference'})do local s=copy(selected);s[1][field]=s[1][field]:sub(2);out=run(p,nil,nil,nil,s);check(not out.accepted and out.reason=='bounded_gate_state_size_mismatch','state length mismatch rejects')end
local s=copy(selected);s[9]=nil;out=run(p,nil,nil,nil,s);check(not out.accepted and out.reason=='bounded_gate_state_range_count','missing range rejects')
s=copy(selected);s[1].address=s[1].address+4;out=run(p,nil,nil,nil,s);check(not out.accepted and out.reason=='bounded_gate_state_range_identity','range relocation rejects')
s=copy(selected);s[1],s[2]=s[2],s[1];out=run(p,nil,nil,nil,s);check(not out.accepted and out.reason=='bounded_gate_state_range_identity','range reordering rejects')
local specs=M.selected_ranges();specs[1].address=0;check(M.selected_ranges()[1].address==0x8013BD28,'returned descriptors cannot mutate fixed ranges')
check(reference==string.rep('\0',148480) and selected[1].actual==string.rep('\1',4),'pure gate never mutates fixture bytes')
print(string.format('bounded pixel fixtures: %d cases, %d checks passed; synthetic bytes only',cases,checks))
