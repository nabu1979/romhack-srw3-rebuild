"""Compare bounded physical storage intervals; do not infer semantic records."""
from pathlib import Path
import hashlib,json
b=Path(__file__).resolve().parents[1]
s=json.loads((b/'public/sfc-id-mapping-proposal/comparison_spans.json').read_text())
a=(b/'private/stock-extracted/SLPS_025.30').read_bytes();u=(b/'private/project/disc/SLPS_025.30').read_bytes()
h=lambda z:hashlib.sha256(z).hexdigest()
assert h(a)==s['original_ps1_sha256'] and h(u)==s['current_ui_ps1_sha256']
tables={};rows=[]
for t in s['hashed_stat_pointer_tables']:
 off=int(t['file_offset'],0);n=t['length_bytes'];assert h(a[off:off+n])==t['sha256'];assert a[off:off+n]==u[off:off+n]
 ptrs=[off+i+int.from_bytes(a[off+i:off+i+4],'little') for i in range(0,n,4)]
 assert all(2048<=p<len(a) for p in ptrs)
 tables[t['kind']]=ptrs
for actor in s['ps1_selected_associations']:
 for rec in actor['records']:
  k=rec['kind'];start=int(rec['record_file_offset'],0);ps=tables[k];assert ps[rec['id']]==start
  end=min(p for p in ps if p>start);assert start<end<=min(len(a),len(u))
  x=a[start:end];y=u[start:end]
  r={'kind':k,'id':rec['id'],'start_file_offset':hex(start),'next_distinct_pointer_file_offset':hex(end),'bytes':end-start,'original_sha256':h(x),'ui_sha256':h(y),'identical':x==y,'pointer_alias_ids':[i for i,p in enumerate(ps) if p==start],'next_distinct_pointer_ids':[i for i,p in enumerate(ps) if p==end]}
  if k=='robot':
   pos=48;count=0
   while pos+2<=len(x) and int.from_bytes(x[pos:pos+2],'little')!=0:pos+=4;count+=1
   r.update(mount_terminator_within_interval=pos+2<=len(x),mount_nonzero_entries=count,terminator_relative_offset=pos if pos+2<=len(x) else None)
  if k=='pilot':
   pos=23;count=0
   while pos<len(x) and x[pos]!=0:pos+=2;count+=1
   r.update(skill_zero_terminator_within_interval=pos<len(x),old_extractor_threshold_read_within_interval=pos+2<=len(x),skill_nonzero_pairs=count,terminator_relative_offset=pos if pos<len(x) else None)
  rows.append(r)
r={'scope':'Selected physical storage intervals bounded by the next strictly larger same-table self-relative pointer. Not complete semantic record proof.','input_original_sha256':h(a),'input_ui_sha256':h(u),'rows':rows,'identical_count':sum(r['identical'] for r in rows),'limits':['Inferred table lengths from historical metadata','Out-of-line growth, name dictionaries, external references and runtime associations are not covered','Terminator checks are bounded observations, not a claimed maximum game format length','UI revision remains rejected by proposal lookup; no game state changed']}
(b/'public/ui-storage-interval-comparison.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
