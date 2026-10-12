# SPDX-License-Identifier: MIT
"""Summarize captured stages without executing or changing guest/media state."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent

def summarize(path):
 r=json.loads(path.read_text());o=r['observer'];events={e['name']:e for e in o['events']};stages={}
 for name in ('header','body','aux'):
  if name+'_crc_begin' not in events:continue
  a=events[name+'_crc_begin'];b=events[name+'_crc_end'];cycles=b['cycles']-a['cycles'];stages[name]=dict(guest_cycles=cycles,guest_seconds_at_33868800_hz=cycles/33868800,host_wall_seconds=b['wall_seconds']-a['wall_seconds'])
 a=events['wrapper_entry'];b=events['target_entry'];reads=[]
 for e in o['io']:
  if e['kind']=='read':reads.append(dict(requested=e['a2'],returned=e['result'],dma_idle=e['dma3_chcr']&0x01000000==0,guest_cycles=e['return_cycles']-e['cycles'],host_wall_seconds=e['return_wall_seconds']-e['wall_seconds']))
 captures={}
 for name in ('loaded-aux','initialized-aux','handoff-aux'):
  p=path.parent/(name+'.bin');data=p.read_bytes();captures[name]=dict(owner_sha256=hashlib.sha256(data).hexdigest(),code_sha256=hashlib.sha256(data[:3908]).hexdigest(),padding_sha256=hashlib.sha256(data[3908:4032]).hexdigest(),state_sha256=hashlib.sha256(data[4032:]).hexdigest())
 return dict(schema='boot-stage-measurement-v1',passed=o['passed'],target_stop_pc=o['stop_pc'],stages=stages,wrapper_to_entry=dict(guest_cycles=b['cycles']-a['cycles'],guest_seconds_at_33868800_hz=(b['cycles']-a['cycles'])/33868800,host_wall_seconds=b['wall_seconds']-a['wall_seconds']),process_host_wall_seconds=r['wall_seconds'],reads=reads,patch_stores=o['patch_stores'],flushes=o['flushes'],incoming_context_preserved=o['initial']=={k:o['final'][k]for k in o['initial']},whole_sr_preserved=o['initial']['sr']==o['final']['sr'],captures=captures,disc_unchanged=r['disc_unchanged'],cue_unchanged=r['cue_unchanged'],host_ram_or_register_writes=0,snapshot_restore=False,original_bootstrap_executed=False,limits=['Timing is fixed Redux interpreter/OpenBIOS, not hardware measurement.','Wall time includes emulator, debugger and host overhead.','No gameplay, permanent-owner lifetime or allocator safety has been tested by this stop.'])
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('result',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();r=summarize(a.result);s=json.dumps(r,indent=2)+'\n'
 if a.out:a.out.write_text(s)
 print(s)
