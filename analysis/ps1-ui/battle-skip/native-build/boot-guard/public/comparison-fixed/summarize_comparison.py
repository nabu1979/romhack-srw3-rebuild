# SPDX-License-Identifier: MIT
"""Read captured measurements only; do not launch or change media."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;PRIVATE=HERE.parents[1]/'private';HZ=33868800

def sha(data):return hashlib.sha256(data).hexdigest()
def summarize(path):
 r=json.loads(path.read_text());o=r['observer'];assert r['returncode']==0 and o['passed']and o['stop_pc']==0x8013c000 and r['disc_unchanged']and r['cue_unchanged'];events={e['name']:e for e in o['events']};entry=events['target_entry'];result=dict(entry_guest_cycles=entry['cycles'],entry_guest_seconds=entry['cycles']/HZ,entry_host_wall_seconds=entry['wall_seconds'],process_host_wall_seconds=r['wall_seconds'],stop_pc=o['stop_pc'],required_abi_preserved=all(o['initial'][k]==o['final'][k]for k in ['ra','gp','a0','a1','s0','s1','s2','s3','s4','s5','s6','s7','s8','sp','sr']),patch_stores=o['patch_stores'],flushes=o['flushes'],disc_unchanged=r['disc_unchanged'],cue_unchanged=r['cue_unchanged'])
 if 'wrapper_entry'not in events:result['required_abi_preserved']=None;result['direct_bios_context_captured']=True
 if 'wrapper_entry'in events:
  w=events['wrapper_entry'];result['before_wrapper']={k: w[k]for k in ('cycles','wall_seconds')};result['wrapper_to_entry']=dict(guest_cycles=entry['cycles']-w['cycles'],guest_seconds=(entry['cycles']-w['cycles'])/HZ,host_wall_seconds=entry['wall_seconds']-w['wall_seconds']);result['io']=[dict(kind=e['kind'],requested=e.get('a2'),returned=e['result'],guest_cycles=e['return_cycles']-e['cycles'],guest_seconds=(e['return_cycles']-e['cycles'])/HZ,host_wall_seconds=e['return_wall_seconds']-e['wall_seconds'],dma_idle=e['dma3_chcr']&0x01000000==0)for e in o['io']]
  result['wrapper_io_guest_seconds']=sum(e['guest_seconds']for e in result['io']if e['kind']!='flush');result['crc']={}
  for stage in ('header','body','aux'):
   if stage+'_crc_begin'in events:
    a=events[stage+'_crc_begin'];b=events[stage+'_crc_end'];result['crc'][stage]=dict(guest_cycles=b['cycles']-a['cycles'],guest_seconds=(b['cycles']-a['cycles'])/HZ,host_wall_seconds=b['wall_seconds']-a['wall_seconds'])
 if 'body_dma'in o:
  d=o['body_dma'];result['target_address_dma_overlap']=dict(writes=d['writes'],bytes=d['bytes'],scope='All CD DMA writes overlapping the eventual BOOT address range, including earlier BIOS scratch transfers. Not a pure executable transfer duration.')
 if (path.parent/'entry-body.bin').exists():
  body=(path.parent/'entry-body.bin').read_bytes();result['entry_body_sha256']=sha(body);result['entry_ram_capture_verified']=len((path.parent/'entry-ram.bin').read_bytes())==2097152;result['expected_body_match']=body==(path.parent/'expected-body.bin').read_bytes()
 return result

def main():
 results={name:summarize(path)for name,path in [('baseline',PRIVATE/'comparison/baseline-02/run.json'),('full',PRIVATE/'full-game-01/run.json'),('reduced_v2',PRIVATE/'comparison/reduced-v2-01/run.json')]};baseline=results['baseline'];deltas={}
 for name in ('full','reduced_v2'):
  r=results[name];deltas[name+'_minus_baseline']={k:r[k]-baseline[k]for k in ('entry_guest_cycles','entry_guest_seconds','entry_host_wall_seconds','process_host_wall_seconds')}
 deltas['full_minus_reduced_v2']={k:results['full'][k]-results['reduced_v2'][k]for k in ('entry_guest_cycles','entry_guest_seconds','entry_host_wall_seconds','process_host_wall_seconds')}
 result=dict(schema='native-loader-boot-comparison-v1',passed=True,measurements=results,deltas=deltas,game_bootstrap_executed_in_successful_measurements=False,excluded_attempts=[dict(name='baseline-01',reason='Unretained breakpoint handle collected; original bootstrap executed; interrupted exit130. Never used as timing evidence.')],limits=['One successful cold boot per measured configuration; not a statistical benchmark.','Fixed Redux interpreter/OpenBIOS timing, not hardware timing.','Full used earlier stage observer; baseline/reduced use identical repaired observer, including body DMA timestamps and complete RAM/body capture. Host-wall overhead differs slightly from full.','B0 read/open durations combine seek, BIOS waits and transfer; physical seek time is not independently measured. Target-address DMA overlap includes earlier BIOS scratch transfers and is not a pure target transfer duration.','No title/map/battle or permanent-owner lifetime validation is implied.'])
 (HERE/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(deltas,indent=2))
if __name__=='__main__':main()
