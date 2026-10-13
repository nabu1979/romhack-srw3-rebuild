#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Private read-only manifest builder; emits no game/media/patch file."""
import hashlib,importlib.util,json,os,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.environ.setdefault('PHASE65_REPO',str(ROOT/'repo-candidate'))
os.environ.setdefault('PHASE65_PRIVATE',str(ROOT/'private'))
sys.path.insert(0,str(Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter'))
import generate_candidate as gen
import bootstrap as boot

def sha(b):return hashlib.sha256(b).hexdigest()
def build():
 g=gen.generate();b=boot.generate();d,load=gen.original();owner=g['spans'][1]['payload']
 carrier=b['payload']+bytes(128-len(b['payload']))+owner+bytes(2048-128-len(owner))
 if sha(owner)!='b9dbab6c6ef50dfb4a435adf6dab1a6cae8b962596c9754691e0808b1e3f220c':raise ValueError('Pinned owner identity mismatch')
 words={r['pc']:r['word'] for r in b['rows']}
 for lo,hi in [(0x80054274,0x8005431c),(0x8010b130,0x8010b150),(0x800957a8,0x800957ac)]:
  for pc in range(lo,hi,4): words[pc]=struct.unpack_from('<I',d,pc-load+2048)[0]
 words[0x800542c8]=(words[0x800542c8]&0xffff0000)|0xdcb0
 words.update(g['code'])
 # Only five self-generated scalar loads may read the resident table. Exact
 # row addresses are enumerated; level rows are still selected by guest code.
 rules=[];table=gen.TABLE_ADDRESS
 for row in g['core_asm'].rows:
  w=row['word'];op=w>>26
  if op not in (36,37):continue
  rs=w>>21&31;off=w&65535;width={36:1,37:2}[op]
  if rs in (gen.R['a0'],gen.R['a1']):addresses=[table+i*4+off for i in range(8)]
  elif rs==gen.R['t0']:addresses=[table+32,table+34]
  else:raise ValueError('Unmodeled self table load')
  rules.append(dict(pc=row['pc'],word=w,width=width,addresses=addresses))
 tables=[]
 for source,command,ret in [(0x8012ab14,0x40000001,0x80109c5c),(0x8012ab98,0x60000000,0x80109c6c)]:
  tables.append(dict(address=source,command=command,return_pc=ret,expected=list(d[source-load+2048:source-load+2048+128])))
 return dict(version=1,owner_start=boot.OWNER,owner_bytes=832,owner_expected=list(owner),carrier_start=boot.ENTRY,carrier_expected=list(carrier),source=boot.SOURCE,
  owner_sha256=sha(owner),carrier_sha256=sha(carrier),bootstrap_sha256=sha(b['payload']),layout_digest=g['layout_digest'],
  bootstrap_labels=b['labels'],labels=g['labels'],code_words=words,owner_exec_words={pc:w for pc,w in g['code'].items() if boot.OWNER<=pc<gen.TABLE_ADDRESS},read_rules=rules,
  clear_store_pc=0x80054284,clear_end_pc=0x80054298,heap_entry=0x8010b130,heap_return=0x80054308,
  original_entry=boot.ORIGINAL_ENTRY,flush_entry=boot.FLUSH,commit_pc=0x800957a8,mdec_tables=tables,
  scope='One uninterrupted natural coldboot; owner epoch bootstrap entry through fixed GM map return; CPU architectural accesses only',
  pins=dict(redux_commit='9272f4405b38affe1cf0a866691f43e628cb4a99',app_run_sha256='bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec',bios_sha256='23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'))
def lua(v):
 if v is None:return 'nil'
 if isinstance(v,bool):return str(v).lower()
 if isinstance(v,(int,float)):return str(v)
 if isinstance(v,str):return json.dumps(v,ensure_ascii=True)
 if isinstance(v,list):return '{'+','.join(lua(x) for x in v)+'}'
 if isinstance(v,dict):return '{'+','.join('['+lua(k)+']='+lua(x) for k,x in v.items())+'}'
 raise TypeError(type(v))
if __name__=='__main__':
 out=Path(__file__).resolve().parent;m=build()
 (out/'owner_manifest.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
 (out/'owner_manifest.lua').write_text('-- Private bounded generated observer identity.\nreturn '+lua(m)+'\n')
 print(json.dumps({k:m[k] for k in ('owner_sha256','carrier_sha256','bootstrap_sha256','layout_digest')},indent=2))
