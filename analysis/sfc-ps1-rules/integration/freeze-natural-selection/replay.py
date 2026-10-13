# SPDX-License-Identifier: MIT
"""Replay only the recorded natural two-frame A-button episode into a NEW private directory.
No other controller path, RAM edits, replacement firmware, or battle continuation.
"""
import argparse,json,hashlib,subprocess,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROM_SHA='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
IPL_SHA='c95f88b299030d5afa55b1031e2b5ef2dff650c4b4e6bb6f8b1359436521278f'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    for key in ['rom','manifest','ipl','state','build-dir','output-dir']:p.add_argument('--'+key,required=True)
    a=p.parse_args();rom,manifest,ipl,state,build,out=map(Path,[a.rom,a.manifest,a.ipl,a.state,a.build_dir,a.output_dir])
    evidence=json.loads((HERE/'evidence.json').read_text());receipt=json.loads((build/'build.json').read_text())
    require(not out.exists() and not out.is_symlink(),'New private output directory required')
    require(sha(rom)==ROM_SHA,'Exact original ROM required');require(sha(ipl)==IPL_SHA,'Exact approved packaged IPL required')
    require(sha(manifest)==evidence['manifest_sha256'],'Exact natural LoROM manifest required')
    require(sha(state)==evidence['starting_snapshot_sha256'],'Exact naturally reached preselection checkpoint required')
    for exe,h in receipt['binaries'].items():require(sha(build/exe)==h,'Build binary changed')
    out.mkdir(parents=True);out=out.resolve();inputs=out/'controller.inputs';inputs.write_text('0 128\n1 128\n')
    commands=[]
    for mode,exe in [('stock','stock-probe'),('off','observed-probe'),('on','observed-probe')]:
        command=['taskset','-c',str(min(os.sched_getaffinity(0))),str(build.resolve()/exe),str(rom.resolve()),str(manifest.resolve()),str(ipl.resolve()),'2',str(out/mode),str(inputs),str(state.resolve()),'-','observer-on' if mode=='on' else 'observer-off']
        r=subprocess.run(command,capture_output=True,text=True,timeout=60);(out/(mode+'.stdout')).write_text(r.stdout);(out/(mode+'.stderr')).write_text(r.stderr);require(r.returncode==0,'Replay failed: '+r.stderr);commands.append(command)
    comparisons={}
    for ext in ['wram','ppm','state','jsonl']:
        hashes={mode:sha(out/(mode+'.'+ext)) for mode in ['stock','off','on']};comparisons[ext]=dict(hashes=hashes,identical=len(set(hashes.values()))==1)
    result=dict(commands=commands,comparisons=comparisons,original_rom_unchanged=sha(rom)==ROM_SHA)
    (out/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
    require(all(x['identical'] for x in comparisons.values()) and result['original_rom_unchanged'],'Passive replay equivalence failed')
    print(json.dumps(comparisons,indent=2))
if __name__=='__main__':main()
