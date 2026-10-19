#!/usr/bin/env python3
# Private authored verification; no new license grant.
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def verify():
 p=json.loads((HERE/'source-pins.json').read_text());checks=0
 def need(ok,why):
  nonlocal checks;checks+=1
  if not ok:raise ValueError(why)
 for path,sha in p['files'].items():need(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha,'source '+path)
 b=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 def raw(a,n):return b[a-0x8000f800:a-0x8000f800+n]
 def word(a):return int.from_bytes(raw(a,4),'little')
 for span in p['live_spans']:
  a,z=int(span['begin'],16),int(span['end_exclusive'],16);need(hashlib.sha256(raw(a,z-a)).hexdigest()==span['sha256'],'live span')
 need(raw(0x80011d89,3)==bytes((0x89,2,1)),'actual manual secondary writer')
 need(raw(0x80011d5e,2)==bytes((0x51,2)),'actual Start mapper')
 need(word(0x80122768)==0x80093bc4,'89 subdispatcher')
 need(word(0x8011e02c)==0x8006ae90,'51 subdispatcher')
 need(word(0x80087394)&65535==0xb248 and word(0x800873a0)&65535==0xb76c,'actual constructors')
 return {'source_checks':checks,'native_ready':False,'battle_authority':False,'save_input':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
