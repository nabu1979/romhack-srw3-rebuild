# SPDX-License-Identifier: MIT
"""Derived shifted-owner reduced-v2 native-square candidate media builder.

The default is a read-only dry run. --execute requires a fresh unaliased output
directory below this task's private directory. No emulator, network, installation,
original input write, or original asset is included in this source.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
MEDIA = HERE.parent
ROOT = HERE.parents[3]
PRIOR_MEDIA = ROOT/'battle-skip/native-build/media'
CORE_DIR = MEDIA/'private'
RAW, DATA = 2352, 2048
IMAGE_SIZE, VOLUME, TRACK_END = 579191760, 246255, 232605
BOOT_NAME = 'SLPS_025.30'
BOOT_SHA = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
DISC_SHA = 'fba8015bf57cd41f214300d2f56976f1e8a811bc1ccc65d18516a883f49f097f'
CUE_SHA = '461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0'
CORE_SHA = '1ed7e941fba63cfb3a134243803eb2bec59dc23bdaa6f9cf376c1e2e94526369'
MANIFEST_SHA = 'f28f2a28603ff0395b4d6b6fa6b88bf430f6febd8cb26232fea5c13910dcda48'
NEW_EXTENTS = {'WRAP.EXE': (232456, 6144), 'SKIP.BIN': (232459, 4096)}
EXPECTED_DIFF = {22, 232455, 232456, 232457, 232458, 232459, 232460}
FULL_DISC_SHA = '5202bac6c1bad92f714d5320f1f17f48f13f1e57b5f15a59f48786da5fb462a1'
FULL_WRAPPER_SHA = '7170034c98b618e92fb81bbc6f631b4d636305047db56424278b79f880dc13bc'
REDUCED_WRAPPER_SHA = 'b290fd7faee11de08eedaa6c4bfaa5bf2e04e5cf9135cf9465dcb4d5633fff7b'
PRIOR_DISC_SHA = 'ec08e5a826a16582c7faa33c8dbeb55bd4cfa763376c5790aa4fdf144ada9ada'
PRIOR_MANIFEST_SHA = '42a26a707c332a5224f8d541dcaa146e36fbfe4c131e1e1496d33a1c2afd0d43'
PRIOR_ALLOWED_EXTENTS = set(range(232456,232461))
SHIFTED_FULL_WRAPPER_SHA = 'e1bc4b794af62032111bd718ac3f0ced942486d284e739471d038da73c759b3c'
SHIFTED_WRAPPER_SHA = '79b4b7cf05ecc25094859efef5b2b0fbbd45b38f9ea12e903c3fc856e0894363'
# Exact old-to-new difference is computed from bytes, never the old one-sector rule.
FROZEN_PRIOR = {
    'public/build_media.py':'d94f0bc2a498738b572f4411da3aca3bf7e19cabe2438aaac6087ab81ec21fe0',
    'public/test_media.py':'808c7b0cf217af15038e1c7ab9eebe701a1d93c236de0a1b86aa061b28efc20b',
    'public/REPORT_ja.md':'469d55eb0300a817bd855be7b2968f1f66f04200b10523be1f83b968e6dbe5a2',
    'public/evidence.json':'925153c9b6e20eda2b98891b401b8fdc640f63b3a76d6e474201e6cbf2b5fd24',
    'public/SHA256SUMS.json':'fd785379ba42c0da17a36c2210f21db0975f8735b4a3579127546440fe4d891a',
    'private/build-01/srw3.bin':FULL_DISC_SHA,
    'private/build-01/srw3.cue':CUE_SHA,
    'private/build-01/WRAP.EXE':FULL_WRAPPER_SHA,
    'private/build-01/SKIP.BIN':'9754cb2878f8e34cd28293096d019ca7c9e73f562a17d92a64bebbba141629bf',
    'private/build-01/manifest.json':'d6d8dbb98bb0cad3b3f16f69dbb061ad203cd6ec304bfec5dab5bed9763c599b',
}
SOURCE_PINS = {
    'patch_disc': ('opening-telop/native-disc-patch/patch_disc.py',
        '250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b'),
    'test_patch_disc': ('opening-telop/native-disc-patch/test_patch_disc.py',
        'fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42'),
    'native_inspector': ('episode-title/index-cache-native-plan/public/inspect_native_plan.py',
        'd4fb1cbb3a3f71cf4e78a9a0893b72b26a9add39bcc75bd3307f43c3a2298b31'),
    'native_loader': ('battle-skip/native-build/shifted-layout/public/loader.py',
        '8e89d92b91c8ec234905d9b7d2959dc44ee16be8c5a9931be5bcf8383578cd10'),
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(path):
    path = Path(os.path.abspath(path))
    need(path.resolve() == path, 'Symlink/alias path refused')
    return path


def read_regular(path):
    path = canonical(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        need(stat.S_ISREG(os.fstat(fd).st_mode), 'Input must be regular file')
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def fingerprint(f):
    s = os.fstat(f.fileno())
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def hash_file(f):
    f.seek(0)
    h = hashlib.sha256()
    for block in iter(lambda: f.read(1 << 20), b''):
        h.update(block)
    return h.hexdigest()


def pinned_bytes(path, digest):
    with read_regular(path) as f:
        before = fingerprint(f)
        result = f.read()
        need(sha(result) == digest and fingerprint(f) == before, 'Pinned input identity')
    return result


def frozen_prior():
    pinned_bytes(PRIOR_MEDIA/'private/build-02/manifest.json',PRIOR_MANIFEST_SHA)
    pinned_bytes(PRIOR_MEDIA/'private/build-02/WRAP.EXE',REDUCED_WRAPPER_SHA)
    pinned_bytes(PRIOR_MEDIA/'private/build-02/SKIP.BIN','9754cb2878f8e34cd28293096d019ca7c9e73f562a17d92a64bebbba141629bf')
    pinned_bytes(PRIOR_MEDIA/'private/build-02/srw3.cue',CUE_SHA)
    with read_regular(PRIOR_MEDIA/'private/build-02/srw3.bin') as f:
        before=fingerprint(f);need(hash_file(f)==PRIOR_DISC_SHA and fingerprint(f)==before,'Frozen build-02 complete SHA')
    for rel,digest in FROZEN_PRIOR.items():
        with read_regular(PRIOR_MEDIA/rel) as f:
            before=fingerprint(f)
            need(hash_file(f)==digest and fingerprint(f)==before,'Frozen full artifact unchanged: '+rel)
    pinned_bytes(ROOT/'battle-skip/native-build/loader/public/loader.py',
        '67984cff2599ceb204202075b3cf2c979509873301028ca95fe719c6fab325b5')
    pinned_bytes(ROOT/'battle-skip/native-build/boot-guard/public/loader.py',
        '650d8699ee106d95a5986b1fb8ad4b99b2dd9fa01d315e7cbd4a8f1d6dab5e4f')


def validate_reduced_branches(g, loader):
    labels,rows=g['labels'],g['rows']
    def branches(begin,end,s,t):
        found=[]
        for row in rows:
            w=row['word']
            if begin<=row['pc']<end and w>>26==5 and (w>>21)&31==loader.R[s] and (w>>16)&31==loader.R[t]:
                imm=w&65535;imm=imm-65536 if imm&32768 else imm
                found.append(row['pc']+4+4*imm)
        return found
    for begin,end in [('target_preimage_loop','target_preimage_verified'),('preimage_loop','preimage_verified')]:
        need(branches(labels[begin],labels[end],'t1','t2')==[labels['target_stop']], 'Both preimage mismatches stop before target entry')
    need(labels['target_body_read']<labels['target_preimage_begin']<labels['target_preimage_verified']<labels['target_valid'], 'Early gate before helper I/O/fallback')
    need(labels['aux_validated']<labels['preimage_loop']<labels['preimage_verified']<labels['state_init']<labels['publish'], 'Second gate before init/publication')
    need(labels['fallback'] in branches(labels['target_valid'],labels['aux_crc_begin'],'t7','zero'), 'Missing helper follows fallback')
    need(branches(labels['target_valid'],labels['aux_crc_begin'],'s1','t7')==[labels['fallback']], 'Short/failed helper read follows fallback')
    need(branches(labels['aux_crc_end'],labels['aux_validated'],'v0','t7')==[labels['fallback']], 'Bad helper CRC follows fallback')
    need(labels['fallback']+12==labels['handoff'], 'Helper fallback falls through into context handoff')
    jump=next(r['word']for r in rows if r['pc']==labels['handoff_jump'])
    need(jump>>26==2 and ((labels['handoff_jump']+4)&0xf0000000|((jump&0x3ffffff)<<2))==g['contract']['entry'], 'Restored handoff jumps to original target')
    return dict(early_preimage_mismatch_stops=True,prepublication_preimage_mismatch_stops=True,normal_target_helper_failure_fallback_preserved=True)


def compare_full(candidate, changed, contract, report):
    """Compare actual shifted bytes to frozen build-02; no old one-sector assumption."""
    prior_manifest=json.loads(pinned_bytes(PRIOR_MEDIA/'private/build-02/manifest.json',PRIOR_MANIFEST_SHA))
    old_contract=prior_manifest['loader_contract']
    for key in ('entry','gp','load','size','header_crc','body_crc','target_sha256','header_fields'):
        need(old_contract[key]==contract[key],'Preserved original target contract: '+key)
    need(old_contract['patches'][0]==list(contract['patches'][0])==[0x80124408,0x8000,0xa000],'Unchanged heap reservation patch')
    need([(r[0],r[1])for r in old_contract['patches']]==[(r[0],r[1])for r in contract['patches']],'Every target patch address and preimage unchanged')
    need(contract['init_entry']==0x801f6180 and contract['aux_sha256']==CORE_SHA,'Shifted contract identity')
    with read_regular(PRIOR_MEDIA/'private/build-02/srw3.bin') as prior:
        before=fingerprint(prior);need(hash_file(prior)==PRIOR_DISC_SHA,'Frozen build-02 disc SHA')
        expected=[lba for lba,new in sorted(changed.items()) if sector(prior,lba)!=new]
        need(expected and set(expected)<=PRIOR_ALLOWED_EXTENTS,'Prior difference confined to wrapper/helper extents')
        if candidate is not None:
            prior.seek(0);candidate.seek(0);actual=[]
            for lba in range(VOLUME):
                a,z=prior.read(RAW),candidate.read(RAW)
                need(len(a)==len(z)==RAW,'Complete prior/new readback')
                if a!=z:
                    need(lba in expected and z==changed[lba],'Exact derived prior/new sector bytes')
                    actual.append(lba)
            need(actual==expected,'Computed exact prior/new difference list')
            report['actual_build02_to_build03_changed_lbas']=actual
            report['all_other_build02_sectors_identical']=True
            report['build02_unchanged_sector_count']=VOLUME-len(actual)
        need(fingerprint(prior)==before and hash_file(prior)==PRIOR_DISC_SHA,'Frozen build-02 unchanged after comparison')
    report.update(loader_guard_mode='reduced',runtime_non_hook_body_corruption_detection=False,
        prior_build02_disc_sha256=PRIOR_DISC_SHA,prior_build02_manifest_sha256=PRIOR_MANIFEST_SHA,
        expected_build02_to_build03_changed_lbas=expected,
        heap_reservation_unchanged=True,original_patch_preimages_unchanged=True,
        omitted_runtime_body_crc_instructions=88621063,
        exact_reads_header_helper_crc_all_preimages_preserved=True,
        full_guard_candidate_preserved=True,prior_build02_preserved=True)


def sources():
    result = {}
    for name, (rel, digest) in SOURCE_PINS.items():
        path = ROOT / rel
        data = pinned_bytes(path, digest)
        mod = types.ModuleType(name)
        mod.__file__ = str(path)
        sys.modules[name] = mod
        exec(compile(data, str(path), 'exec'), mod.__dict__)
        result[name] = mod
    return result


def both(value, width=4):
    need(0 <= value < 1 << (width * 8), 'ISO integer bound')
    return value.to_bytes(width, 'little') + value.to_bytes(width, 'big')


def root_records(payload, parser):
    need(len(payload) == DATA, 'Root is exactly one sector')
    rows, p = [], 0
    while p < DATA and payload[p]:
        n = payload[p]
        need(p + n <= DATA, 'Root record boundary')
        row = payload[p:p+n]
        parser(row)
        rows.append(row)
        p += n
    need(not any(payload[p:]), 'Root spare bytes must be zero')
    need(len(rows) >= 2 and rows[0][33:34] == b'\0' and rows[1][33:34] == b'\1', 'Root dots')
    names = [r[33:33+r[32]] for r in rows[2:]]
    need(names == sorted(names) and len(names) == len(set(names)), 'Unique sorted root names')
    return rows


def new_record(name, lba, size, date):
    name = (name + ';1').encode('ascii')
    need(len(name) == 10 and len(date) == 7, 'Bounded new record')
    r = bytearray(44)
    r[0] = 44
    r[2:10], r[10:18] = both(lba), both(size)
    r[18:25] = date
    r[28:32] = both(1, 2)
    r[32], r[33:43] = len(name), name
    return bytes(r)


def edit_system(old):
    pattern = rb'(?m)^(' + re.escape(b'BOOT=cdrom:\\') + rb')SLPS_025\.30(;1\r\n)'
    need(old.count(b'BOOT=') == 1 and len(re.findall(pattern, old)) == 1, 'Exact single original BOOT declaration')
    new, count = re.subn(pattern, lambda m: m[1] + b'WRAP.EXE' + m[2], old)
    need(count == 1 and new.replace(b'WRAP.EXE', b'SLPS_025.30', 1) == old, 'BOOT-name-only change')
    need(len(new) <= DATA, 'SYSTEM remains in one sector')
    return new


def edit_root(old, parser, new_system_size):
    rows = root_records(old, parser)
    system = [r for r in rows if r[33:33+r[32]] == b'SYSTEM.CNF;1']
    need(len(system) == 1, 'One SYSTEM record')
    names = {r[33:33+r[32]] for r in rows}
    need(not ({b'WRAP.EXE;1', b'SKIP.BIN;1'} & names), 'New filenames do not already exist')
    updated = []
    for row in rows[2:]:
        if row == system[0]:
            row = row[:10] + both(new_system_size) + row[18:]
        updated.append(row)
    updated += [new_record(n, l, z, system[0][18:25]) for n, (l, z) in NEW_EXTENTS.items()]
    updated.sort(key=lambda r: r[33:33+r[32]])
    raw = b''.join(rows[:2] + updated)
    need(len(raw) <= DATA and len(updated) + 2 < 40, 'Root and reader record capacities')
    result = raw.ljust(DATA, b'\0')
    verify_root_preservation(old, result, parser, new_system_size)
    return result


def verify_root_preservation(old, new, parser, system_size):
    a, b = root_records(old, parser), root_records(new, parser)
    kept = [r for r in b if r[33:33+r[32]] not in (b'WRAP.EXE;1', b'SKIP.BIN;1')]
    need(len(kept) == len(a), 'Original root record count preserved')
    for old_row, new_row in zip(a, kept):
        expected = old_row
        if old_row[33:33+old_row[32]] == b'SYSTEM.CNF;1':
            expected = old_row[:10] + both(system_size) + old_row[18:]
        need(new_row == expected, 'Original record bytes/order preserved except SYSTEM length')


def sector(f, lba):
    need(0 <= lba < VOLUME, 'Sector inside full image')
    f.seek(lba * RAW)
    data = f.read(RAW)
    need(len(data) == RAW, 'Exact raw sector')
    return data


def inventory(f, p):
    pvd = p.validate_sector(sector(f, 16), 16)
    need(pvd[:7] == b'\1CD001\1' and p.both(pvd, 80, 4) == VOLUME, 'Pinned volume descriptor')
    need(p.both(pvd, 128, 2) == DATA and p.both(pvd, 132, 4) == 24, 'Pinned block/path-table geometry')
    need([int.from_bytes(pvd[a:a+4], order) for a, order in [(140,'little'),(144,'little'),(148,'big'),(152,'big')]] == [18,19,20,21], 'Pinned path-table owners')
    term = p.validate_sector(sector(f, 17), 17)
    need(term[:7] == b'\xffCD001\1', 'Single descriptor and terminator')
    root = p.record(pvd[156:156+pvd[156]])
    need((root['lba'], root['size'], root['directory']) == (22, DATA, True), 'Pinned root geometry')
    out, seen = {}, set()
    def walk(d, parent, prefix):
        loc = d['lba'], d['size']
        need(loc not in seen and len(seen) < 32 and d['size'] % DATA == 0, 'Directory ownership/recursion')
        seen.add(loc)
        data = b''.join(p.validate_sector(sector(f,l),l) for l in range(d['lba'],d['lba']+d['size']//DATA))
        rows = p.directory_records(data)
        for r, expected, name in [(rows[0],d,b'\0'),(rows[1],parent,b'\1')]:
            need(r['id']==name and r['directory'] and (r['lba'],r['size'])==(expected['lba'],expected['size']), 'Directory dot owner')
        for r in rows[2:]:
            name = r['id'].decode('ascii')
            need(re.fullmatch(r'[A-Z0-9_]+',name) if r['directory'] else re.fullmatch(r'[A-Z0-9_.]+;1',name), 'ISO name/version')
            name = prefix + (name if r['directory'] else name[:-2])
            need(name not in out and r['size'] > 0, 'Unique nonempty ISO owner')
            need(23 <= r['lba'] < r['lba']+(r['size']+DATA-1)//DATA <= VOLUME, 'ISO extent bounds')
            out[name] = {k:r[k] for k in ('lba','size','directory')}
            if r['directory']:
                walk(r,d,name+'/')
    walk(root,root,'')
    return out


def no_allocation_overlap(entries, start=232456, end=232461):
    owners = [('system/descriptors/path-tables/root',0,23)]
    owners += [(name,r['lba'],r['lba']+(r['size']+DATA-1)//DATA) for name,r in entries.items()]
    need(23 <= start < end <= TRACK_END, 'New extent in bounded data track')
    for name, lo, hi in owners:
        need(end <= lo or hi <= start, 'New extent aliases ISO owner: '+name)
    return owners


def file_hashes(f, row):
    """Raw extent is authoritative for opaque XA/audio; payload projection is named."""
    raw, projected = hashlib.sha256(), hashlib.sha256()
    remain, count = row['size'], (row['size']+DATA-1)//DATA
    form1 = True
    f.seek(row['lba']*RAW)
    for _ in range(count):
        s = f.read(RAW)
        need(len(s)==RAW,'Exact file extent read')
        raw.update(s)
        n = min(DATA,remain)
        projected.update(s[24:24+n]); remain -= n
        form1 &= s[15]==2 and not s[18]&0x20 and s[16:20]==s[20:24]
    return dict(raw_extent_sha256=raw.hexdigest(), sector_payload_2048_projection_sha256=projected.hexdigest(), all_mode2_form1=bool(form1))


def read_file(f, row):
    need(row['size'] <= 2 << 20, 'Small-file read limit')
    return b''.join(sector(f,l)[24:2072] for l in range(row['lba'],row['lba']+(row['size']+DATA-1)//DATA))[:row['size']]


def build_plan(f, modules, boot, core, core_meta):
    p, ref, ins, loader = [modules[k] for k in ('patch_disc','test_patch_disc','native_inspector','native_loader')]
    before = fingerprint(f)
    need(before[2] == IMAGE_SIZE and hash_file(f) == DISC_SHA, 'Pinned integrated disc')
    entries = inventory(f,p)
    independently, volume = ins.iso_entries(f)
    independent = {n:{k:r[k] for k in ('lba','size','directory')} for n,r in independently.items()}
    need(entries == independent and volume == VOLUME and len(entries)==25, 'Independent original inventory agreement')
    need(entries[BOOT_NAME]==dict(lba=230042,size=len(boot),directory=False), 'Original BOOT extent')
    need(read_file(f,entries[BOOT_NAME])==boot, 'Disc BOOT exact original SHA-gated bytes')
    need(entries['SYSTEM.CNF']==dict(lba=232455,size=61,directory=False), 'Pinned SYSTEM extent')
    owners = no_allocation_overlap(entries)
    need(core_meta['owner']['begin']==0x801f6180 and core_meta['owner']['end_exclusive']==0x801f7180, 'Frozen helper owner')
    need(core_meta['payload_sha256']==CORE_SHA and sha(core)==CORE_SHA and len(core)==4096, 'Frozen helper identity')
    need(core_meta['code_bytes']==3908 and core_meta['state_bytes']==64 and core_meta['padding_total_bytes']==124, 'Frozen helper partition')
    need(core_meta['expected_base_boot_sha256']==BOOT_SHA and len(core_meta['hooks'])==5, 'Frozen BOOT/hooks contract')
    load = struct.unpack_from('<I',boot,0x18)[0]
    need(load==0x80010000 and struct.unpack_from('<I',boot,0x10)[0]==0x8013c000, 'Integrated BOOT load/entry')
    need(struct.unpack_from('<I',boot,2048+0x80124408-load)[0]==0x8000,'Original heap reserve operand')
    patches = [(0x80124408,0xa000)]
    for hook in core_meta['hooks']:
        offset=2048+hook['site']-load
        need(list(struct.unpack_from('<2I',boot,offset))==hook['expected_original_words'],'Frozen original hook preimages')
        patches += [(hook['site']+4*i,word) for i,word in enumerate(hook['words'])]
    contract=loader.make_contract(boot,BOOT_SHA,core,patches,core_meta['entries']['init_entry'])
    generated=loader.generate(contract,target_name='SLPS_025.30;1',guard_mode='reduced')
    full=loader.generate(contract,target_name='SLPS_025.30;1')
    need(sha(full['exe'])==SHIFTED_FULL_WRAPPER_SHA and full['code_data_bytes']==1200,'Pinned shifted full wrapper identity/budget')
    need(sha(generated['exe'])==SHIFTED_WRAPPER_SHA and generated['code_data_bytes']==1244,'Pinned shifted reduced-v2 identity/budget')
    need(generated['guard_mode']=='reduced' and not generated['runtime_body_crc'] and set(generated['stages'])=={'header','aux'},'Only header/helper runtime CRC')
    need(generated['labels']['publication_store']==2149483160,'Frozen reduced-v2 publication label')
    branch_audit=validate_reduced_branches(generated,loader)
    wrapper=generated['exe']
    need(len(wrapper)==6144 and generated['code_data_bytes']<=2048, 'Bounded wrapper owner')
    need(b'cdrom:\\SLPS_025.30;1\0' in wrapper and b'TARGET.EXE' not in wrapper, 'Original BOOT filename in wrapper')
    old_system=read_file(f,entries['SYSTEM.CNF']); new_system=edit_system(old_system)
    old_root=p.validate_sector(sector(f,22),22)
    payloads={22:edit_root(old_root,p.record,len(new_system)),232455:new_system.ljust(DATA,b'\0')}
    blobs={'WRAP.EXE':wrapper,'SKIP.BIN':core}
    for name,(start,size) in NEW_EXTENTS.items():
        need(len(blobs[name])==size,'New file extent exact size')
        for i in range(size//DATA):
            payloads[start+i]=blobs[name][i*DATA:(i+1)*DATA]
    changed={}
    sector_audit=[]
    for lba,data in sorted(payloads.items()):
        original=sector(f,lba); new=bytearray(original)
        if lba>=232456:
            need(original[:12]==p.SYNC and original[12:15]==p.address(lba) and original[15]==2,'Free-sector header')
            need(not any(original[16:2072]),'Candidate sector has zero subheader and payload')
            need(p.regenerated(original)==original,'Original free-sector EDC/P/Q')
            mode=0x89 if lba in (232458,232460) else 0x08
            new[16:24]=bytes([0,0,mode,0])*2
        else:
            p.validate_sector(original,lba)
            mode=original[18]
        new[24:2072]=data
        new=p.regenerated(new)
        need(new==ref.reference_sector(lba,data,mode),'Independent bitwise EDC and long-division P/Q')
        need(new!=original and new[:16]==original[:16],'Changed sector/header preservation')
        p.validate_sector(new,lba)
        changed[lba]=new
        sector_audit.append(dict(lba=lba,before_sha256=sha(original),after_sha256=sha(new),changed_bytes=sum(a!=b for a,b in zip(original,new)),independent_edc_p_q=True))
    need(set(changed)==EXPECTED_DIFF,'Exact seven-sector patch domain')
    file_inventory={name:dict(row,**file_hashes(f,row)) for name,row in entries.items()}
    need(fingerprint(f)==before and hash_file(f)==DISC_SHA,'Base disc unchanged after full preflight')
    report=dict(schema='srw3-square-native-shifted-media-v1',executed=False,base_disc_sha256=DISC_SHA,base_boot_sha256=BOOT_SHA,cue_sha256=CUE_SHA,
        core_sha256=CORE_SHA,wrapper_sha256=sha(wrapper),wrapper_code_data_bytes=generated['code_data_bytes'],wrapper_frame_bytes=generated['frame'],
        source_pins=SOURCE_PINS,iso_inventory=file_inventory,iso_owners=owners,root_original_bytes=sum(map(len,root_records(old_root,p.record))),
        root_new_bytes=sum(map(len,root_records(payloads[22],p.record))),system_original_bytes=len(old_system),system_new_bytes=len(new_system),
        new_extents={n:dict(lba=l,size=z)for n,(l,z)in NEW_EXTENTS.items()},sector_plan=sector_audit,loader_contract=contract,loader_labels=generated['labels'],loader_stages=generated['stages'],
        runtime_patch_word_count=11,media_boot_tested=False,all_direct_lba_readers_excluded=False,ram_lifetime_proven=False,
        known_parity_exception_232604_sha256=sha(sector(f,232604)))
    report.update(branch_audit,loader_revision='reduced-v2-shifted-owner',
        shifted_full_wrapper_sha256=sha(full['exe']),core_manifest_sha256=MANIFEST_SHA,
        owner_begin=0x801f6180,owner_end_exclusive=0x801f7180,state_begin=0x801f7140,
        native_game_runs=0,placement_safety_validated=False)
    compare_full(None,changed,contract,report)
    return changed,blobs,new_system,entries,report


def fresh_output(path):
    path=canonical(path)
    private=canonical(MEDIA/'private')
    need(path.parent==private,'Output must be directly below owned private directory')
    need(not os.path.lexists(path),'Output must be fresh; existing files/directories refused')
    return path


def exclusive_write(path,data):
    with path.open('xb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())


def audit_candidate(base,candidate,changed,entries,blobs,new_system,report,modules):
    p,ref,ins=[modules[k]for k in ('patch_disc','test_patch_disc','native_inspector')]
    need(fingerprint(candidate)[2]==IMAGE_SIZE,'Candidate full size')
    base.seek(0);candidate.seek(0)
    hb,hc=hashlib.sha256(),hashlib.sha256();diff=[]
    for lba in range(VOLUME):
        a,b=base.read(RAW),candidate.read(RAW)
        need(len(a)==len(b)==RAW,'Full image readback')
        hb.update(a);hc.update(b)
        if a!=b:
            need(lba in changed and b==changed[lba],'Every differing sector exactly planned')
            need(b==ref.reference_sector(lba,b[24:2072],b[18]),'Readback independent EDC/P/Q')
            diff.append(lba)
    need(set(diff)==EXPECTED_DIFF and hb.hexdigest()==DISC_SHA,'Exact diff and base whole SHA')
    post=inventory(candidate,p);independent,volume=ins.iso_entries(candidate)
    independent={n:{k:r[k]for k in ('lba','size','directory')}for n,r in independent.items()}
    expected=dict(entries)
    expected['SYSTEM.CNF']=dict(entries['SYSTEM.CNF'],size=len(new_system))
    expected.update({n:dict(lba=l,size=z,directory=False)for n,(l,z)in NEW_EXTENTS.items()})
    need(post==independent==expected and volume==VOLUME,'Two-parser complete candidate inventory roundtrip')
    verify_root_preservation(sector(base,22)[24:2072],sector(candidate,22)[24:2072],p.record,len(new_system))
    post_hashes={n:dict(r,**file_hashes(candidate,r))for n,r in post.items()}
    for n in entries:
        if n!='SYSTEM.CNF':
            need(post_hashes[n]==report['iso_inventory'][n],'Existing full extent unchanged: '+n)
    need(read_file(candidate,post['SYSTEM.CNF'])==new_system,'SYSTEM exact filename-only edit')
    need(sha(read_file(candidate,post[BOOT_NAME]))==BOOT_SHA,'Original BOOT byte-identical on candidate')
    for n,b in blobs.items():
        need(read_file(candidate,post[n])==b,'New file complete payload readback: '+n)
    need(sha(sector(candidate,232604))==report['known_parity_exception_232604_sha256'],'Known parity exception preserved')
    compare_full(candidate,changed,report['loader_contract'],report)
    report.update(executed=True,candidate_disc_sha256=hc.hexdigest(),candidate_inventory=post_hashes,actual_changed_lbas=diff,
        all_other_246248_raw_sectors_identical=True,all_existing_file_extents_except_system_identical=True,
        base_boot_on_candidate_sha256=BOOT_SHA,root_original_record_bytes_order_preserved=True,pvd_path_tables_cue_tracks_preserved=True,
        independent_modified_sector_parity=True,full_image_sha_readback=True)


def run(execute=False,output=None):
    need(not execute or output is not None,'--execute requires explicit --output')
    need(execute or output is None,'--output requires --execute; default dry run does not create files')
    dest=fresh_output(output) if execute else None
    frozen_prior()
    modules=sources()
    source=ROOT/'episode-title/native-title-cache-integration/private/build-01'
    boot=pinned_bytes(source/'boot.exe',BOOT_SHA)
    cue=pinned_bytes(source/'srw3.cue',CUE_SHA)
    core=pinned_bytes(CORE_DIR/'candidate-core.bin',CORE_SHA)
    meta=json.loads(pinned_bytes(CORE_DIR/'candidate-manifest.json',MANIFEST_SHA))
    with read_regular(source/'srw3.bin') as f:
        original_fingerprint=fingerprint(f)
        changed,blobs,system,entries,report=build_plan(f,modules,boot,core,meta)
        if execute:
            dest.mkdir(mode=0o700)
            f.seek(0)
            with (dest/'srw3.bin').open('xb') as out:
                for lba in range(VOLUME):
                    old=f.read(RAW)
                    need(len(old)==RAW,'Exact source during build')
                    out.write(changed.get(lba,old))
                out.flush();os.fsync(out.fileno())
            exclusive_write(dest/'srw3.cue',cue)
            for n,b in blobs.items():
                exclusive_write(dest/n,b)
                need(pinned_bytes(dest/n,sha(b))==b,'Standalone new-file full readback')
            with read_regular(dest/'srw3.bin') as candidate:
                need(os.fstat(candidate.fileno()).st_ino!=os.fstat(f.fileno()).st_ino,'Independent output inode')
                audit_candidate(f,candidate,changed,entries,blobs,system,report,modules)
                need(hash_file(candidate)==report['candidate_disc_sha256'],'Second full candidate SHA readback')
            need(pinned_bytes(dest/'srw3.cue',CUE_SHA)==cue,'CUE byte-identical readback')
        need(fingerprint(f)==original_fingerprint and hash_file(f)==DISC_SHA,'Original source unchanged after build/audit')
    for rel,digest in SOURCE_PINS.values():pinned_bytes(ROOT/rel,digest)
    pinned_bytes(source/'boot.exe',BOOT_SHA);pinned_bytes(source/'srw3.cue',CUE_SHA)
    pinned_bytes(CORE_DIR/'candidate-core.bin',CORE_SHA)
    pinned_bytes(CORE_DIR/'candidate-manifest.json',MANIFEST_SHA)
    report['protected_inputs_unchanged']=True
    frozen_prior()
    report['builder_source_sha256']=sha(Path(__file__).read_bytes())
    if execute:exclusive_write(dest/'manifest.json',(json.dumps(report,indent=2)+'\n').encode())
    return report


def summary(report):
    keys=('schema','executed','protected_inputs_unchanged','base_disc_sha256','base_boot_sha256','cue_sha256','core_sha256','wrapper_sha256','wrapper_code_data_bytes','wrapper_frame_bytes','root_original_bytes','root_new_bytes','system_original_bytes','system_new_bytes','new_extents','runtime_patch_word_count','candidate_disc_sha256','actual_changed_lbas','all_other_246248_raw_sectors_identical','all_existing_file_extents_except_system_identical','root_original_record_bytes_order_preserved','pvd_path_tables_cue_tracks_preserved','independent_modified_sector_parity','full_image_sha_readback','media_boot_tested','all_direct_lba_readers_excluded','ram_lifetime_proven')
    keys += ('loader_guard_mode','runtime_non_hook_body_corruption_detection','original_full_disc_sha256',
        'original_full_wrapper_sha256','expected_full_to_reduced_changed_lbas','actual_full_to_reduced_changed_lbas',
        'all_other_246254_full_candidate_raw_sectors_identical','omitted_runtime_body_crc_instructions',
        'exact_reads_header_helper_crc_all_preimages_preserved','full_guard_candidate_preserved',
        'loader_revision','early_preimage_mismatch_stops','prepublication_preimage_mismatch_stops','normal_target_helper_failure_fallback_preserved')
    keys += ('core_manifest_sha256','owner_begin','owner_end_exclusive','state_begin','prior_build02_disc_sha256','expected_build02_to_build03_changed_lbas','actual_build02_to_build03_changed_lbas','all_other_build02_sectors_identical','build02_unchanged_sector_count','heap_reservation_unchanged','original_patch_preimages_unchanged','prior_build02_preserved','native_game_runs','placement_safety_validated')
    return {k:report[k]for k in keys if k in report}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--execute',action='store_true')
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    print(json.dumps(summary(run(args.execute,args.output)),indent=2))
