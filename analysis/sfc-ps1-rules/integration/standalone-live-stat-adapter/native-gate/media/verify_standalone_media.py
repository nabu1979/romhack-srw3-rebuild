# SPDX-License-Identifier: MIT
"""Independent fixed-plan verifier. Does not import builder or trust patch maps.

Reconstructs every changed raw sector from the fixed file/metadata contract and
independent pinned bitwise CRC/long-division Reed-Solomon implementation.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, struct, sys
HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent
MEDIA=WORK/'repo-candidate/analysis/sfc-ps1-rules/integration/gm-native-diagnostic/media/pinned'
RAW, DATA, IMAGE_SIZE = 2352, 2048, 579191760
OLD_SIZE, NEW_SIZE = 1230848, 1232896
LOAD, START, END = 0x80010000, 0x8007b598, 0x8007bc0c
BOOT, OLD_SYSTEM, NEW_SYSTEM = 230042, 230643, 232455
PINS={
 'exe':'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
 'bin':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7',
 'cue':'20a837649d603c305ecdaca045c6a7d8e796f500880d5030a8e931ae8d147090',
 'main':'7c77648f34915a330c09fa999e98a4c304a7a33f4034014311872a576c1749e3',
 'external':'b9dbab6c6ef50dfb4a435adf6dab1a6cae8b962596c9754691e0808b1e3f220c',
 'bootstrap':'52b6d43463d75e19e3085d7e0bd713a3bb3bbe3e4d284668e6e5b23cf0a6a314'}


def need(ok,why):
    if not ok:raise ValueError(why)

def sha(data):return hashlib.sha256(data).hexdigest()
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def helpers():
    need(sys.dont_write_bytecode,'Use -B')
    need(digest(MEDIA/'patch_disc.py')=='250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b','Pinned reader')
    need(digest(MEDIA/'test_patch_disc.py')=='fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42','Pinned independent parity')
    d=module(MEDIA/'patch_disc.py','patch_disc');r=module(MEDIA/'test_patch_disc.py','independent_sector_reference');return d,r


def differences(old,new):
    need(len(old)==len(new),'Equal-length diff required')
    return [i for i,(a,b) in enumerate(zip(old,new)) if a!=b]


def verify_exe(old,new):
    need(len(old)==OLD_SIZE and sha(old)==PINS['exe'],'Original EXE identity')
    need(len(new)==NEW_SIZE and new[:8]==b'PS-X EXE','Candidate EXE geometry')
    need(struct.unpack_from('<I',new,0x10)[0]==0x8013c000,'Entry')
    need(struct.unpack_from('<II',new,0x18)==(LOAD,0x12c800),'Load address/payload size')
    main=(START-LOAD+2048,END-LOAD+2048);site=0x800542c8-LOAD+2048
    allowed=[(0x10,0x14),(0x1c,0x20),(site,site+4),main]
    changed=differences(old,new[:OLD_SIZE])
    need(all(any(a<=i<b for a,b in allowed) for i in changed),'EXE diff outside allowed spans')
    need(sha(new[main[0]:main[1]])==PINS['main'],'Main span pin')
    word=struct.unpack_from('<I',new,site)[0];original=struct.unpack_from('<I',old,site)[0]
    need((word&0xffff0000)==(original&0xffff0000) and word>>26==9 and word&0xffff==0xdcb0,'Only expected ADDIU lower operand')
    high=struct.unpack_from('<I',new,site-4)[0]&0xffff
    lower=(word&0xffff)-65536
    need(((high<<16)+lower+4)&0xffffffff==0x8015dcb4,'Signed heap base')
    delay=0x80054304-LOAD+2048
    need(new[delay:delay+4]==old[delay:delay+4],'Original ADDI +4 retained')
    after=0x80054308-LOAD+2048
    need(new[after:main[0]]==old[after:main[0]],'Original post-heap prefix retained')
    need(new[main[1]:OLD_SIZE]==old[main[1]:],'Original post-function suffix retained')
    carrier=new[OLD_SIZE:]
    need(sha(carrier[:76])==PINS['bootstrap'],'Bootstrap pin')
    need(not any(carrier[76:128]),'Bootstrap slot padding')
    need(sha(carrier[128:960])==PINS['external'],'External pin')
    need(not any(carrier[960:]),'Carrier tail padding')
    return {'passed':True,'original_sha256':sha(old),'candidate_sha256':sha(new),'changed_bytes_before_append':len(changed),
            'allowed_existing_file_spans':allowed,'changed_existing_file_offsets':changed,'appended_bytes':2048,
            'heap_base':hex(0x8015dcb4),'heap_size':hex(0x9a350),'heap_end':hex(0x801f8004),
            'unapproved_original_bytes_identical':True,'original_delay_and_post_heap_instructions_retained':True,
            'bootstrap_slot_padding_bytes':52,'carrier_tail_zero_bytes':1088}


def verify_cue(old,new):
    need(sha(old)==PINS['cue'],'Original CUE identity')
    oldlines=old.splitlines(keepends=True);newlines=new.splitlines(keepends=True)
    need(oldlines[0]==b'FILE "ps1-original.bin" BINARY\n','Original FILE line')
    need(newlines[0]==b'FILE "srw3-standalone-adapter.bin" BINARY\n' and newlines[1:]==oldlines[1:],'Only fixed CUE basename may change')
    return {'only_file_basename_changed':True,'tracks_indices_pregap_text_identical':True,'sha256':sha(new)}


def verify_root(old,new):
    need(len(old)==len(new)==2048,'Root payload size')
    pos=0;fields={};seen=set()
    while pos<2048 and old[pos]:
        n=old[pos];need(n>=34 and n%2==0 and pos+n<=2048,'Original record geometry')
        namelen=old[pos+32];name=old[pos+33:pos+33+namelen]
        need(name not in seen,'Root duplicate');seen.add(name)
        if name==b'SLPS_025.30;1':fields['boot_size']=(pos+10,NEW_SIZE)
        if name==b'SYSTEM.CNF;1':fields['system_lba']=(pos+2,NEW_SYSTEM)
        pos+=n
    need(set(fields)=={'boot_size','system_lba'},'Two original root targets')
    allowed=set()
    for offset,value in fields.values():
        need(int.from_bytes(new[offset:offset+4],'little')==value and int.from_bytes(new[offset+4:offset+8],'big')==value,'Both endian new root field')
        allowed.update(range(offset,offset+8))
    need(set(differences(old,new))<=allowed,'Root changes outside two fields')
    return {name:{'offset':offset,'value':value} for name,(offset,value) in fields.items()}


def inventory(f,d):
    # Candidate inventory walker deliberately avoids the old helper's pinned BOOT-size check.
    pvd=d.payload(f,16,2048);root=d.record(pvd[156:156+pvd[156]])
    entries={};visited=set()
    def walk(e,prefix):
        key=(e['lba'],e['size']);need(key not in visited,'Directory alias');visited.add(key)
        rows=d.directory_records(d.payload(f,*key));need(rows[0]['id']==b'\0' and rows[1]['id']==b'\1','Dot entries')
        for row in rows[2:]:
            name=row['id'].decode('ascii');name=name if row['directory'] else name.removesuffix(';1')
            full=prefix+name;need(full not in entries,'Duplicate ISO name');entries[full]=row
            if row['directory']:walk(row,full+'/')
    walk(root,'');return entries


def check_sector(old,new,lba,expected_payload,expected_mode,reference):
    need(new==reference.reference_sector(lba,expected_payload,expected_mode),'Independent raw sector payload/subheader/EDC/P/Q mismatch at '+str(lba))
    need(new[:18]==old[:18] and new[19:22]==old[19:22] and new[23:24]==old[23:24],'Non-submode header edit')
    return sum(a!=b for a,b in zip(old,new))


def compare_streams(src,dst,expected,reference,total_sectors):
    need(type(total_sectors) is int and total_sectors>0,'Positive image sector count')
    need(all(type(k) is int and 0<=k<total_sectors for k in expected),'Expected sector inside image')
    changed=[];byte_counts={};oldhash=hashlib.sha256();newhash=hashlib.sha256()
    src.seek(0);dst.seek(0)
    for lba in range(total_sectors):
        a=src.read(RAW);b=dst.read(RAW);need(len(a)==len(b)==RAW,'Truncated media')
        oldhash.update(a);newhash.update(b)
        if lba in expected:
            payload,mode=expected[lba]
            byte_counts[lba]=check_sector(a,b,lba,payload,mode,reference)
            need(a!=b,'Declared fixed-plan sector unchanged');changed.append(lba)
        else:need(a==b,'Undeclared raw image change at '+str(lba))
    need(not src.read(1) and not dst.read(1),'Trailing media bytes')
    need(changed==sorted(expected),'Full-image exact changed-sector set')
    return {'changed_sectors':changed,'changed_raw_bytes_per_sector':byte_counts,
            'original_sha256':oldhash.hexdigest(),'candidate_sha256':newhash.hexdigest()}


def verify_media(original_path,candidate_path,original_exe,candidate_exe,original_cue,candidate_cue):
    d,reference=helpers();old=Path(original_exe).read_bytes();new=Path(candidate_exe).read_bytes()
    exe=verify_exe(old,new);cue=verify_cue(Path(original_cue).read_bytes(),Path(candidate_cue).read_bytes())
    need(Path(original_path).stat().st_size==Path(candidate_path).stat().st_size==IMAGE_SIZE,'Image sizes')
    changed=[];byte_counts={};oldhash=hashlib.sha256();newhash=hashlib.sha256()
    with d.read_regular(original_path) as src,d.read_regular(candidate_path) as dst:
        original_fp=d.fingerprint(src);candidate_fp=d.fingerprint(dst)
        original_entries=d.iso_entries(src,set());candidate_entries=inventory(dst,d)
        need(len(original_entries)==len(candidate_entries)==25 and set(original_entries)==set(candidate_entries),'Unchanged 25-entry inventory')
        for name,e in original_entries.items():
            expected=dict(e)
            if name=='SLPS_025.30':expected['size']=NEW_SIZE
            elif name=='SYSTEM.CNF':expected['lba']=NEW_SYSTEM
            need(candidate_entries[name]==expected,'Unapproved ISO entry edit '+name)
        need((original_entries['SYSTEM.CNF']['lba'],original_entries['SYSTEM.CNF']['size'])==(OLD_SYSTEM,61),'Original SYSTEM extent')
        root_before=d.payload(src,22,2048);root_after=d.payload(dst,22,2048);root_proof=verify_root(root_before,root_after)
        sysdata=d.payload(src,OLD_SYSTEM,2048)
        need(sha(sysdata[:61])=='0480f482dba3c8f59f2f570924cb5e7328a35fd99e9c3c04eea46950fba8272c' and not any(sysdata[61:]),'SYSTEM61/padding')
        need(d.read_sector(src,NEW_SYSTEM)==reference.reference_sector(NEW_SYSTEM,bytes(2048),0),'Fixed original zero padding')
        expected={22:(root_after,d.read_sector(src,22)[18]),NEW_SYSTEM:(sysdata,0x89)}
        for off in range(0,NEW_SIZE,2048):
            lba=BOOT+off//2048
            if off>=OLD_SIZE or old[off:off+2048]!=new[off:off+2048] or lba==OLD_SYSTEM-1:
                mode=8 if lba==OLD_SYSTEM-1 else 0x89 if lba==OLD_SYSTEM else d.read_sector(src,lba)[18]
                expected[lba]=(new[off:off+2048],mode)
        need(d.read_sector(src,OLD_SYSTEM-1)[18]==0x89,'Old BOOT EOF flag')
        for name,e in original_entries.items():
            if name not in ('SLPS_025.30','SYSTEM.CNF'):
                need(not set(range(e['lba'],e['lba']+(e['size']+2047)//2048))&set(expected),'Other ISO extent overlaps any patch')
        stream_proof=compare_streams(src,dst,expected,reference,IMAGE_SIZE//RAW)
        changed=stream_proof['changed_sectors'];byte_counts=stream_proof['changed_raw_bytes_per_sector']
        oldhash_value=stream_proof['original_sha256'];newhash_value=stream_proof['candidate_sha256']
        need(oldhash_value==PINS['bin'],'Original full image hash')
        need(d.payload(src,BOOT,OLD_SIZE)==old,'Embedded original EXE')
        need(d.payload(dst,BOOT,NEW_SIZE)==new,'Embedded candidate EXE')
        need(d.payload(dst,NEW_SYSTEM,61)==sysdata[:61],'Relocated SYSTEM61 content')
        need(d.fingerprint(src)==original_fp and d.fingerprint(dst)==candidate_fp,'Read-only media fingerprints unchanged')
    return {'schema':'srw3-standalone-independent-media-verification-v1','passed':True,
            'original_bin_sha256':oldhash_value,'candidate_bin_sha256':newhash_value,
            'candidate_exe_sha256':exe['candidate_sha256'],'candidate_cue_sha256':cue['sha256'],
            'full_image_sectors_compared':IMAGE_SIZE//RAW,'changed_sectors':changed,'changed_raw_bytes_per_sector':byte_counts,
            'independent_raw_sector_reference_pass':True,'all_undeclared_image_bytes_identical':True,
            'root_fields':root_proof,'other_iso_entries_unchanged':23,'all_other_extents_and_path_tables_unchanged':True,
            'track_boundaries_unchanged':True,'pregap_audio_raw_bytes_identical':True,
            'boot_sectors_before':601,'boot_sectors_after':602,'boot_lba':BOOT,'system_lba_before':OLD_SYSTEM,'system_lba_after':NEW_SYSTEM,
            'old_boot_eof_mode_before':137,'old_boot_eof_mode_after':8,'new_boot_eof_mode':137,
            'system_bytes':61,'z_smap_lba_unchanged':230644,'cue':cue,'game_runs':0,'native_runs':0}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidate_dir',type=Path);a=p.parse_args()
    inputs=WORK/'private/inputs';out=a.candidate_dir
    print(json.dumps(verify_media(inputs/'ps1-original.bin',out/'srw3-standalone-adapter.bin',inputs/'ps1-original.exe',out/'boot.exe',inputs/'ps1-original.cue',out/'srw3-standalone-adapter.cue'),indent=2,sort_keys=True))
