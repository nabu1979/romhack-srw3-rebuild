-- SPDX-License-Identifier: MIT
-- Fixed finite route/field predicate. Broad buffers and pixels are measured, not accepted as equivalent.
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

local original_spans={{0x800253DC,58},{0x80025096,62},{0x8002B3B9,31},{0x80029FE7,49},{0x800308E0,17},{0x80030627,17},{0x80021458,8},{0x800217DC,4},{0x800217A8,4},{0x80027E6C,8},{0x80028378,4},{0x80028118,4},{0x8002BD58,8},{0x8002CA40,4},{0x8002C99C,4},{0x80032A80,4},{0x80032B4C,28},{0x80032B80,4},{0x80032BC0,4},{0x80032C00,4},{0x80032C2C,4},{0x80032C80,4},{0x80032CAC,4},{0x80032CF4,4},{0x80032F60,3},{0x800332E4,3},{0x80033604,3},{0x800338C0,3},{0x80033A50,3},{0x80033D78,4},{0x80033E5C,6},{0x80050E00,4},{0x80050E08,4},{0x80050E6C,4},{0x80051048,1},{0x800519F0,2},{0x80052AEC,4},{0x80052B6C,4}}
local current_stat={14,90,185,0,16,90,187,0,18,90,189,0,20,90,191,0,12,95,167,0,14,95,169,0,16,95,171,0,17,95,173,0,164,1,94,1,100,100,0,0}
local function integer(v)return type(v)=='number' and v==math.floor(v) and v>=0 and v<2^32 end
function M.stage_fields(index,cfg)
 assert(index==41 or index==49,'semantic_stage_wrong_row')
 assert(type(cfg)=='table' and type(cfg.source_stat_bytes)=='table' and #cfg.source_stat_bytes==40,'semantic_current_table_config')
 local fields={}
 local function add(name,address,bytes,expected,modulo,divisor)
  fields[#fields+1]={name=name,address=address,bytes=bytes,expected=expected,modulo=modulo,divisor=divisor}
 end
 assert(type(cfg.selected_table_spans)=='table' and #cfg.selected_table_spans==38,'semantic_original_table_config')
 for i,span in ipairs(original_spans)do
  local given=cfg.selected_table_spans[i]
  assert(type(given)=='table' and given.address==span[1] and type(given.expected)=='table' and #given.expected==span[2],'semantic_original_table_identity')
  for j=1,span[2]do local v=given.expected[j];assert(integer(v) and v<256,'semantic_original_table_byte');add(string.format('original_source_%08X',span[1]+j-1),span[1]+j-1,1,v)end
 end
 for i,v in ipairs(current_stat)do
  assert(cfg.source_stat_bytes[i]==v,'semantic_current_table_manifest')
  add(string.format('current_source_%08X',0x8015DC80+i-1),0x8015DC80+i-1,1,cfg.source_stat_bytes[i])
 end
 if index==41 then
  for _,v in ipairs({{0x8013BD28,0x8019A218},{0x8013BD34,0x8019AC28},{0x8013BD38,0x8019A6B8},{0x8013BD3C,0x8019B9C0}})do add('ready_live_base',v[1],4,v[2])end
  local actors={
   {name='enemy',unit=0x8019A5F8,robot=0x8019AEBC,pilot=0x8019A7C0,row=22,rid=224,pid=322,level=4,unitword=0x2B161303,flags=8,hp=800,en=91},
   {name='gm',unit=0x8019A288,robot=0x8019AD36,pilot=0x8019A724,row=9,rid=211,pid=170,level=2,unitword=0x0F091403,flags=1,hp=900,en=80}}
  for _,a in ipairs(actors)do
   local function f(n,addr,bytes,value,mod,div)add('ready_'..a.name..'_'..n,addr,bytes,value,mod,div)end
   f('unit',a.unit,4,a.unitword);f('unit_flag_lowbit',a.unit+4,4,0,2);f('status',a.unit+8,4,65535)
   f('robot_id',a.robot,2,a.rid);f('variant',a.robot+2,2,a.flags);f('other_upgrades',a.robot+4,2,0);f('dex_lowbit',a.robot+6,1,0,2)
   f('pilot_relation',a.robot+16,2,0xFF00+a.row);f('parts1',a.robot+18,2,0);f('parts2',a.robot+20,2,0)
   f('pilot_id_level',a.pilot,4,a.pid+a.level*65536,0x1000000);f('morale',a.pilot+9,1,100)
   f('hp',a.robot+22,2,a.hp);f('en',a.robot+24,2,a.en)
  end
  add('ready_enemy_weapon_upgrade',0x8019AEC3,1,3,16);add('ready_gm_weapon_upgrade',0x8019AD3E,1,0,nil,16)
  add('ready_gm_ammo',0x8019BB49,1,8);add('ready_space',0x80150391,1,9,16);add('ready_tiles',0x80150CF0,4,0x8016A618)
  add('ready_enemy_tile',0x8016AADB,1,24);add('ready_gm_tile',0x8016AB1B,1,24)
  add('ready_selected_enemy',0x8013BFFC,1,62);add('ready_selected_gm',0x8013BFFD,1,7)
  add('ready_enemy_action',0x8013C0AC,1,1);add('ready_gm_action',0x8013C0AD,1,2)
 else
  -- No precommit morale/selection/raw-profile checks here. Saved terminal values differ.
  for _,v in ipairs({{'gm_hp',0x8019AD4C,2,575},{'enemy_hp',0x8019AED2,2,443},{'gm_en',0x8019AD4E,2,80},{'enemy_en',0x8019AED4,2,91},{'gm_ammo',0x8019BB49,1,7},{'queue',0x80157428,2,0}})do add('terminal_'..v[1],v[2],v[3],v[4])end
 end
 for side,p in ipairs({0x8013C110,0x8013C108})do
  add('stage_result_flags'..side,p,2,index==41 and 0 or (side==1 and 3 or 2))
  add('stage_result_damage'..side,p+2,2,index==41 and 0 or (side==1 and 325 or 357))
  add('stage_result_remaining'..side,p+4,2,0)
 end
 for i,p in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278})do
  add('stage_descriptor_pointer'..i,0x80052818+4*(i-1),4,p)
  add('stage_descriptor_en'..i,p+0x16,2,0);add('stage_descriptor_extra_en'..i,p+0x1A,1,0)
  add('stage_display_hp'..i,p+0x0E,2,index==41 and 0 or ({443,0,575,0})[i])
  add('stage_display_max_hp'..i,p+0x10,2,index==41 and 0 or ({800,0,900,0})[i])
 end
 return fields
end
function M.evaluate_stage(index,read,cfg)
 local out={row=index,stage=index==41 and 'prebattle_readiness' or 'terminal_map',accepted=false,fields={}}
 local ok,why=pcall(function()
  assert(type(read)=='function','semantic_stage_reader_missing')
  local fields=M.stage_fields(index,cfg);out.field_count=#fields;out.all_equal=true
  for i,f in ipairs(fields)do
   local raw=read(f.address,f.bytes);assert(integer(raw) and raw<2^(8*f.bytes),'semantic_stage_invalid_read')
   local actual=raw;if f.modulo then actual=actual%f.modulo end;if f.divisor then actual=math.floor(actual/f.divisor)end
   local got=copy(f);got.raw=raw;got.actual=actual;got.equal=actual==f.expected;out.fields[i]=got
   if not got.equal then out.all_equal=false end
  end
  out.accepted=out.all_equal;out.reason=out.all_equal and 'semantic_stage_exact' or 'semantic_stage_field_mismatch'
 end)
 if not ok then out.reason='semantic_stage_invalid';out.error=tostring(why)end
 return out
end
function M.evaluate(row,frame,geometry,pixels,reference,selected,read,cfg)
 local out={schema='phase81-semantic-route-gate-v1',accepted=false,row=row.index,label=row.label,frame=frame,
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
 if type(selected)~='table' then return reject('state_route_state_range_count')end
 local count=0;for key in pairs(selected)do count=count+1;if type(key)~='number' or key%1~=0 or key<1 or key>9 then return reject('state_route_state_range_count')end end
 if count~=9 then return reject('state_route_state_range_count')end
 out.selected_state_checked=true;out.selected_ranges={};out.selected_state_total_bytes=0;out.selected_state_all_equal=true;out.hard_state_all_equal=true;out.hard_state_total_bytes=0;out.hard_range_count=0
 for i,r in ipairs(ranges)do
  local got=selected[i]
  if type(got)~='table' or got.name~=r.name or got.address~=r.address or got.bytes~=r.bytes then return reject('state_route_state_range_identity')end
  if type(got.actual)~='string' or type(got.reference)~='string' or #got.actual~=r.bytes or #got.reference~=r.bytes then return reject('state_route_state_size_mismatch')end
  local different=0;local spans={};local last
  for j=1,r.bytes do
   if got.actual:byte(j)~=got.reference:byte(j)then
    different=different+1;local address=r.address+j-1
    if last and last.last+1==address then last.last=address;last.bytes=last.bytes+1 else last={first=address,last=address,bytes=1};spans[#spans+1]=last end
   end
  end
  local hard=out.state_required and r.name~='main_pool' and r.name~='save_input' and r.name~='save_output'
  if hard then out.hard_range_count=out.hard_range_count+1;out.hard_state_total_bytes=out.hard_state_total_bytes+r.bytes;if different~=0 then out.hard_state_all_equal=false end end
  out.selected_ranges[i]={name=r.name,address=r.address,bytes=r.bytes,equal=different==0,different_bytes=different,difference_spans=spans,hard_required=hard}
  out.selected_state_total_bytes=out.selected_state_total_bytes+r.bytes
  if different~=0 then out.selected_state_all_equal=false end
 end
 if row.index==41 or row.index==49 then out.stage_fields=M.evaluate_stage(row.index,read,cfg)end
 if not out.hard_state_all_equal then return reject('state_route_narrow_state_mismatch')end
 if out.stage_fields and not out.stage_fields.accepted then return reject(out.stage_fields.reason)end
 out.accepted=true;out.reason=out.state_required and 'state_route_narrow_and_stage_exact' or 'state_route_observation_only';return out
end
return M
