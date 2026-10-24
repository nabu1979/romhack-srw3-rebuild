"""Prepare latest approved authored snapshot and exact generated source for a fresh ARM build."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];H=Path(__file__).resolve().parent
P=R/'private/project-arm64-v17';X=R/'private/project-x86-v4';V=R/'private/primary-lethal-impact-v17-build'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not P.exists()
base=json.loads((X/'PREPARATION.json').read_text())
for n,h in base['inputs'].items():assert sha(R/n)==h,n
for n,h in base['outputs'].items():assert sha(X/n)==h,n
latest=json.loads((V/'BUILD.json').read_text())
for n,h in latest['private_source_snapshot_hashes'].items():assert sha(V/'candidate'/n)==h,n
for n,h in latest['authored_source_hashes'].items():assert sha(R/n)==h,n
assert sha(R/latest['binary'])==latest['sha256']=='06c3219366d3b19e2534fae46274479be5789f424552c26dec9b98fd4b993630'
# Re-prove that the generated sound copy has exactly the approved nine callbacks.
g=X/'generated/SLPS_025.30_full_116.c';original=R/'private/project/generated'/g.name
assert sha(g)=='76b015c8c5b9c9e59847dccce9b85be9a7d76a007a183944fd75f549ed0a8bbe'
b=g.read_bytes();decl=b'extern void srw_map_sound_block(const CPUState*, uint32_t);\n';assert b.count(decl)==1;b=b.replace(decl,b'')
for pc in [0x80056e98,0x80056ea4,0x80056e40,0x80056e50,0x80056e5c,0x80056e68,0x80056ec8,0x80056ed4,0x80056f0c]:
 call=f'    srw_map_sound_block(cpu, 0x{pc:08X}u);\n'.encode();assert b.count(call)==1;b=b.replace(call,b'')
assert b==original.read_bytes()
inputs=dict(base['inputs']);outputs={}
def cp(src,dst):
 assert src.is_file() and not src.is_symlink();data=src.read_bytes();inputs[str(src.relative_to(R))]=hashlib.sha256(data).hexdigest();dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data);outputs[str(dst.relative_to(P))]=hashlib.sha256(data).hexdigest()
for d in ['generated','candidate']:
 source=X/d if d=='generated' else V/d
 for p in source.iterdir():
  if p.is_file():cp(p,P/d/p.name)
for n in ['game.toml']:cp(X/n,P/n)
for n in ['CMakeLists.txt','native-target.cmake']:cp(H/n,P/n)
assert all(sha(R/n)==h for n,h in inputs.items())
(P/'PREPARATION.json').write_text(json.dumps({'schema':'arm64-v17-preparation-v1','all_objects_fresh':True,'sound_inverse9hooks':True,'source_snapshot_from_verified_latest_build':latest['sha256'],'inputs':inputs,'outputs':outputs,'game_execution':False},indent=2)+'\n')
print('Prepared',P,'inputs',len(inputs),'outputs',len(outputs))
