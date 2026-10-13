-- SPDX-License-Identifier: MIT
-- Fixed observation predicate; no game API, learned tolerance, or ignored state bytes.
local M={}
local ranges={
 {name='pointer_unit',address=0x8013BD28,bytes=4},
 {name='pointer_state',address=0x8013BD3C,bytes=4},
 {name='pointer_scenario',address=0x8013BD40,bytes=4},
 {name='main_pool',address=0x8019141C,bytes=191460},
 {name='save_input',address=0x801C0000,bytes=7808},
 {name='save_output',address=0x801C6000,bytes=7808},
 {name='result_side0_d4',address=0x8013C114,bytes=2},
 {name='result_side1_d4',address=0x8013C10C,bytes=2},
 {name='result_special',address=0x80157428,bytes=4},
}
local rows={
 {index=1,label='01-openbios-direct',end_frame=6600,width=320,height=232,bpp=0,state_required=true},
 {index=2,label='02-direct-continue',end_frame=8400,width=320,height=232,bpp=0,state_required=true},
 {index=3,label='03-intro-skip',end_frame=10800,width=320,height=232,bpp=0,state_required=true},
 {index=4,label='04-dialogue-1',end_frame=12000,width=320,height=232,bpp=0,state_required=true},
 {index=5,label='05-map-arrival',end_frame=13800,width=320,height=232,bpp=0,state_required=true},
 {index=6,label='06-map-menu',end_frame=14400,width=320,height=232,bpp=0,state_required=true},
 {index=7,label='07-map-dialogue-2',end_frame=15600,width=320,height=232,bpp=0,state_required=true},
 {index=8,label='08-system-menu',end_frame=16200,width=320,height=232,bpp=0,state_required=true},
 {index=9,label='09-save-highlight',end_frame=16500,width=320,height=232,bpp=0,state_required=true},
 {index=10,label='10-save-enter',end_frame=17100,width=320,height=232,bpp=0,state_required=true},
 {index=11,label='11-save-confirm',end_frame=18000,width=320,height=232,bpp=0,state_required=true},
 {index=12,label='12-create-system-data',end_frame=18900,width=320,height=232,bpp=0,state_required=true},
 {index=13,label='13-return-title',end_frame=20700,width=320,height=232,bpp=0,state_required=true},
 {index=14,label='14-finish-exit',end_frame=21900,width=320,height=232,bpp=0,state_required=true},
 {index=15,label='15-title-wait',end_frame=23700,width=320,height=232,bpp=0,state_required=true},
 {index=16,label='16-continue-highlight',end_frame=24000,width=320,height=232,bpp=0,state_required=true},
 {index=17,label='17-continue-load',end_frame=25800,width=320,height=232,bpp=0,state_required=true},
 {index=18,label='18-loaded-menu',end_frame=26100,width=320,height=232,bpp=0,state_required=true},
 {index=19,label='battle01-system',end_frame=26400,width=320,height=232,bpp=0,state_required=true},
 {index=20,label='battle02-system',end_frame=26700,width=320,height=232,bpp=0,state_required=true},
 {index=21,label='battle03-phase-confirm',end_frame=27000,width=320,height=232,bpp=0,state_required=true},
 {index=22,label='battle04-enemy-phase',end_frame=27900,width=320,height=232,bpp=0,state_required=true},
 {index=23,label='battle05-enemy-dialogue',end_frame=28500,width=320,height=232,bpp=0,state_required=true},
 {index=24,label='battle06-enemy-dialogue',end_frame=29100,width=320,height=232,bpp=0,state_required=true},
 {index=25,label='battle07-enemy-dialogue',end_frame=29400,width=320,height=232,bpp=0,state_required=true},
 {index=26,label='battle08-enemy-dialogue',end_frame=29700,width=320,height=232,bpp=0,state_required=true},
 {index=27,label='battle09-enemy-dialogue',end_frame=30000,width=320,height=232,bpp=0,state_required=true},
 {index=28,label='battle10-enemy-dialogue',end_frame=30300,width=320,height=232,bpp=0,state_required=true},
 {index=29,label='battle11-enemy-dialogue',end_frame=30600,width=320,height=232,bpp=0,state_required=true},
 {index=30,label='battle12-enemy-move',end_frame=30900,width=320,height=232,bpp=0,state_required=true},
 {index=31,label='battle13-player-phase',end_frame=31200,width=320,height=232,bpp=0,state_required=true},
 {index=32,label='battle14-gundam-select',end_frame=31650,width=320,height=232,bpp=0,state_required=true},
 {index=33,label='battle15-cursor',end_frame=31800,width=320,height=232,bpp=0,state_required=true},
 {index=34,label='battle16-gundam-select',end_frame=32100,width=320,height=232,bpp=0,state_required=true},
 {index=35,label='battle17-gundam-status',end_frame=32400,width=320,height=232,bpp=0,state_required=true},
 {index=36,label='battle18-move-range',end_frame=32700,width=320,height=232,bpp=0,state_required=true},
 {index=37,label='battle19-move-east',end_frame=33300,width=320,height=232,bpp=0,state_required=true},
 {index=38,label='battle20-wait-system',end_frame=33600,width=320,height=232,bpp=0,state_required=true},
 {index=39,label='battle21-enemy-phase',end_frame=33900,width=320,height=232,bpp=0,state_required=true},
 {index=40,label='battle22-enemy-move',end_frame=34200,width=320,height=232,bpp=0,state_required=true},
 {index=41,label='battle23-first-attack-prompt',end_frame=34500,width=320,height=232,bpp=0,state_required=true},
 {index=42,label='battle24-start-one-battle',end_frame=34800,width=320,height=240,bpp=0,state_required=false},
 {index=43,label='battle25-animation',end_frame=35100,width=320,height=240,bpp=0,state_required=false},
 {index=44,label='battle26-animation',end_frame=35400,width=320,height=240,bpp=0,state_required=false},
 {index=45,label='battle27-counter-animation',end_frame=35700,width=320,height=240,bpp=0,state_required=false},
 {index=46,label='battle28-counter-animation',end_frame=36000,width=320,height=240,bpp=0,state_required=false},
 {index=47,label='battle29-counter-hit',end_frame=36300,width=320,height=240,bpp=0,state_required=false},
 {index=48,label='battle30-battle-return',end_frame=36600,width=320,height=240,bpp=0,state_required=false},
 {index=49,label='battle31-map-return',end_frame=36900,width=320,height=232,bpp=0,state_required=true},
}
local function copy(v)if type(v)~='table'then return v end;local o={};for k,x in pairs(v)do o[k]=copy(x)end;return o end
function M.selected_ranges()return copy(ranges)end
function M.boundaries()return copy(rows)end
function M.requires_state(row)
 local expected=type(row)=='table' and rows[row.index]
 assert(expected and row.label==expected.label and row.end_frame==expected.end_frame,'state_route_wrong_boundary')
 return expected.state_required
