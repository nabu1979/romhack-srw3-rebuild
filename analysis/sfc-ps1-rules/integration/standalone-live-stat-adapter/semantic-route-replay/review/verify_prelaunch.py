#!/usr/bin/env python3
"""Finite host-only independent review. No emulator, guest code, or external writes.
Writes only its own reports; reads immutable saved evidence and frozen self-authored Lua.
"""
import collections, ctypes, ctypes.util, hashlib, json, pathlib, sys
OUT=pathlib.Path(__file__).resolve().parent
ROOT=OUT.parents[1]; PRIVATE=ROOT/'private'; HERE=PRIVATE/'phase81-semantic-route-gate'; RUN=HERE/'prepared-01'
FREEZE='8c61675ca288588c75c3010a43d78254f1d7078c0b6cbf61c485feaebe041a92'
CURRENT=bytes.fromhex('0e5ab900105abb00125abd00145abf000c5fa7000e5fa900105fab00115fad00a4015e0164640000')
RANGES=[('pointer_unit',0x8013BD28,4),('pointer_state',0x8013BD3C,4),('pointer_scenario',0x8013BD40,4),('main_pool',0x8019141C,191460),('save_input',0x801C0000,7808),('save_output',0x801C6000,7808),('result_side0_d4',0x8013C114,2),('result_side1_d4',0x8013C10C,2),('result_special',0x80157428,4)]
checks={}
def need(ok,name):
 checks[name]=bool(ok)
 if not ok:raise ValueError(name)
def sha(p):
 with pathlib.Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text())
def arr(v):return [v[str(i)] for i in range(1,len(v)+1)] if isinstance(v,dict) else v
LUA_JSON=r'''
local function json(v)
 if type(v)=='table' then local r={};for k,x in pairs(v) do r[#r+1]=json(tostring(k))..':'..json(x) end;table.sort(r);return '{'..table.concat(r,',')..'}' end
 if type(v)=='string' then return '"'..v:gsub('[%z\1-\31\\"]',function(c)return string.format('\\u%04x',c:byte())end)..'"' end
 if type(v)=='number' then return string.format('%.0f',v) end
 if type(v)=='boolean' then return tostring(v) end;return 'null'
end
'''
def lua(s):
 lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'));lib.luaL_newstate.restype=ctypes.c_void_p
 lib.luaL_openlibs.argtypes=[ctypes.c_void_p];lib.luaL_loadstring.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
 lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p]
 lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p;lib.lua_close.argtypes=[ctypes.c_void_p]
 L=lib.luaL_newstate()
 try:
  lib.luaL_openlibs(L);rc=lib.luaL_loadstring(L,(LUA_JSON+s).encode())
  if not rc:rc=lib.lua_pcallk(L,0,1,0,0,None)
  value=lib.lua_tolstring(L,-1,None).decode();need(rc==0,'lua_host_evaluation');return json.loads(value)
 finally:lib.lua_close(L)
def predicted_fields(index,spans):
 fields=[]
 def add(a,n,e,m=None,d=None):fields.append((a,n,e,m,d))
 for s in spans:
  for i,b in enumerate(arr(s['expected'])):add(s['address']+i,1,b)
 for i,b in enumerate(CURRENT):add(0x8015DC80+i,1,b)
 if index==41:
  for a,e in [(0x8013BD28,0x8019A218),(0x8013BD34,0x8019AC28),(0x8013BD38,0x8019A6B8),(0x8013BD3C,0x8019B9C0)]:add(a,4,e)
  for u,r,p,row,rid,pid,level,word,flags,hp,en in [(0x8019A5F8,0x8019AEBC,0x8019A7C0,22,224,322,4,0x2B161303,8,800,91),(0x8019A288,0x8019AD36,0x8019A724,9,211,170,2,0x0F091403,1,900,80)]:
   for a,n,e,m in [(u,4,word,None),(u+4,4,0,2),(u+8,4,65535,None),(r,2,rid,None),(r+2,2,flags,None),(r+4,2,0,None),(r+6,1,0,2),(r+16,2,0xFF00+row,None),(r+18,2,0,None),(r+20,2,0,None),(p,4,pid+level*65536,0x1000000),(p+9,1,100,None),(r+22,2,hp,None),(r+24,2,en,None)]:add(a,n,e,m)
  add(0x8019AEC3,1,3,16);add(0x8019AD3E,1,0,None,16)
  for a,n,e,m in [(0x8019BB49,1,8,None),(0x80150391,1,9,16),(0x80150CF0,4,0x8016A618,None),(0x8016AADB,1,24,None),(0x8016AB1B,1,24,None),(0x8013BFFC,1,62,None),(0x8013BFFD,1,7,None),(0x8013C0AC,1,1,None),(0x8013C0AD,1,2,None)]:add(a,n,e,m)
 else:
  for a,n,e in [(0x8019AD4C,2,575),(0x8019AED2,2,443),(0x8019AD4E,2,80),(0x8019AED4,2,91),(0x8019BB49,1,7),(0x80157428,2,0)]:add(a,n,e)
 for p,flag,dmg in [(0x8013C110,3,325),(0x8013C108,2,357)]:
  add(p,2,0 if index==41 else flag);add(p+2,2,0 if index==41 else dmg);add(p+4,2,0)
 for i,p in enumerate([0x8015A428,0x801557C0,0x8015D948,0x80156278]):
  add(0x80052818+4*i,4,p);add(p+0x16,2,0);add(p+0x1A,1,0)
  add(p+0x0E,2,0 if index==41 else [443,0,575,0][i]);add(p+0x10,2,0 if index==41 else [800,0,900,0][i])
 return fields
