-- SPDX-License-Identifier: MIT
-- Fixed host-only observation predicate. No configurable crop or learned tolerance.
local M={}
local ranges={
 {name='pointer_unit',address=0x8013BD28,bytes=4},
 {name='pointer_state',address=0x8013BD3C,bytes=4},
 {name='pointer_scenario',address=0x8013BD40,bytes=4},
 {name='main_pool',address=0x8019141C,bytes=0x2EBE4},
 {name='save_input',address=0x801C0000,bytes=0x1E80},
 {name='save_output',address=0x801C6000,bytes=0x1E80},
 {name='result_side0_d4',address=0x8013C114,bytes=2},
 {name='result_side1_d4',address=0x8013C10C,bytes=2},
 {name='result_special',address=0x80157428,bytes=4},
}
function M.selected_ranges()
 local out={};for i,r in ipairs(ranges)do out[i]={name=r.name,address=r.address,bytes=r.bytes}end;return out
end
function M.evaluate(row,frame,geometry,pixels,reference,selected)
 local out={schema='phase79-bounded-pixel-gate-v1',accepted=false,row=row.index,label=row.label,frame=frame,
  fixed_inclusive_box={x_min=240,y_min=0,x_max=273,y_max=21},width=geometry.width,height=geometry.height,bpp=geometry.bpp,
  stored_bytes_per_pixel=2,expected_pixel_bytes=148480,
  inference='A sprite animation-phase difference is consistent with prior observations; causation is unproven.'}
 local function reject(reason)out.reason=reason;return out end
 if row.index~=5 or row.label~='05-map-arrival' or row.end_frame~=13800 or frame~=13800 then return reject('bounded_gate_wrong_boundary')end
 if geometry.width~=320 or geometry.height~=232 or geometry.bpp~=0 then return reject('bounded_gate_geometry_mismatch')end
 if type(pixels)~='string' or type(reference)~='string' or #pixels~=148480 or #reference~=148480 then return reject('bounded_gate_pixel_size_mismatch')end
 out.reference_equal=pixels==reference;out.different_bytes=0;out.different_pixels=0
 out.inside_different_bytes=0;out.inside_different_pixels=0;out.outside_different_bytes=0;out.outside_different_pixels=0
 out.inside_differences={}
 for i=1,148480,2 do
  local a,b=pixels:byte(i,i+1);local c,d=reference:byte(i,i+1)
  if a~=c or b~=d then
   local pixel=(i-1)/2;local x,y=pixel%320,math.floor(pixel/320)
   local n=(a~=c and 1 or 0)+(b~=d and 1 or 0)
   out.different_bytes=out.different_bytes+n;out.different_pixels=out.different_pixels+1
   if x>=240 and x<=273 and y>=0 and y<=21 then
    out.inside_different_bytes=out.inside_different_bytes+n;out.inside_different_pixels=out.inside_different_pixels+1
    out.inside_differences[#out.inside_differences+1]={x=x,y=y,reference_u16=c+d*256,actual_u16=a+b*256,different_bytes=n}
   else
    out.outside_different_bytes=out.outside_different_bytes+n;out.outside_different_pixels=out.outside_different_pixels+1
    if not out.first_outside_difference then out.first_outside_difference={x=x,y=y,reference_u16=c+d*256,actual_u16=a+b*256}end
   end
  end
 end
 out.outside_box_byte_identical=out.outside_different_bytes==0
 if type(selected)~='table' or #selected~=9 then return reject('bounded_gate_state_range_count')end
 out.selected_ranges={};out.selected_state_total_bytes=0;out.selected_state_all_equal=true
 for i,r in ipairs(ranges)do
  local got=selected[i]
  if type(got)~='table' or got.name~=r.name or got.address~=r.address or got.bytes~=r.bytes then return reject('bounded_gate_state_range_identity')end
  if type(got.actual)~='string' or type(got.reference)~='string' or #got.actual~=r.bytes or #got.reference~=r.bytes then return reject('bounded_gate_state_size_mismatch')end
  local different=0;for j=1,r.bytes do if got.actual:byte(j)~=got.reference:byte(j)then different=different+1 end end
  out.selected_ranges[i]={name=r.name,address=r.address,bytes=r.bytes,equal=different==0,different_bytes=different}
  out.selected_state_total_bytes=out.selected_state_total_bytes+r.bytes
  if different~=0 then out.selected_state_all_equal=false end
 end
 if not out.outside_box_byte_identical then return reject('bounded_gate_outside_pixel_mismatch')end
 if not out.selected_state_all_equal then return reject('bounded_gate_selected_state_mismatch')end
 out.accepted=true;out.reason='bounded_gate_pass';return out
end
return M