end
function M.evaluate(row,frame,geometry,pixels,reference,selected)
 local out={schema='phase80-state-route-gate-v1',accepted=false,row=row.index,label=row.label,frame=frame,
  stored_bytes_per_pixel=2,visual_equivalence_claim=false,difference_cause='unproven'}
 local function reject(reason)out.reason=reason;return out end
 local r=rows[row.index]
 if not r or row.label~=r.label or row.end_frame~=r.end_frame or frame~=r.end_frame then return reject('state_route_wrong_boundary')end
 out.state_required=r.state_required;out.width=geometry.width;out.height=geometry.height;out.bpp=geometry.bpp
 out.expected_pixel_bytes=r.width*r.height*2
 if geometry.width~=r.width or geometry.height~=r.height or geometry.bpp~=r.bpp then return reject('state_route_geometry_mismatch')end
 if type(pixels)~='string' or type(reference)~='string' or #pixels~=out.expected_pixel_bytes or #reference~=out.expected_pixel_bytes then return reject('state_route_pixel_size_mismatch')end
 out.reference_equal=pixels==reference;out.different_bytes=0;out.different_pixels=0;out.difference_bbox=false
 for i=1,#pixels,2 do
  local a,b=pixels:byte(i,i+1);local c,d=reference:byte(i,i+1)
  if a~=c or b~=d then
   local pixel=(i-1)/2;local x,y=pixel%r.width,math.floor(pixel/r.width)
   out.different_bytes=out.different_bytes+(a~=c and 1 or 0)+(b~=d and 1 or 0)
   out.different_pixels=out.different_pixels+1
   local box=out.difference_bbox
   if not box then out.difference_bbox={x_min=x,y_min=y,x_max=x,y_max=y}
   else box.x_min=math.min(box.x_min,x);box.y_min=math.min(box.y_min,y);box.x_max=math.max(box.x_max,x);box.y_max=math.max(box.y_max,y)end
  end
 end
 if not r.state_required then
  if selected~=nil then return reject('state_route_unexpected_state_selection')end
  out.selected_state_checked=false;out.accepted=true;out.reason='state_route_observation_only';return out
 end
 if type(selected)~='table' then return reject('state_route_state_range_count')end
 local count=0;for key in pairs(selected)do count=count+1;if type(key)~='number' or key%1~=0 or key<1 or key>9 then return reject('state_route_state_range_count')end end
 if count~=9 then return reject('state_route_state_range_count')end
 out.selected_state_checked=true;out.selected_ranges={};out.selected_state_total_bytes=0;out.selected_state_all_equal=true
 for i,r in ipairs(ranges)do
  local got=selected[i]
  if type(got)~='table' or got.name~=r.name or got.address~=r.address or got.bytes~=r.bytes then return reject('state_route_state_range_identity')end
  if type(got.actual)~='string' or type(got.reference)~='string' or #got.actual~=r.bytes or #got.reference~=r.bytes then return reject('state_route_state_size_mismatch')end
  local different=0;for j=1,r.bytes do if got.actual:byte(j)~=got.reference:byte(j)then different=different+1 end end
  out.selected_ranges[i]={name=r.name,address=r.address,bytes=r.bytes,equal=different==0,different_bytes=different}
  out.selected_state_total_bytes=out.selected_state_total_bytes+r.bytes
  if different~=0 then out.selected_state_all_equal=false end
 end
 if not out.selected_state_all_equal then return reject('state_route_selected_state_mismatch')end
 out.accepted=true;out.reason='state_route_state_exact';return out
end
return M
