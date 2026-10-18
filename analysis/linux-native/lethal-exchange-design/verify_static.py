#!/usr/bin/env python3
"""Pinned read-only span/closure verification; never executes game code.

Output contains identity/hash/semantic metadata only. No source bytes, extracted
assets, generated C or absolute input paths are copied into the result.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

SFC_SHA = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
BOOT_SHA = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
SHARDS = {
 127: '09ede39371657bf69bcdba422589e683d33faa0b1acd8ecdbbe0b5a80e35fdef',
 129: 'fa6a4e0fc4079d45401d7cf0b74f1925a8da815ac5d756f57b7a646e61c65ffa',
 136: 'b6dec2ba8b8eac8b180715ceed8a77aa0e7eeef006e7cbf65dc79bf727752c83',
 137: '25b851136b5eb18524ba1f626e5c00a25b1410014981474417b774c9d4f83683',
 157: '2c49e9df86b8da1dd52dd5d3aaf20363eaa30bdc4ff02906e41ae796a5523ed6',
}
SFC_SPANS = (
 ('ordinary_pair_caller', 0x1510c, 0x151b2, '0cb7d6e3287c2a7409d7f0f2b679571c842ddd573551c3ce0dd01cfe774534a8'),
 ('counter_resolution', 0x15be2, 0x15d3b, '9e326e865ac8a8a10c50fad59d847f0f22c07e82f5424379e8521ebfecf215c1'),
)
PS1_SPANS = (
 ('pair_loop_and_first_kill_normalization', 0x80094918, 0x80094a58, '332f085df81f4b2becaa6af1c9d975300b00c0f5b1f7cb0980b1b390889d5c60'),
 ('commit', 0x800957a8, 0x80095dac, 'b248219f1c6c86a77487dbf863acdb151ebb26fd76826b6bfc47ebaed6002dd1'),
 ('kill_helper', 0x80095dac, 0x800961a0, '14e28340780f3a76294a136354165ca5b0337303b4a84fc4d935ad9c173025e9'),
 ('descriptor_hp_setup', 0x80094e0c, 0x80094e24, '57b23b4ed8ac0248ef4f33c141f3c967a827556c24b58e2ea2a72d7fdc8a5a54'),
 ('result_hit_kill_script_branch', 0x800d2c40, 0x800d2c6c, '4779280eba48833badce6aa505f96b16a09eb4709a25a86b195657656144a916'),
 ('commit_hit_morale', 0x80095c50, 0x80095d1c, '11f287d92af018c943c198b4c68437beebe703cfd505525a756a0ee1ca8c4510'),
 ('selected_ammo_decrement', 0x8007a024, 0x8007a06c, '7f17f93c863543b6d2720187c9fe9c4740135fd7f6c40e2742db681adab18779'),
 ('primary_pilot_list_build', 0x8007d210, 0x8007d27c, '68c06ee4f6db5abad5cb9c02f61503fc1f59cbdac0c62c9c94d36e4e9d5c7d1b'),
)
def sha(data):
 return hashlib.sha256(data).hexdigest()
def require(ok, message):
 if not ok:
  raise ValueError(message)
def inspect(sfc_path,boot_path,generated):
 sfc=sfc_path.read_bytes();boot=boot_path.read_bytes()
 require(len(sfc)==1572864 and sha(sfc)==SFC_SHA,'SFC identity mismatch')
 require(len(boot)==1232896 and sha(boot)==BOOT_SHA,'BOOT identity mismatch')
 require(boot[:8]==b'PS-X EXE' and int.from_bytes(boot[24:28],'little')==0x80010000,'BOOT text mapping mismatch')
 spans=[]
 for origin, data, entries, bias in [('sfc',sfc,SFC_SPANS,0),('ps1',boot,PS1_SPANS,0x800-0x80010000)]:
  for name,low,high,expected in entries:
   require(sha(data[low+bias:high+bias])==expected,'Span mismatch: '+name)
   spans.append({'source':origin,'name':name,'start':hex(low),'end_exclusive':hex(high),'sha256':expected,'address_kind':'file_offset' if origin=='sfc' else 'cpu_address'})
 # Include the bounded post-resolution consumer as supporting static evidence.
 spans.append({'source':'sfc','name':'post_exchange_reverse_cost_gate','start':'0x15254','end_exclusive':'0x15266','address_kind':'file_offset','sha256':sha(sfc[0x15254:0x15266])})
 texts={}
 for number,expected in SHARDS.items():
  data=(generated/f'SLPS_025.30_full_{number}.c').read_bytes()
  require(sha(data)==expected,'Generated shard identity mismatch')
  texts[number]=data.decode()
 text=texts[137];anchor='void func_80095DAC('
 require(text.count(anchor)==1,'Kill helper body ambiguous')
 start=text.index(anchor);end=text.index('\n}\n',start)+3;body=text[start:end]
 body_sha='7ece2e8333891ef1c95504614c8a06c5fc0430196f7bb7b5e33962d59ebaf67c'
 require(sha(body.encode())==body_sha,'Kill helper body mismatch')
 calls=re.findall(r'CPS jal -> 0x([0-9A-F]+)',body)
 require(calls==['800B627C','8007CEA4','800697BC'],'Kill helper static closure mismatch')
 require('CPS jalr' not in body and body.count('CPS: jr $ra')==1,'Kill helper return shape mismatch')
 require(sha(sfc_path.read_bytes())==SFC_SHA and sha(boot_path.read_bytes())==BOOT_SHA,'Input changed while reading')
 return {
  'date':'2026-10-18','scope':'read-only static design; no game execution',
  'source_identities':{'sfc':SFC_SHA,'ui_boot':BOOT_SHA,'generated_shards':SHARDS},
  'spans':spans,
  'kill_helper':{'body_sha256':body_sha,'physical_start':'0x95dac','length':'0x3f4','direct_calls':calls,'indirect_calls':0,'normal_returns':1,'proposed_coalesced_range':['0x957a8','0x9f8']},
  'established_static_contract':{
   'first_kill_skips_sfc_counter_resolution':False,
   'fixed_pair_resolutions_per_exchange':2,
   'first_kill_changes_fixed_pair_rng_draws':False,
   'ps1_normalization':'after both calculations, first lethal and linkFF clears only counter result bit8',
   'ps1_dead_counter_commit':'actor raw HP0 skips outgoing damage/kill and selected ammo path; common tail still executes',
   'descriptor_bit8_is_result_kill_bit':False,
   'requires_unlinked_and_no_map_flag4_substitution':True},
  'not_established':['independent SFC first-kill CPU run','full killed-animation script traversal','displayed counter suppression','map-unit removal and outer VM return','SFC equivalence of retained PS1 reward/morale/kill-count bookkeeping'],
  'game_runs':0,'cpu_executions':0,'emulator_executions':0,'runtime_observers_added':0,
  'game_source_edits':0,'rom_or_save_writes':0,'github_writes':0,
  'pure_test_execution':'not performed by this static verifier; see validation.json',
  'inputs_unchanged':True}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--sfc',required=True,type=Path);p.add_argument('--boot',required=True,type=Path)
 p.add_argument('--generated',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
 a=p.parse_args();result=inspect(a.sfc,a.boot,a.generated)
 a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print('PASS: pinned read-only source spans and kill-helper closure; no game execution')
