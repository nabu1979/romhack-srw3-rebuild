#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Replay only immutable stopped evidence through the actual Lua predicate, then independently reconcile its measurements. No emulator import or launch."""
import argparse,ctypes,ctypes.util,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;PRIVATE=HERE.parent
spec=importlib.util.spec_from_file_location('phase81_runner',HERE/'run_continuous.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def need(ok,why):
 if not ok:raise ValueError(why)
def run_lua_json(source):
 lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'));lib.luaL_newstate.restype=ctypes.c_void_p
 lib.luaL_openlibs.argtypes=[ctypes.c_void_p];lib.luaL_loadstring.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
 lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p]
 lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p;lib.lua_close.argtypes=[ctypes.c_void_p]
 L=lib.luaL_newstate()
 try:
  lib.luaL_openlibs(L);rc=lib.luaL_loadstring(L,source.encode())
  if not rc:rc=lib.lua_pcallk(L,0,1,0,0,None)
  value=lib.lua_tolstring(L,-1,None).decode();need(rc==0,value);return json.loads(value)
 finally:lib.lua_close(L)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 need(a.report.absolute().is_relative_to(HERE),'Report must stay under phase81')
 policy=json.loads((HERE/'state-route-policy.json').read_text());cases=[];inputs={};expected=[]
 for name,index,run,range_files in [('phase78-row5',5,PRIVATE/'phase78-continuous-battle/prepared-02',False),('phase79-row5',5,PRIVATE/'phase79-bounded-pixel-gate/prepared-01',True),('phase79-row6',6,PRIVATE/'phase79-bounded-pixel-gate/prepared-01',False),('phase80-row4',4,PRIVATE/'phase80-state-route-gate/prepared-01',True)]:
  r=policy['rows'][index-1];pixel=run/(r['label']+'.pixels');reference=Path(r['reference_pixels']);actual=pixel.read_bytes();ref=reference.read_bytes()
  need(len(actual)==len(ref)==148480,'Fixed retrospective image geometry length')
  ram=None if range_files else (run/'stop.ram').read_bytes()
  if ram is not None:need(len(ram)==2097152,'Stopped RAM size changed');inputs[str(run/'stop.ram')]=m.sha(run/'stop.ram')
  spans=[];compared=[]
  for span in r['selected_ranges']:
   original=Path(span['path']);f=run/(r['label']+'-'+span['name']+'.range') if range_files else run/'stop.ram';offset=0 if range_files else span['address']-0x80000000
   data=f.read_bytes()[offset:offset+span['bytes']];reference_data=original.read_bytes();need(len(data)==len(reference_data)==span['bytes'],'State range size changed')
   different=sum(x!=y for x,y in zip(data,reference_data));intervals=[]
   for j,(x,y) in enumerate(zip(data,reference_data)):
    if x!=y:
     addr=span['address']+j
     if intervals and intervals[-1]['last']+1==addr:intervals[-1]['last']=addr;intervals[-1]['bytes']+=1
     else:intervals.append({'first':addr,'last':addr,'bytes':1})
   hard=span['name'] not in ['main_pool','save_input','save_output']
   spans.append({'name':span['name'],'address':span['address'],'bytes':span['bytes'],'path':str(f),'offset':offset,'reference_path':str(original)})
   compared.append({'name':span['name'],'address':span['address'],'bytes':span['bytes'],'equal':different==0,'different_bytes':different,'hard_required':hard,'difference_spans':{str(i):v for i,v in enumerate(intervals,1)}})
   inputs[str(f)]=m.sha(f);inputs[str(original)]=m.sha(original)
  changed=[i//2 for i in range(0,len(actual),2) if actual[i:i+2]!=ref[i:i+2]];xs=[i%320 for i in changed];ys=[i//320 for i in changed]
  b={'x_min':min(xs),'x_max':max(xs),'y_min':min(ys),'y_max':max(ys)} if changed else False
  expected.append({'name':name,'different_pixels':len(changed),'different_bytes':sum(x!=y for x,y in zip(actual,ref)),'difference_bbox':b,'reference_equal':actual==ref,'selected_ranges':compared})
  cases.append({'name':name,'index':index,'frame':r['end_frame'],'geometry':r['geometry'],'pixels':str(pixel),'reference':str(reference),'selected':spans})
  inputs[str(pixel)]=m.sha(pixel);inputs[str(reference)]=m.sha(reference)
 source='local cases='+m.lua(cases)+'\nlocal gate=dofile('+m.lua(str(HERE/'state_route_gate.lua'))+')\n'+r'''
local function read(path)local f=assert(io.open(path,'rb'));local v=f:read('*a');assert(f:close());return v end
local function json(v)
 if type(v)=='table'then local r={};for k,x in pairs(v)do r[#r+1]=json(tostring(k))..':'..json(x)end;table.sort(r);return '{'..table.concat(r,',')..'}'end
 if type(v)=='string'then return '"'..v:gsub('[%z\1-\31\\"]',function(c)return string.format('\\u%04x',c:byte())end)..'"'end
 if type(v)=='number'then return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 return 'null'
end
local out={}
for _,case in ipairs(cases)do
 local selected={}
 for i,r in ipairs(case.selected)do local raw=read(r.path);selected[i]={name=r.name,address=r.address,bytes=r.bytes,actual=raw:sub(r.offset+1,r.offset+r.bytes),reference=read(r.reference_path)}end
 local row=gate.boundaries()[case.index];out[case.name]=gate.evaluate(row,case.frame,case.geometry,read(case.pixels),read(case.reference),selected)
end
return json(out)
'''
 got=run_lua_json(source)
 for e in expected:
  result=got[e['name']];need(result['accepted'] is True and result['hard_state_all_equal'] is True and result['hard_state_total_bytes']==20 and result['hard_range_count']==6 and result['selected_state_total_bytes']==207096,'Actual predicate did not pass narrow saved state')
  for k in ['different_pixels','different_bytes','difference_bbox','reference_equal']:need(result[k]==e[k],'Independent image measurement mismatch:'+k)
  need([result['selected_ranges'][str(i)] for i in range(1,10)]==e['selected_ranges'],'Independent range measurement mismatch')
 need([(e['different_pixels'],e['different_bytes']) for e in expected]==[(264,500),(264,500),(280,557),(0,0)],'Known stop image differences changed')
 need(got['phase80-row4']['selected_state_all_equal'] is False,'Broad mismatch must remain false')
 need(got['phase80-row4']['selected_ranges']['4']['different_bytes']==60,'Known phase80 broad difference changed')
 report={'schema':'phase81-offline-semantic-predicate-replay-v1','passed':True,'native_executed':False,'new_native_success':False,'scope':'Re-evaluates old captures only. Geometry is supplied from the unchanged fixed route and known prior review; raw pixel files are not self-describing. No progress beyond old stopped boundaries is established.','results':got,'independent_reconciliation':expected,'input_sha256':inputs,'gate_sha256':m.sha(HERE/'state_route_gate.lua')}
 with a.report.open('x') as f:json.dump(report,f,indent=2,sort_keys=True);f.write('\n')
 print(json.dumps({'passed':True,'cases':4,'native_executed':False,'results':[{k:e[k] for k in ['name','different_pixels','different_bytes','difference_bbox','reference_equal']} for e in expected]},sort_keys=True))
if __name__=='__main__':main()
