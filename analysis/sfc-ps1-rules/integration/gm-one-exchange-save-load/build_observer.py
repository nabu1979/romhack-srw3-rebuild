#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Minimal source transformation of the frozen Phase66 read-only observer.
The derivative is private. No guest image or runtime data is changed.
"""
import hashlib,json
from pathlib import Path
import argparse
def require(ok,reason):
 if not ok:raise ValueError(reason)
HERE=Path(__file__).resolve().parent
source=HERE.parent/'phase66-gm-native-diagnostic/native_observer.lua'
s=source.read_text();before=hashlib.sha256(source.read_bytes()).hexdigest()
require(before=='e2abc3bcd6796c9a68ca712234ad7b34c59688e823eadf699dfe41b9fac029ab','Frozen Phase66 observer mismatch')
def section(a,b,new):
 global s
 require(s.count(a)==1 and s.count(b)==1,'Unique section anchors required')
 left=s.index(a);right=s.index(b,left);s=s[:left]+new+s[right:]
def replace(a,b):
 global s
 require(s.count(a)==1,'Unique replacement anchor required: '+a);s=s.replace(a,b)
section('  local actors={','  local function result_flags', '''  local rows=assert(cfg.initial_resources,'initial resource rows required')
  local function raw_profile()
    for _,p in ipairs({{0x8013BD28,0x8019A218},{0x8013BD34,0x8019AC28},{0x8013BD3C,0x8019B9C0}})do eq(read(p[1],4),p[2],'live_base')end
    for key,x in pairs(rows)do
      local unit=tonumber(key);eq(read(0x8019A218+16*unit+2,1),x.raw_index,'fixed_raw_row')
      local a=0x8019AC28+30*x.raw_index;eq(read(a,2),x.robot_id,'fixed_robot_id');eq(read(a+22,2),x.hp,'hp_before_commit');eq(read(a+24,2),x.en,'en_before_commit')
    end
    eq(read(0x8019BB49,1),7,'gm_ammo_before_commit')
  end
''')
section('  local function side_info','  local function check_tail_inputs', '''  local function side_info(side)
    if side==0 then return {side=0,attacker=63,defender=7,slot=1,result=0x8013C110}end
    return {side=1,attacker=7,defender=63,slot=2,result=0x8013C108}
  end
  local function prepared(c,r)
    local sp=c.inner_sp;eq(r.sp,sp,'callee_sp');eq(r.s8,c.attacker,'prepared_attacker');eq(r.s5,c.defender,'prepared_defender');eq(r.s4,c.slot,'prepared_slot')
    eq(r.s3,sp+0x10+20*c.slot,'prepared_weapon_pointer');eq(read(sp+0x404,4),0x80095284,'saved_actual_ra');eq(read(sp+0x3EC,4),c.result,'saved_result_pointer')
    eq(read(sp+0x3D8,1),0,'prediction_half');eq(read(sp+0x5D0,1),255,'linked_target')
    local wf=read(r.s3+0x32,2);local selector=bit(wf,0x100)
    local inputs={weapon_power=read(r.s3+0x30,2),weapon_percent=r.s0,pilot_attack=read(sp+0x37E+selector,1),attack_morale=read(sp+0x379,1),attack_percent=read(sp+0x3D0,1),armor=read(sp+0x1DE,2),defense_morale=read(sp+0x3A9,1),defense_percent=read(sp+0x3D1,1),tile_percent=r.s7}
    local core=M.original_core(inputs);c.expected_core=core;c.expected=math.min(65000,math.max(10,core))
    local df,wt=read(sp+0x364,4),read(r.s3+0x3E,1)
    require_(not(bit(wf,0x200)==1 and bit(df,0x20)==1),'unsupported_absorption');require_(not(wt>=2 and bit(df,0x80)==1),'unsupported_zero_tail')
    c.prepared={weapon_flags=wf,weapon_type=wt,defense_flags=df,defender_hp=read(sp+0x1D6,2),defender_max_hp=read(sp+0x1DA,2)}
    eq(c.prepared.defender_hp,rows[tostring(c.defender)].hp,'prepared_defender_hp')
    c.inputs=inputs;local af=read(0x8019A218+c.attacker*16+8,4)
    require_(bit(af,0x400000)==0,'unsupported_mercy');require_(c.flags<8,'unsupported_result_mode')
    local d=c.expected;if bit(af,0x8000000)==1 then d=d*3 elseif bit(af,0x20000)==1 then d=d*2 end
    c.stage_expected={d};if bit(c.flags,4)==1 then d=floor(d*15/10)end
    c.stage_expected[2]=d;c.stage_expected[3]=d;c.stage_expected[4]=d;c.stage_expected[5]=d;c.stage_expected[6]=d
    c.final_amount=math.min(d,c.prepared.defender_hp);c.final_flags=c.flags
    if d>=c.prepared.defender_hp then c.final_flags=c.final_flags+8 end
  end
''')
replace('  hook(internal.entry,\'entry\',function(r)\n', '''  hook(internal.entry,'entry',function(r)
    if r.ra==0x80095284 then
      require_(not(r.a0==62 and r.a1==7 and r.a2==1)and not(r.a0==7 and r.a1==62 and r.a2==2),'fixed_diagnostic_reentry_outside_scope')
    end
''')
replace("require_(state.actual_count<2,'third_actual_call');local s=side_info(state.actual_count);for k,v in pairs(s) do c[k]=v end", "require_(state.actual_count<2,'third_actual_call');local side=r.s3==0x8013C110 and 0 or r.s3==0x8013C108 and 1 or nil;require_(side~=nil,'unknown_actual_result_pointer');local s=side_info(side);for k,v in pairs(s)do c[k]=v end;state.side_seen=state.side_seen or {};require_(not state.side_seen[tostring(side)],'duplicate_actual_side');state.side_seen[tostring(side)]=true;c.flags=read(c.result,2)")
section("  hook(internal.sfc,'sfc'", "  hook(internal.fallback,'fallback'", "  hook(internal.sfc,'sfc',function()error('sfc_diagnostic_reentry_outside_scope',0)end)\n")
replace("require_(c.guard_seen and not c.actual and not c.sfc_seen and not c.fallback_seen,'unexpected_fallback_path')", "require_(c.guard_seen and not c.sfc_seen and not c.fallback_seen,'unexpected_fallback_path')")
replace("eq(r.s1,c.expected,'sfc_computed_core')", "eq(r.s1,c.expected_core,'original_core_oracle_mismatch')")
replace("local c=outer();eq(c.stage,stage-1,'outer_stage_order');outer_state(c,r)", "local c=outer();eq(c.stage,stage-1,'outer_stage_order');c.expected=c.stage_expected[stage];outer_state(c,r)")
replace("local c=outer();eq(c.stage,6,'incomplete_outer_resolution');require_(not c.pre_store_seen,'duplicate_result_producer');outer_state(c,r)", "local c=outer();eq(c.stage,6,'incomplete_outer_resolution');require_(not c.pre_store_seen,'duplicate_result_producer');c.expected=c.final_amount;c.flags=c.final_flags;outer_state(c,r)")
replace("eq(state.completed_count,c.side,'result_direction_order');state.completed_count=state.completed_count+1;state.outer=nil", "state.results=state.results or {};require_(not state.results[tostring(c.side)],'duplicate_result_side');state.results[tostring(c.side)]={amount=c.expected,flags=c.flags,attacker=c.attacker,defender=c.defender,core=c.expected_core,inputs=c.inputs};state.completed_count=state.completed_count+1;state.outer=nil")
section("  hook(0x800957A8,'pre_original_commit'", "  listeners[#listeners+1]=PCSX.Events.createEventListener", '''  hook(0x800957A8,'pre_original_commit',function()
    verify_code();require_(state.current==nil and state.outer==nil,'pending_calculation_at_commit')
    require_(state.actual_count>=1 and state.actual_count<=2,'actual_call_bound');eq(state.sfc_count,0,'unexpected_sfc');eq(state.completed_count,state.actual_count,'incomplete_result_count');eq(state.commit_count,0,'second_original_commit')
    for side=0,1 do
      local c=side_info(side);local done=state.results and state.results[tostring(side)]
      if done then eq(read(c.result,2),done.flags,'result_flags_before_commit');eq(read(c.result+2,2),done.amount,'result_damage_before_commit')
      else eq(read(c.result+2,2),0,'unobserved_side_nonzero_result')end
      eq(read(c.result+4,2),0,'display_result_not_consumed')
    end
    raw_profile();descriptors();state.commit_count=1;state.resource_stores={}
    announce('native_original_commit_accepted',{initial_rows=rows,results=state.results})
  end)
  local function store(label,pc,reg,offset,width)
    hook(pc,label,function(r)
      eq(state.commit_count,1,'resource_store_without_commit');local address=r[reg]+offset;local key=label..':'..address
      require_(not state.resource_stores[key],'duplicate_resource_writer');local before=read(address,width);local value=r.v0%2^(width*8)
      local expected=nil
      if label=='ammo' then require_(before>0,'zero_ammo_decrement');expected=before-1
      elseif label=='helper_en' then error('unexpected_helper_en_store',0)
      else
        for _,unit in ipairs({7,63})do local row=rows[tostring(unit)];local raw=0x8019AC28+30*row.raw_index
          if address==raw+offset then
            if label=='hp' then local side=unit==7 and 0 or 1;local d=state.results and state.results[tostring(side)];expected=math.max(0,row.hp-(d and d.amount or 0))
            else expected=row.en end
          end
        end
      end
      require_(expected~=nil,'resource_target_outside_exchange');eq(value,expected,'unexpected_resource_value');state.resource_stores[key]={before=before,expected=expected,width=width}
      announce('bounded_resource_writer',{label=label,address=address,before=before,expected=expected})
    end)
  end
  store('hp',0x80095A64,'v1',22,2);store('primary_en',0x80095C0C,'a0',24,2);store('secondary_en',0x80095C4C,'v1',24,2);store('ammo',0x8007A068,'v1',0,1);store('helper_en',0x8007A0A8,'v1',24,2)
''')
needle='function M.install(cfg,emit,stop)'
oracle='''function M.original_core(i)
  local function divmul(a,b)require_(integer(a)and integer(b)and a>=0 and b>=0 and a*b<2147483648,'core_product_out_of_bound');return floor(a*b/100)end
  local a=i.weapon_power
  for _,k in ipairs({'weapon_percent','pilot_attack','attack_morale','attack_percent'})do a=divmul(a,i[k])end
  local d=divmul(divmul(i.armor,i.defense_morale),i.defense_percent)
  local delta=a-d;local v=divmul(math.abs(delta),i.tile_percent);return delta<0 and 0 or v
end
'''
replace(needle,oracle+'\n'+needle)
p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args();target=args.output_dir
require(not target.exists(),'Fresh observer build directory required');target.mkdir()
out=target/'native_observer.lua';out.write_text(s)
(target/'observer-build.json').write_text(json.dumps({'base_source_sha256':before,'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'generated_bytes':len(out.read_bytes()),'guest_modification':False},indent=2)+'\n')
print('read-only derivative built',len(out.read_bytes()))
