#!/usr/bin/env python3
"""Prepare unused, source-pinned CD-wait budget APIs in a separate private fork."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent
PINS={
'runtime/src/cdrom.c':'454eda387419af1655a10d64c377dd3eb2ac2b72577bd550ca16baccf8dad63e',
'runtime/src/sio.c':'004a508a780617537a7df287f4856e67a037fdf2ddd03b7605791bfa042fd12b',
'runtime/src/gpu.c':'4c89ffd4b467d2ea643d09c3b0c537a0d2fa8647daaf4df3053bab200863ce71',
'runtime/src/timers.c':'7c1f826b7fb064667791dbc2437277841a210594a5bb09d1ad19b74eeeb2dc9c',
'runtime/src/psx_cycles.c':'0c0a739d60fb607f49fd1f5a18f0d07344811e6ff6605ffcb91a6f70821d0247',
'runtime/src/interrupts.c':'be2b86c0b34206160338df2cf4ddfba28a2490c7b7d0c6d12151d8ffdbad5405'}
AUTHOR_PINS={'srw_cd_wait_api.h': 'eeedcdf0be511d067c610a781e1ff9311b408aef8bea0c3b8c4f95be2f5741f6', 'gpu_api.inc': '7c467e2703651295126c5ad78b1445d56277a3a6336dd40154de55705bb68c0a', 'timer_api.inc': 'a5b70d6b087fd5cd4da70d77386a4f1234a5f01058245c8d7051eab8a66242c8', 'clock_api.inc': '3efcd9134635419eac278feb2d820278a7499df9e07f45f37209583aac14262d', 'irq_api.inc': 'c58abf1dc88aedc4b21f83484a622d57b27f7272ce585ad082068fb003ebb92b', 'cd_api.inc': '4cbbb1141517922a7484a71706a2bb8b4c59029dd79becc675294f697c6cc6e2', 'sio_api.inc': '00942329007662e3b411a9123ae231ac9bf9d19a4a82dd483921aa95caf20ef9'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(c,m):
    if not c:raise ValueError(m)
def once(t,a,b):
    require(t.count(a)==1,'anchor count: '+a[:80]);return t.replace(a,b,1)
def prepare(source):
    for n,h in AUTHOR_PINS.items():require(sha((HERE/n).read_bytes())==h,'authored pin: '+n)
    out={}
    for n,h in PINS.items():
        b=(source/n).read_bytes();require(sha(b)==h,'source pin: '+n)
        t=b.decode('utf-8-sig')
        include='#include "srw_cd_wait_api.h" /* SRW CD wait API */\n'
        t=include+t
        if n.endswith('gpu.c'):
            t=once(t,'uint32_t gpu_read_gpustat(void) {',(HERE/'gpu_api.inc').read_text()+'uint32_t gpu_read_gpustat(void) {')
        elif n.endswith('timers.c'):
            t=once(t,'/* Cycle-budgeted precise event slicing:',(HERE/'timer_api.inc').read_text()+'/* Cycle-budgeted precise event slicing:')
        elif n.endswith('psx_cycles.c'):
            t=once(t,'/* Exact per-charge path (legacy semantics).',(HERE/'clock_api.inc').read_text()+'/* Exact per-charge path (legacy semantics).')
        elif n.endswith('cdrom.c'):
            t=once(t,'void cdrom_advance(uint32_t cycles) {',(HERE/'cd_api.inc').read_text()+'void cdrom_advance(uint32_t cycles) {')
        elif n.endswith('sio.c'):
            t=once(t,'void sio_set_multitap(int enabled) {',(HERE/'sio_api.inc').read_text()+'void sio_set_multitap(int enabled) {')
        else:
            t=once(t,'/* Compatibility shim: the ape-flavored generated code calls',(HERE/'irq_api.inc').read_text()+'/* Compatibility shim: the ape-flavored generated code calls')
        out[n]=t.encode()
    out['runtime/include/srw_cd_wait_api.h']=(HERE/'srw_cd_wait_api.h').read_bytes()
    return out
def materialize(source,output,private):
    source=source.resolve();output=output.resolve();private=private.resolve()
    require(private in output.parents and not output.exists(),'new separate private output required')
    require(source not in output.parents and output not in source.parents,'input/output must be separate')
    out=prepare(source);output.mkdir(parents=True)
    for n,b in out.items():p=output/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    m={'schema':'srw-cd-wait-api-v1','connected':False,'source_pins':PINS,'authored_pins':AUTHOR_PINS,
       'outputs':{n:sha(b) for n,b in out.items()},'translation_units':list(PINS)}
    (output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');return m
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['source-root','output-root','private-root']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();print(json.dumps(materialize(a.source_root,a.output_root,a.private_root),indent=2))
