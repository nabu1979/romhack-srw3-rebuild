"""Read-only byte comparison at saved-document offsets. No legacy tool execution."""
from pathlib import Path
import hashlib,json
b=Path(__file__).resolve().parents[1];spec=json.loads((b/'public/sfc-id-mapping-proposal/comparison_spans.json').read_text())
a=(b/'private/stock-extracted/SLPS_025.30').read_bytes();u=(b/'private/project/disc/SLPS_025.30').read_bytes()
h=lambda x:hashlib.sha256(x).hexdigest()
assert h(a)==spec['original_ps1_sha256'];assert h(u)==spec['current_ui_ps1_sha256']
rows=[]
def check(label,off,n,expected=None):
 off=int(off,0) if isinstance(off,str) else off;assert off>=0 and n>0 and off+n<=min(len(a),len(u))
 aa=a[off:off+n];uu=u[off:off+n];r={'label':label,'file_offset':hex(off),'bytes':n,'original_sha256':h(aa),'ui_sha256':h(uu),'byte_identical':aa==uu}
 if expected is not None:r['saved_hash_matches_original']=h(aa)==expected
 rows.append(r);return aa,uu
for group in ['hashed_stat_pointer_tables','hashed_name_pointer_tables','hashed_code_spans','terrain_hashed_ps1_spans']:
 for x in spec[group]:check(group+'/'+x.get('name',x.get('kind','')),x['file_offset'],x['length_bytes'],x['sha256'])
for row in spec['ps1_selected_associations']:
 tag='/'.join(str(row['ps1_actor'][x]) for x in ['unit_id','pilot_id','weapon_id'])
 for r in row['records']:
  aa,uu=check(tag+'/'+r['kind']+'/pointer',r['pointer_entry_file_offset'],4)
  rows[-1]['expected_pointer_matches_original']=int.from_bytes(aa,'little')==int(r['pointer_entry_expected_u32'],0)
  check(tag+'/'+r['kind']+'/documented-prefix',r['record_file_offset'],r['minimum_static_prefix_length_bytes'])
 m=row['mount'];aa,uu=check(tag+'/selected-mount',m['selected_entry_file_offset'],4)
 rows[-1]['expected_entry_matches_original']=int.from_bytes(aa[:2],'little')==int(m['expected_entry_u16'],0) and aa[2]&m['byte2_mask']==m['byte2_expected_masked_value']
 for n in row['names']:
  off=int(n['file_offset'],0);chunk=a[off:off+n['maximum_read_bytes']];end=chunk.index(n['terminator_u8'])+1
  check(tag+'/'+n['kind']+'/terminated-name',off,end,n['sha256'])
r={'scope':'Read-only selected static spans; not full record, skill list, mount list, or runtime association proof','original_sha256':h(a),'ui_sha256':h(u),'span_count':len(rows),'identical_count':sum(x['byte_identical'] for x in rows),'all_saved_checks_match':all(x.get('saved_hash_matches_original',True) and x.get('expected_pointer_matches_original',True) and x.get('expected_entry_matches_original',True) for x in rows),'rows':rows,'limits':['No UI lookup enablement by this script','Full variable-length records and entire mount lists remain unchecked','No game hook or live memory modification','No legacy safety-stopped analysis executed']}
(b/'public/ui-mapping-span-comparison.json').write_text(json.dumps(r,indent=2)+'\n')
print({k:v for k,v in r.items() if k not in ('rows','limits')})