def compare(a,b,address):
 spans=[]
 for i,(x,y) in enumerate(zip(a,b)):
  if x==y:continue
  at=address+i
  if spans and spans[-1]['last']+1==at:spans[-1]['last']=at;spans[-1]['bytes']+=1
  else:spans.append({'first':at,'last':at,'bytes':1})
 return spans
def main():
 need(sha(RUN/'freeze.json')==FREEZE,'exact_prepared_freeze');freeze=read(RUN/'freeze.json')
 for p,want in freeze['protected_sha256'].items():need(sha(p)==want,'protected:'+p)
 need(len(freeze['protected_sha256'])==2235,'protected_count')
 for n in ['native_observer.lua','resource_observer.lua']:
  need((HERE/n).read_bytes()==(PRIVATE/'phase80-state-route-gate'/n).read_bytes()==(PRIVATE/'phase76-continuous-battle'/n).read_bytes(),'unchanged:'+n)
 policy=read(HERE/'state-route-policy.json');design=read(PRIVATE/'phase81-field-design/combat-field-evidence.json')
 need(policy['selected_ranges']==[dict(name=n,address=a,bytes=z) for n,a,z in RANGES],'all_nine_ranges')
 need([r['index'] for r in policy['rows'] if r['state_required']]==list(range(1,42))+[49],'42_narrow_boundaries')
 need(policy['hard_state_total_bytes']==20 and policy['all_row_range_observations'],'hard_scope')
 for r in policy['rows']:
  need(len(r['selected_ranges'])==9,'nine_references:'+str(r['index']))
  for s in r['selected_ranges']:
   original=pathlib.Path(s['source_path']).read_bytes();data=pathlib.Path(s['path']).read_bytes()
   need(data==original[s['source_offset']:s['source_offset']+s['bytes']] and len(data)==s['bytes'],'reference_provenance:'+str(r['index'])+':'+s['name'])
 base='local cfg=dofile('+json.dumps(str(RUN/'config.lua'))+')\nlocal gate=dofile('+json.dumps(str(HERE/'state_route_gate.lua'))+')\n'
 got=lua(base+'return json({native=cfg.native, fields41=gate.stage_fields(41,cfg.native),fields49=gate.stage_fields(49,cfg.native)})')
 native=got['native'];spans=arr(native['selected_table_spans']);need(len(spans)==38,'38_original_spans')
 for s,d in zip(spans,design['selected_original_spans']):
  b=bytes(arr(s['expected']));need(s['address']==int(d['address'],16) and len(b)==d['bytes'] and hashlib.sha256(b).hexdigest()==d['expected_sha256'],'original_span:'+d['address'])
 need(sum(len(s['expected']) for s in spans)==390,'390_original_bytes')
 need(bytes(arr(native['source_stat_bytes']))==CURRENT,'current40_config')
 owner=read(PRIVATE/'phase78-owner-observer/owner_manifest.json');ownerbytes=bytes(owner['owner_expected'])
 need(len(ownerbytes)==owner['owner_bytes']==832 and ownerbytes[0x8015DC80-owner['owner_start']:0x8015DCA8-owner['owner_start']]==CURRENT,'current40_in_full_owner832')
 stage=[]
 for index,label in [(41,'battle23-first-attack-prompt'),(49,'battle31-map-return')]:
  actual=arr(got['fields'+str(index)]);expected=predicted_fields(index,spans)
  need([(f['address'],f['bytes'],f['expected'],f.get('modulo'),f.get('divisor')) for f in actual]==expected,'independent_stage_definition:'+str(index))
  ramfile=PRIVATE/'phase66-gm-native-diagnostic/run-01'/label/'final.ram';ram=ramfile.read_bytes()
  matched=0;current_mismatch=0
  for a,n,e,m,d in expected:
   raw=int.from_bytes(ram[a-0x80000000:a-0x80000000+n],'little');value=raw%m if m else raw;value=value//d if d else value
   if 0x8015DC80<=a<0x8015DCA8:current_mismatch+=int(value!=e)
   else:need(value==e,'saved_field:'+str(index)+':'+hex(a));matched+=1
  need(current_mismatch>0,'old_current_table_distinguished:'+str(index))
  source=base+'local f=assert(io.open('+json.dumps(str(ramfile)) + ',"rb"));local ram=f:read("*a");f:close()\n'+r'''
local function rd(a,n,current)
 local v=0;for i=0,n-1 do local p=a+i;local b=ram:byte(p-0x80000000+1);if current and p>=0x8015DC80 and p<0x8015DCA8 then b=cfg.native.source_stat_bytes[p-0x8015DC80+1] end;v=v+b*256^i end;return v
end
'''+f'return json({{saved=gate.evaluate_stage({index},function(a,n)return rd(a,n,false)end,cfg.native),current_fixture=gate.evaluate_stage({index},function(a,n)return rd(a,n,true)end,cfg.native)}})'
  result=lua(source);need(result['current_fixture']['accepted'] is True and result['saved']['accepted'] is False,'host_stage_current_vs_old:'+str(index))
  failures=[f for f in arr(result['saved']['fields']) if not f['equal']]
  need(len(failures)==current_mismatch and all(0x8015DC80<=f['address']<0x8015DCA8 for f in failures),'only_current_table_old_mismatch:'+str(index))
  stage.append(dict(row=index,field_count=len(expected),saved_established_fields=matched,current_manifest_fields=40,old_table_mismatches=current_mismatch,source_sha256=sha(ramfile)))
 offline=read(HERE/'offline-replay-normal.json');need(offline==read(HERE/'offline-replay-optimized.json'),'offline_normal_optimized_equal')
 old=[]
 for name,index,folder,use_ranges in [('phase78-row5',5,'phase78-continuous-battle/prepared-02',False),('phase79-row5',5,'phase79-bounded-pixel-gate/prepared-01',True),('phase79-row6',6,'phase79-bounded-pixel-gate/prepared-01',False),('phase80-row4',4,'phase80-state-route-gate/prepared-01',True)]:
  r=policy['rows'][index-1];run=PRIVATE/folder;label=r['label'];pixels=(run/(label+'.pixels')).read_bytes();ref=pathlib.Path(r['reference_pixels']).read_bytes();receipt=offline['results'][name]
  positions=[i//2 for i in range(0,len(pixels),2) if pixels[i:i+2]!=ref[i:i+2]];different=sum(a!=b for a,b in zip(pixels,ref));bbox={k:fn(vals) for k,fn,vals in [('x_min',min,[p%320 for p in positions]),('x_max',max,[p%320 for p in positions]),('y_min',min,[p//320 for p in positions]),('y_max',max,[p//320 for p in positions])]} if positions else False
  need((receipt['reference_equal'],receipt['different_bytes'],receipt['different_pixels'],receipt['difference_bbox'])==(pixels==ref,different,len(positions),bbox),'offline_pixels:'+name)
  selected=[]
  for j,(n,a,z) in enumerate(RANGES,1):
   b=pathlib.Path(r['selected_ranges'][j-1]['path']).read_bytes();data=(run/(label+'-'+n+'.range')).read_bytes() if use_ranges else (run/'stop.ram').read_bytes()[a-0x80000000:a-0x80000000+z]
   intervals=compare(data,b,a);diff=sum(s['bytes'] for s in intervals);hard=n not in ['main_pool','save_input','save_output']
   want=dict(name=n,address=a,bytes=z,equal=data==b,different_bytes=diff,hard_required=hard,difference_spans={str(i):s for i,s in enumerate(intervals,1)})
   need(receipt['selected_ranges'][str(j)]==want,'offline_range:'+name+':'+n);selected.append(want)
  need(receipt['accepted'] and receipt['hard_state_all_equal'] and receipt['hard_state_total_bytes']==20 and receipt['hard_range_count']==6,'offline_narrow_accept:'+name)
  need(receipt['selected_state_all_equal']==all(s['equal'] for s in selected),'offline_broad_truthful:'+name)
  old.append(dict(case=name,different_pixels=len(positions),different_bytes=different,range_differences={s['name']:s['different_bytes'] for s in selected if not s['equal']}))
 need([(e['different_pixels'],e['different_bytes']) for e in old]==[(264,500),(264,500),(280,557),(0,0)],'four_prior_image_counts')
 need(old[-1]['range_differences']=={'main_pool':60},'phase80_unclassified_broad60_retained')
 for p,want in offline['input_sha256'].items():need(sha(p)==want,'offline_input:'+p)
 need(not (RUN/'launch-started.json').exists(),'reviewer_prelaunch_only')
 report=dict(schema='phase81-independent-prelaunch-v1',status='STATIC_PROVENANCE_PASS_HOST_SUITE_PENDING',freeze_sha256=FREEZE,checks_passed=sum(checks.values()),checks_total=len(checks),protected_count=len(freeze['protected_sha256']),stage_provenance=stage,old_capture_checks=old,reviewer_launched_game=False,reviewer_guest_writes=False,scope='Exact approved field predicates only; saved old current-source bytes are separately distinguished. Broad differences remain observed and unclassified. No new one-battle success.')
 suffix='optimized' if sys.flags.optimize else 'normal';(OUT/('prelaunch-'+suffix+'.json')).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
