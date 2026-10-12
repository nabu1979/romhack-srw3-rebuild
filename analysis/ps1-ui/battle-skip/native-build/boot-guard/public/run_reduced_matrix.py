# SPDX-License-Identifier: MIT
"""Fresh self-authored reduced-mode runtime cases; no game input."""
import json,struct
from fixture import *
from run_boot import run

def build_case(out,name):
 need(not out.exists(),'Fresh fixture directory');out.mkdir();f=fixtures('reduced');g=f['generated'];files=case_files(f,'success'if name=='preimage_mismatch'else name)
 expected=None
 if name=='preimage_mismatch':
  bad=bytearray(files['TARGET.EXE']);p=g['contract']['patches'][-1];struct.pack_into('<I',bad,2048+p[0]-TARGET,0x00badbad);files['TARGET.EXE']=bytes(bad);expected=[p[1]for p in g['contract']['patches']];expected[-1]=0x00badbad
 disc,extents=make_disc(files);(out/'fixture.bin').write_bytes(disc);(out/'fixture.cue').write_text('FILE "fixture.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
 init=bytearray(f['aux'])
 for offset,value in [(0,0x53514b31),(12,1),(60,0x51cafe51)]:struct.pack_into('<I',init,STATE-AUX+offset,value)
 (out/'expected-aux.bin').write_bytes(f['aux']);(out/'expected-initialized.bin').write_bytes(init)
 m=dict(schema='self-authored-reduced-boot-fixture-v1',case=name,guard_mode='reduced',labels=g['labels'],contract=g['contract'],stages=g['stages'],code_data_bytes=g['code_data_bytes'],stack_frame=g['frame'],files={k:dict(bytes=len(v),sha256=sha(v))for k,v in files.items()},disc_sha256=sha(disc),disc_path=str(out/'fixture.bin'),cue_path=str(out/'fixture.cue'),cue_sha256=sha((out/'fixture.cue').read_bytes()),extents=extents,expect_success=name in ('success','corrupt_target'),expect_stop=name in ('missing_target','bad_header','bad_range','short_header','short_target'),entry_instruction_proof=True)
 if expected:m['expected_final_patches']=expected
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');return m

def main():
 results=[]
 for i,name in enumerate(CASES+['preimage_mismatch'],1):
  out=HERE.parent/'private'/f'reduced-runtime-{i:02d}-{name}';m=build_case(out,name);r=run(out,120);o=r.get('observer')or{};passed=r['returncode']==0 and not r['timed_out']and r['disc_unchanged']and r['cue_unchanged']and o.get('passed')
  results.append(dict(case=name,passed=bool(passed),returncode=r['returncode'],wall_seconds=r['wall_seconds'],initialized=o.get('initialized'),stop_pc=o.get('stop_pc'),patch_stores=o.get('patch_stores'),flushes=o.get('flushes'),reason=o.get('reason'),disc_sha256=m['disc_sha256']))
  (HERE.parent/'private/reduced-runtime-matrix.json').write_text(json.dumps(dict(passed=all(x['passed']for x in results),complete=len(results)==11,results=results),indent=2)+'\n');print(name,'PASS'if passed else'FAIL',round(r['wall_seconds'],3),flush=True)
  need(passed,'Preserved failed fixture; no silent retry')
if __name__=='__main__':main()
