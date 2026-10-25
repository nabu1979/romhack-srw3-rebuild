# SPDX-License-Identifier: MIT
"""Fresh-copy wrapper/resident/MAP-bank ISO builder. No original media writes.

Input code/layout manifest must be provided by the integrated resident builder;
this file does not infer hook locations or authorize an unreviewed layout.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import resident_loader as loader

ROOT=Path(__file__).resolve().parents[2]
RAW,DATA=2352,2048
DISC_SHA='fba8015bf57cd41f214300d2f56976f1e8a811bc1ccc65d18516a883f49f097f'
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
MAP_SHA='77adaac8dac57fc89dd36d74dfbdb856a16b45acbc9f7dde3545402d281106b2'
# Extents are constructed from the reviewed payload size, never guessed at run time.

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mod(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m
def dependencies():
    p=mod(ROOT/'opening-telop/native-disc-patch/patch_disc.py','patch_disc')
    ref=mod(ROOT/'opening-telop/native-disc-patch/test_patch_disc.py','sector_reference')
    m=mod(ROOT/'battle-skip/native-build/media/public/build_media.py','old_iso_helpers')
    pro=mod(ROOT/'opening-telop/chd-six-update/patch.py','prologue_six')
    kai=mod(ROOT/'kai-spirit/patch.py','kai_spirit')
    return p,ref,m,pro,kai
def write_new(path,b):
    with path.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())

def directory_replace(data,name,lba,size,p,m):
    out=bytearray(data);at=0;found=0
    while at<len(data):
        n=data[at]
        if not n:at=(at//DATA+1)*DATA;continue
        row=p.record(data[at:at+n])
        if row['id']==name:
            need(not row['directory'],'File record only')
            out[at+2:at+10]=m.both(lba);out[at+10:at+18]=m.both(size);found+=1
        at+=n
    need(found==1,'One exact directory record')
    return bytes(out)

def build(image,cue,resident,manifest,output=None):
    p,ref,m,pro,kai=dependencies()
    source_paths=[Path(__file__),Path(loader.__file__),Path(p.__file__),Path(ref.__file__),Path(m.__file__),Path(pro.__file__),Path(kai.__file__)]
    source_hashes={str(path.resolve()):sha(path.read_bytes()) for path in source_paths}
    image=m.canonical(image);cue=m.canonical(cue)
    resident=bytes(resident)
    need(manifest['schema']=='srw-chd-resident-loader-input-v1','Integration manifest schema')
    need(manifest['base_boot_sha256']==BOOT_SHA,'Original BOOT identity')
    base=manifest['resident_base'];end=manifest['resident_end']
    need(len(resident)==end-base and sha(resident)==manifest['resident_sha256'],'Reviewed resident payload')
    need(manifest['layout_reviewed'] is True,'Layout source review required before integration')
    extents={'WRAP.EXE':(232456,38912),'SKIP.BIN':(232475,len(resident))}
    allocation_end=232475+(len(resident)+DATA-1)//DATA
    need(allocation_end<=232604,'New allocation ends before preserved parity exception')
    patches=[tuple(x) for x in manifest['patches']]
    need(base==0x80200000 and 0x80200000<end<=0x80210000 and manifest['heap_unchanged'] is True,'Expanded RAM only, original heap untouched')
    need(not ({x[0] for x in patches} & {x[0] for x in pro.CHANGES}),'Prologue media patch cannot overlap runtime hooks')
    with m.read_regular(image) as f:
        identity=m.fingerprint(f);need(identity[2]==m.IMAGE_SIZE and m.hash_file(f)==DISC_SHA,'Exact original BIN')
        entries=m.inventory(f,p);need(len(entries)==25,'Known original inventory')
        boot=m.read_file(f,entries['SLPS_025.30']);need(sha(boot)==BOOT_SHA,'Original BOOT')
        need(sha(m.read_file(f,entries['THIRD/MAP_EFF.BIN']))==MAP_SHA,'Original MAP file remains unchanged')
        patched_boot=kai.patch_boot(pro.patch_boot(boot))
        kai_address=0x80010000+kai.OFFSET-2048
        need(not any(a<=kai_address<a+4 for a,_,_ in patches),'Kai field cannot overlap runtime hooks')
        contract=loader.make_contract(patched_boot,sha(patched_boot),resident,patches,base,end,manifest.get('init_entry'))
        gen=loader.generate(contract,target_name='SLPS_025.30;1');wrapper=gen['exe']
        need(len(wrapper)==38912,'Wrapper and explicit low-RAM staging allocation')
        m.no_allocation_overlap(entries,232456,allocation_end)
        # Existing helper root-editor is parameterized only for the two new root files.
        m.NEW_EXTENTS={k:v for k,v in extents.items() if '/' not in k}
        system=m.edit_system(m.read_file(f,entries['SYSTEM.CNF']))
        payloads={22:m.edit_root(p.validate_sector(m.sector(f,22),22),p.record,len(system)),232455:system.ljust(DATA,b'\0')}
        blobs={'WRAP.EXE':wrapper,'SKIP.BIN':resident,'SLPS_025.30':patched_boot}
        boot_row=entries['SLPS_025.30']
        for i in range((len(boot)+DATA-1)//DATA):
            before=boot[i*DATA:(i+1)*DATA];after=patched_boot[i*DATA:(i+1)*DATA]
            if before!=after:
                lba=boot_row['lba']+i
                original_payload=p.validate_sector(m.sector(f,lba),lba)
                payloads[lba]=after+original_payload[len(after):]
        for name,(start,size) in extents.items():
            need(len(blobs[name])==size,'Exact new extent length')
            for i in range((size+DATA-1)//DATA):payloads[start+i]=blobs[name][i*DATA:(i+1)*DATA].ljust(DATA,b'\0')
        changed={};rollback={}
        ends={start+(size+DATA-1)//DATA-1 for start,size in extents.values()}
        for lba,data in sorted(payloads.items()):
            old=m.sector(f,lba);new=bytearray(old)
            if 232456<=lba<allocation_end:
                need(old[:12]==p.SYNC and old[12:15]==p.address(lba) and old[15]==2,'Free sector geometry')
                need(not any(old[16:2072]) and p.regenerated(old)==old,'Zero unowned sector and valid parity')
                mode=0x89 if lba in ends else 0x08;new[16:24]=bytes([0,0,mode,0])*2
            else:p.validate_sector(old,lba);mode=old[18]
            new[24:2072]=data;new=p.regenerated(new)
            need(new==ref.reference_sector(lba,data,mode),'Independent EDC/ECC')
            need(new!=old,'Planned change is nonempty');changed[lba]=new;rollback[lba]=old
        original_files={n:m.file_hashes(f,row) for n,row in entries.items()}
        report={'schema':'srw-kai-chd-resident-media-v1','executed':False,'base_disc_sha256':DISC_SHA,
                'base_boot_sha256':BOOT_SHA,'resident_sha256':sha(resident),'map_sha256':MAP_SHA,'media_boot_sha256':sha(patched_boot),
                'wrapper_sha256':sha(wrapper),'wrapper_code_data_bytes':gen['code_data_bytes'],
                'loader_contract':contract,'loader_labels':gen['labels'],'new_extents':extents,
                'planned_changed_lbas':sorted(changed),'runtime_verified':False,
                'short_resident_read_falls_back_to_prologue_boot':True,'two_mib_probe_fallback_skips_core_open':True,'core_bios_read_low_staging_only':True,'cpu_copy_destination_crc_checked':True,'short_original_boot_read_stops':True}
        if output is not None:
            dest=m.canonical(output);need('private' in dest.parts and not os.path.lexists(dest),'Fresh private output')
            dest.mkdir(parents=True,mode=0o700)
            out=dest/'SRW3_UI_20261013.bin';f.seek(0)
            with out.open('xb') as o:
                for lba in range(m.VOLUME):
                    old=f.read(RAW);need(len(old)==RAW,'Source full read');o.write(changed.get(lba,old))
                o.flush();os.fsync(o.fileno())
            cue_bytes=cue.read_bytes();need(b'"SRW3_UI_20261013.bin"' in cue_bytes,'CUE filename matches fresh BIN')
            write_new(dest/cue.name,cue_bytes)
            diff=[];rolled=hashlib.sha256()
            with m.read_regular(out) as c:
                f.seek(0)
                for lba in range(m.VOLUME):
                    old=f.read(RAW);new=c.read(RAW);need(len(new)==RAW,'Candidate complete readback')
                    if new!=old:need(new==changed.get(lba),'Exact changed-sector allowlist');diff.append(lba)
                    rolled.update(rollback.get(lba,new))
                need(diff==sorted(changed) and rolled.hexdigest()==DISC_SHA,'Full diff and inverse rollback hash')
                post=m.inventory(c,p)
                expected=dict(entries);expected['SYSTEM.CNF']=dict(entries['SYSTEM.CNF'],size=len(system))
                for n,(l,z) in extents.items():expected[n]=dict(lba=l,size=z,directory=False)
                need(post==expected,'Complete ISO inventory roundtrip')
                for n in entries:
                    if n not in ('SYSTEM.CNF','SLPS_025.30'):
                        need(m.file_hashes(c,post[n])==original_files[n],'Original carrier unchanged: '+n)
                for n,b in blobs.items():need(m.read_file(c,post[n])==b,'Payload readback: '+n)
                report['candidate_disc_sha256']=m.hash_file(c)
            write_new(dest/'rollback-sectors.bin',b''.join(rollback[k] for k in sorted(rollback)))
            report.update(executed=True,actual_changed_lbas=diff,inverse_rollback_sha256=rolled.hexdigest(),all_other_sectors_identical=True)
            report['rollback_sectors_sha256']=sha(b''.join(rollback[k] for k in sorted(rollback)))
        need(m.fingerprint(f)==identity and m.hash_file(f)==DISC_SHA,'Original BIN unchanged')
        need(all(sha(Path(path).read_bytes())==digest for path,digest in source_hashes.items()),'Builder/source unchanged')
        report['source_sha256']=source_hashes
        report['input_manifest_canonical_sha256']=sha(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode())
        report['original_unchanged']=True
        if output is not None:write_new(dest/'MANIFEST.json',(json.dumps(report,indent=2)+'\n').encode())
        return report
