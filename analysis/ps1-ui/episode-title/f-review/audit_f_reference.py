# SPDX-License-Identifier: MIT
"""Independent read-only audit of bounded F title evidence. Never launches a game.
Only hashes and minimum control facts are exported; mutations are in memory.
"""
import argparse, copy, hashlib, importlib.util, json, os, struct
from pathlib import Path
from unittest.mock import patch


def need(ok, message):
    if not ok: raise ValueError(message)


def sha(data): return hashlib.sha256(data).hexdigest()

def file_sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()


def audit(public, captures, inputs, prior):
    spec=importlib.util.spec_from_file_location('producer_f_title',public/'inspect_f_title.py')
    f=importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
    manifest=json.loads((public/'publication_manifest.json').read_text())
    files={p.name for p in public.iterdir() if p.is_file()}
    need(files==set(manifest['allowlist']) and len(files)==14,'Public allowlist differs')
    need(not any(p.is_dir() or p.is_symlink() for p in public.iterdir()),'Unexpected directory/symlink')
    expected=json.loads((public/'SHA256SUMS.json').read_text())
    need(set(expected)==files-{'SHA256SUMS.json'},'Public hash coverage differs')
    for name,h in expected.items(): need(file_sha(public/name)==h,'Public hash mismatch: '+name)
    for p in public.iterdir():
        data=p.read_bytes()
        need(b'/workspace/' not in data and b'/home/agent/' not in data,'Private absolute path in public file')
        data.decode('utf-8')
    before={n:file_sha(inputs/n) for n in ('srwf.bin','srwf.cue','extracted/boot.exe','extracted/SCEDATA.BIN','extracted/SYSTEM.CNF')}
    old=json.loads((inputs/'previous-f-identity.json').read_text())
    need(before['srwf.bin']==old['extracted_raw_image']['sha256']==f.DISC_SHA,'Previous disc identity mismatch')
    need(before['extracted/boot.exe']==old['boot_identification']['boot_exe_sha256']==f.EXE_SHA,'Previous EXE identity mismatch')
    exe=(inputs/'extracted/boot.exe').read_bytes(); sce=(inputs/'extracted/SCEDATA.BIN').read_bytes()
    with (inputs/'srwf.bin').open('rb') as disc:
        def extent(lba,n):
            out=bytearray()
            for i in range((n+2047)//2048):
                disc.seek((lba+i)*2352); sector=disc.read(2352)
                need(sector[:12]==b'\0'+b'\xff'*10+b'\0' and sector[15]==2 and not sector[18]&32,'Unexpected disc sector format')
                out.extend(sector[24:2072])
            return bytes(out[:n])
        need(extent(old['boot_identification']['boot_exe_lba'],len(exe))==exe,'Extracted EXE differs from disc')
        extra=json.loads((inputs/'additional-extractions.json').read_text())[0]
        need(extent(extra['lba'],len(sce))==sce and sha(sce)==extra['sha256']==f.SCE_SHA,'Extracted SCEDATA differs from disc')
    source_versions=json.loads((public/'SOURCE_VERSIONS.json').read_text())
    source_runs={r:name for name,v in source_versions['observer_versions'].items() for r in v['runs']}
    need(len(source_runs)==11,'Observer run assignment mismatch')
    ew=lambda a:struct.unpack_from('<I',exe,a-0x8000f800)[0]
    # Minimal independently checked consumer instructions, not a disassembly dump.
    gates={0x80068360:0x24517bc0,0x80068374:0x8f820290,
           0x8006837c:0x00021080,0x80068380:0x00511021,0x80068384:0x8c420000,
           0x80085384:0x90460010,0x80085398:0x24c6ffff,
           0x800e404c:0x0c016d3d,0x800e4054:0x10400008,0x800e406c:0x0c016d23,
           0x800e420c:0x0c017896,0x800c8c84:0xac6276f8,
           0x80073574:0x30620001,0x80073578:0x10400025,0x80073580:0x0c01ce1a,
           0x8012c478:0x800cd09c,0x800cd0cc:0x90630001,0x800cd0ec:0x90870001,
           0x800cd0fc:0x90820003,0x800cd100:0x90830002,0x800cd104:0x90850000,
           0x800cd140:0x0c033943,0x800cd1d8:0x24430004,0x800ce52c:0x0c034577,
           0x800d1610:0x8c4251d0,0x800c93dc:0xa0620010,
           0x80068620:0x00021403,0x80068624:0x00822021,0x8006866c:0x00621821,
           0x80087e94:0xa043001f,0x80087e98:0xa043001e,0x80087ebc:0xac430018,0x80087ec0:0xac440014}
    for a,w in gates.items(): need(ew(a)==w,'Independent consumer gate failed: '+hex(a))
    relative=[]
    for a,width,target in [(0x80010a0f,4,0x800108fc),(0x800108fe,2,0x80010906),(0x80010909,4,0x801c0000)]:
        off=a-0x8000f800;delta=int.from_bytes(exe[off+1:off+1+width],'little',signed=True)
        need((a+1+delta)&0xffffffff==target,'Signed argument-relative target mismatch')
        relative.append({'opcode_address':hex(a),'signed_offset':delta,'target':hex(target)})
    logs={};runs=[]
    for n in range(1,12):
        name=f'run{n:02}'; p=captures/name
        run=json.loads((p/'run.json').read_text()); final=json.loads((p/'final.json').read_text())
        es=[json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()];logs[n]=es
        version=source_runs[name]
        need(run['observer_sha256']==file_sha(public/version)==source_versions['observer_versions'][version]['sha256'],'Version attribution differs')
        need(all(e['cpu_pc']==0x80068374 for e in es if e['kind']=='vm_dispatch'),'CPU PC is not VM dispatch observer location')
        need(all(e['button'] in ('START','CIRCLE') for e in es if e['kind']=='controller'),'Unexpected controller button')
        need(run['inputs_unchanged'] and run['returncode']==0 and not run['timed_out'],'Run was not clean')
        need(run['input_sha256']['cue']==before['srwf.cue'],'CUE identity differs')
        need(final['frame']==es[-1]['frame'] and es[-1]['kind']=='complete','Invalid completion')
        if n==1:need(not run['snapshot_restore'],'Natural boot unexpectedly restored')
        else:need(run['snapshot_restore'] and es[0]['kind']=='snapshot_restored','Missing restored start')
        runs.append({'run':name,'observer':version,'observer_sha256':run['observer_sha256'],'frames':final['frame'],'seconds':run['wall_seconds']})
    load=[e for e in logs[7] if e['kind']=='map_load']
    need(len(load)==1 and (load[0]['frame'],load[0]['selector'],load[0]['map'],load[0]['cpu_pc'])==(1442,1,27,0x80085330),'Map load boundary differs')
    for e in logs[8]:
        if e['kind']=='vm_dispatch' and e['frame']==44 and e['vm_opcode']==202:
            need(e['vm_argument_pc']==0x80191de8 and e['a0_byte']==1,'Roster placement argument pointer mismatch')
    need(not any(e['kind']=='opening_event_return' for e in logs[9]),'v3 stop unexpectedly fired')
    need(runs[8]['frames']==1500,'v3 did not end at documented bound')
    need(not any(e['kind']=='first_map_input_poll' for e in logs[10]),'v4 title-only stop unexpectedly fired')
    stops=[e for e in logs[11] if e['kind']=='first_map_command_loop']
    need(len(stops)==1 and (stops[0]['frame'],stops[0]['vm_argument_pc'],stops[0]['vm_opcode'])==(953,0x80010a56,132),'v5 stop detection differs')
    need(logs[11][-1]['frame']==954 and any(e['kind']=='vm_dispatch' and e['seq']>stops[0]['seq'] for e in logs[11]),'Next-Vsync stop semantics differs')
    # Verify viewed PNG renderings correspond exactly to captured RGB555 pixels.
    from PIL import Image
    render_checks=[]
    for n,name in [(7,'frame-1050'),(8,'frame-0150'),(8,'frame-0450'),(8,'frame-0600'),(8,'final'),(9,'final'),(11,'final')]:
        p=captures/f'run{n:02}'/name; raw=p.with_suffix('.pixels').read_bytes();meta=json.loads(p.with_suffix('.json').read_text())
        rgb=bytearray()
        for (v,) in struct.iter_unpack('<H',raw):rgb.extend(((v&31)*255//31,((v>>5)&31)*255//31,((v>>10)&31)*255//31))
        with Image.open(p.with_suffix('.png')) as im:
            need(im.size==(meta['width'],meta['height']) and im.convert('RGB').tobytes()==rgb,'Viewed PNG differs from raw capture')
        render_checks.append({'run':f'run{n:02}','capture':name,'pixels_sha256':sha(raw),'png_matches_raw':True})
    # Exercise milestone gates with real events; no captured source is mutated.
    negative=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,FileNotFoundError,KeyError,json.JSONDecodeError): negative.append({'case':name,'rejected':True});return
        raise ValueError('Negative control accepted: '+name)
    for n,specs in [(8,f.TITLE_MILESTONES),(9,f.LOOP_MILESTONES)]:
        for target in specs:
            label,frame,kind,pc,op=target
            index=next(i for i,e in enumerate(logs[n]) if (e['frame'],e['kind'],e['vm_argument_pc'],e['vm_opcode'])==(frame,kind,pc,op))
            for action in ('missing','duplicate','wrong_pointer','wrong_opcode'):
                es=copy.deepcopy(logs[n])
                if action=='missing':del es[index]
                elif action=='duplicate':es.insert(index,copy.deepcopy(es[index]))
                elif action=='wrong_pointer':es[index]['vm_argument_pc']-=1
                else:es[index]['vm_opcode']^=1
                reject(label+'_'+action,lambda es=es,specs=specs:f.ordered_milestones(es,specs))
    for n in range(1,12):
        es=logs[n]
        reject(f'run{n:02}_missing_complete',lambda es=es,n=n:f.validate_events(es[:-1],es[-1]['frame'],n!=1))
    es=copy.deepcopy(logs[8]);i=next(i for i,e in enumerate(es) if e['frame']==322 and e['vm_opcode']==0x76);j=next(i for i,e in enumerate(es) if e['frame']==322 and e['vm_opcode']==0x69)
    es[i],es[j]=es[j],es[i]
    reject('same_frame_display_wait_reversed',lambda:f.ordered_milestones(es,f.TITLE_MILESTONES))
    # Full producer validator failures via in-memory read substitutions, retaining original pins.
    real_rb=Path.read_bytes;real_rt=Path.read_text
    cases=[('EXE_modified',inputs/'extracted/boot.exe','bytes'),('scenario_modified',inputs/'extracted/SCEDATA.BIN','bytes'),
           ('event_stream_modified',captures/'run08/events.jsonl','bytes'),('observer_modified',public/'observe_phase_v2.lua','bytes'),
           ('title_snapshot_modified',captures/'run10/final.snapshot','bytes'),('empty_card_modified',captures/'run09/new-card1.mcd','bytes'),
           ('restore_pixels_modified',captures/'run11/initial.pixels','bytes'),('background_pixels_modified',captures/'run08/frame-0150.pixels','bytes'),
           ('title_pixels_modified',captures/'run08/frame-0450.pixels','bytes'),('capture_missing',captures/'run08/frame-0150.pixels','missing'),
           ('terminal_metadata_wrong_frame',captures/'run11/final.json','text')]
    for label,path,mode in cases:
        path=path.resolve()
        def rb(p):
            if p.resolve()==path:
                if mode=='missing':raise FileNotFoundError('Synthetic absent capture')
                if mode=='bytes':
                    b=real_rb(p);return bytes([b[0]^1])+b[1:]
            return real_rb(p)
        def rt(p,*a,**kw):
            s=real_rt(p,*a,**kw)
            if p.resolve()==path and mode=='text':
                x=json.loads(s);x['frame']+=1;return json.dumps(x)
            return s
        with patch.object(Path,'read_bytes',rb),patch.object(Path,'read_text',rt):
            reject(label,lambda:f.inspect(inputs/'extracted/boot.exe',inputs/'extracted/SCEDATA.BIN',captures,public))
    actual=f.inspect(inputs/'extracted/boot.exe',inputs/'extracted/SCEDATA.BIN',captures,public)
    ram=f.snapshot_ram((captures/'run10/final.snapshot').read_bytes())
    pointer=0x801c177f
    displacement=int.from_bytes(ram[(pointer&0x1fffff)+8:(pointer&0x1fffff)+10],'little',signed=True)
    need(pointer+8+displacement==0x801c1790,'Title job data pointer differs')
    need(json.loads(json.dumps(actual))==json.loads((public/'evidence.json').read_text()),'Actual evidence differs')
    need(file_sha(public/'run_phase.py')==file_sha(prior/'run_phase.py'),'Established runner differs')
    after={n:file_sha(inputs/n) for n in before};need(before==after,'Source changed during audit')
    return {'status':'PASS','scope':'Independent read-only saved-evidence audit; no game runs, installations or input writes',
        'public_files':expected,'allowlist_count':14,'source_unchanged':True,'input_hashes':before,
        'disc_extents_match_extracted_inputs':True,'consumer_gate_count':len(gates),'signed_transfers':relative,'title_job_data_pointer':'0x801c1790',
        'observer_versions_and_runs':runs,'cpu_pc_vs_vm_argument_pointer_distinguished':True,
        'map_load_boundary':{'run':7,'frame':1442,'selector':1,'map_field':27},'roster_records_before_title':9,
        'rendered_capture_checks':render_checks,'negative_controls':negative,'negative_control_count':len(negative),
        'v3_stop_error_disclosed':True,'v4_stop_not_observed':True,'v5_next_vsync_stop_verified':True,
        'replay_matches':actual['replay_matches'],'observation_totals':actual['observation_totals'],
        'limitations':['One first-episode path only','No GPU renderer breakpoint, all-sound audit or waveform listening',
         'Map command-loop setup is not a unique hardware-input enable flag','Visual verification is independent review, not automatic scene classification']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('public','captures','inputs','prior','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();need(not os.path.lexists(a.output),'Output must be new, including no symlink')
    out=a.output.resolve()
    need(not any(root.resolve()==out or root.resolve() in out.parents for root in (a.public,a.captures,a.inputs,a.prior)), 'Output must be outside protected inputs')
    result=audit(a.public,a.captures,a.inputs,a.prior)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x') as f:json.dump(result,f,indent=2,ensure_ascii=False);f.write('\n')
    print('PASS: independent F saved-evidence review; '+str(result['negative_control_count'])+' negative controls rejected')
if __name__=='__main__':main()
