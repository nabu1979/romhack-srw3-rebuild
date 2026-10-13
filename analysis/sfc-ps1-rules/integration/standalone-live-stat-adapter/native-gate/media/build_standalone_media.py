# SPDX-License-Identifier: MIT
"""Fixed standalone combat-adapter media build. No emulator/native execution.

Writes only to this new private directory, never overwrites any output, and
imports the existing pinned transport math without changing its validators.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, shutil, struct, sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parent.parent
REPO = WORK / 'repo-candidate'
PRIVATE = WORK / 'private'
SRC = REPO / 'analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter'
MEDIA = REPO / 'analysis/sfc-ps1-rules/integration/gm-native-diagnostic/media/pinned'
PINS = {
 'exe': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
 'bin': 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7',
 'cue': '20a837649d603c305ecdaca045c6a7d8e796f500880d5030a8e931ae8d147090',
 'helper': '250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b',
 'reference': 'fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42',
 'main': '7c77648f34915a330c09fa999e98a4c304a7a33f4034014311872a576c1749e3',
 'external': 'b9dbab6c6ef50dfb4a435adf6dab1a6cae8b962596c9754691e0808b1e3f220c',
 'bootstrap': '52b6d43463d75e19e3085d7e0bd713a3bb3bbe3e4d284668e6e5b23cf0a6a314',
}
INPUTS = {k: PRIVATE / ('inputs/ps1-original.' + k) for k in ('exe', 'bin', 'cue')}
LOAD, ENTRY, ORIGINAL_ENTRY = 0x80010000, 0x8013c000, 0x80054274
START, END, HEAP_SITE = 0x8007b598, 0x8007bc0c, 0x800542c8
OLD_SIZE, NEW_SIZE = 1230848, 1232896
BOOT_LBA, OLD_SYSTEM, NEW_SYSTEM = 230042, 230643, 232455
BIN_NAME, CUE_NAME = 'srw3-standalone-adapter.bin', 'srw3-standalone-adapter.cue'


def need(ok, why):
    if not ok: raise ValueError(why)


def sha(data): return hashlib.sha256(data).hexdigest()


def digest(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    spec.loader.exec_module(m); return m


def fresh(path):
    path = Path(path).absolute()
    need(path.resolve() == path and path.is_relative_to(HERE), 'Fresh output must be inside this private directory')
    need(not os.path.lexists(path), 'Output already exists: ' + str(path))
    need(path.parent.is_dir(), 'Missing output parent')
    return path


def write(path, data):
    path = fresh(path)
    with path.open('xb') as f:
        f.write(data); f.flush(); os.fsync(f.fileno())


def json_write(path, data): write(path, (json.dumps(data, indent=2, sort_keys=True) + '\n').encode())


def dependencies():
    need(sys.dont_write_bytecode, 'Run Python with -B; no source tree bytecode writes')
    os.environ['PHASE65_REPO'] = str(REPO)
    os.environ['PHASE65_PRIVATE'] = str(PRIVATE)
    sys.path.insert(0, str(SRC))
    g = module(SRC / 'generate_candidate.py', 'generate_candidate')
    b = module(SRC / 'bootstrap.py', 'bootstrap')
    c = module(SRC / 'contract_audit.py', 'contract_audit')
    need(digest(MEDIA / 'patch_disc.py') == PINS['helper'], 'Pinned helper hash')
    need(digest(MEDIA / 'test_patch_disc.py') == PINS['reference'], 'Pinned independent reference hash')
    d = module(MEDIA / 'patch_disc.py', 'patch_disc')
    r = module(MEDIA / 'test_patch_disc.py', 'standalone_reference')
    return g, b, c, d, r


def protected_snapshot():
    paths = set((PRIVATE / 'inputs').rglob('*')) | set((PRIVATE / 'phase75-standalone-adapter').rglob('*'))
    paths |= set(REPO.rglob('*'))
    paths |= {p for p in PRIVATE.rglob('*') if p.is_file() and not p.is_relative_to(HERE)
              and (p.suffix.lower() == '.mcd' or 'bios' in p.name.lower())}
    result = {}
    for p in sorted(paths):
        if p.is_file():
            s = p.stat(); result[str(p.relative_to(WORK))] = {'size': s.st_size, 'sha256': digest(p), 'mtime_ns': s.st_mtime_ns}
    return result


def verify_protected(before):
    after = {}
    for name in before:
        p = WORK / name
        need(p.is_file(), 'Protected file missing: ' + name)
        s = p.stat(); after[name] = {'size': s.st_size, 'sha256': digest(p), 'mtime_ns': s.st_mtime_ns}
    need(after == before, 'Protected file bytes/size/mtime changed')
    return after


def emit_exe(old, main, external, bootstrap):
    need(len(old) == OLD_SIZE and sha(old) == PINS['exe'], 'Pinned original EXE')
    need(old[:8] == b'PS-X EXE' and struct.unpack_from('<II', old, 0x18) == (LOAD, 0x12c000), 'Original loaded geometry')
    need(struct.unpack_from('<I', old, 0x10)[0] == ORIGINAL_ENTRY, 'Original entry')
    need(len(main) == END - START and sha(main) == PINS['main'], 'Main span identity')
    need(len(external) == 832 and sha(external) == PINS['external'], 'External span identity')
    need(len(bootstrap) == 76 and sha(bootstrap) == PINS['bootstrap'], 'Bootstrap identity')
    out = bytearray(old)
    struct.pack_into('<I', out, 0x10, ENTRY)
    struct.pack_into('<I', out, 0x1c, 0x12c800)
    off = HEAP_SITE - LOAD + 2048
    w = struct.unpack_from('<I', old, off)[0]
    need(w >> 26 == 9 and (w >> 21 & 31) == 4 and (w >> 16 & 31) == 4, 'Known ADDIU operand shape')
    struct.pack_into('<I', out, off, (w & 0xffff0000) | 0xdcb0)
    out[START - LOAD + 2048:END - LOAD + 2048] = main
    carrier = bootstrap.ljust(128, b'\0') + external
    carrier = carrier.ljust(2048, b'\0')
    need(len(carrier) == 2048, 'Carrier size')
    out.extend(carrier)
    return bytes(out), carrier


def cue_alias(original):
    need(sha(original) == PINS['cue'], 'Original CUE pin')
    old = b'FILE "ps1-original.bin" BINARY'
    need(original.count(old) == 1 and original.startswith(old + b'\n'), 'Fixed CUE FILE line')
    return original.replace(old, ('FILE "' + BIN_NAME + '" BINARY').encode(), 1)


def build_patches(f, old, new, d, reference):
    entries = d.iso_entries(f, set())
    need(len(entries) == 25, 'Original 25-entry inventory')
    need((entries['SYSTEM.CNF']['lba'], entries['SYSTEM.CNF']['size']) == (OLD_SYSTEM, 61), 'SYSTEM extent')
    need(d.payload(f, BOOT_LBA, OLD_SIZE) == old, 'Embedded original BOOT')
    original_system = d.read_sector(f, OLD_SYSTEM)
    system = d.validate_sector(original_system, OLD_SYSTEM)
    need(original_system[18] == 0x89 and not any(system[61:]), 'Original SYSTEM EOF/padding')
    need(sha(system[:61]) == '0480f482dba3c8f59f2f570924cb5e7328a35fd99e9c3c04eea46950fba8272c', 'SYSTEM61 identity')
    need(d.read_sector(f, NEW_SYSTEM) == reference.reference_sector(NEW_SYSTEM, bytes(2048), 0), 'Specific zero padding sector independent parity')
    need(all(not e['lba'] <= NEW_SYSTEM < e['lba'] + (e['size'] + 2047) // 2048 for e in entries.values()), 'Specific sector is ISO-unassigned')
    patches = {}
    def put(lba, data, mode=None):
        src = d.read_sector(f, lba)
        need(len(data) == 2048 and lba not in patches, 'Exact non-overlapping sector patch')
        out = bytearray(src); out[24:2072] = data
        if mode is not None: out[18] = out[22] = mode
        out = d.regenerated(out)
        need(out == reference.reference_sector(lba, data, out[18]), 'Independent EDC/P/Q mismatch')
        need(out[:18] == src[:18] and out[19:22] == src[19:22] and out[23:24] == src[23:24], 'Unapproved raw header edit')
        d.validate_sector(out, lba); need(out != src, 'Redundant patch')
        patches[lba] = out
    for off in range(0, len(new), 2048):
        lba = BOOT_LBA + off // 2048
        if off >= OLD_SIZE or old[off:off+2048] != new[off:off+2048] or lba == OLD_SYSTEM - 1:
            put(lba, new[off:off+2048], 8 if lba == OLD_SYSTEM - 1 else 0x89 if lba == OLD_SYSTEM else None)
    need(d.read_sector(f, OLD_SYSTEM - 1)[18] == 0x89, 'Old BOOT tail flag')
    put(NEW_SYSTEM, system, 0x89)
    root = bytearray(d.payload(f, 22, 2048)); pos = 0; done = set()
    while pos < 2048 and root[pos]:
        length = root[pos]; name = bytes(root[pos+33:pos+33+root[pos+32]])
        if name in (b'SLPS_025.30;1', b'SYSTEM.CNF;1'):
            need(name not in done, 'Duplicate root target')
            field, value = (10, NEW_SIZE) if name.startswith(b'SLPS') else (2, NEW_SYSTEM)
            root[pos+field:pos+field+8] = value.to_bytes(4, 'little') + value.to_bytes(4, 'big'); done.add(name)
        pos += length
    need(len(done) == 2, 'Both exact directory fields')
    put(22, bytes(root))
    return patches


def source_manifest():
    paths = {Path(v.__file__).resolve() for v in tuple(sys.modules.values())
             if getattr(v, '__file__', None) and str(getattr(v, '__file__')).endswith('.py')}
    return {str(p.relative_to(WORK)): digest(p) for p in sorted(paths) if p.is_relative_to(WORK)}


def observer_manifest(g, b, carrier):
    table_reads = []
    for row in g['core_asm'].rows:
        if row['op'] in ('lhu', 'lw', 'lbu') and row.get('rs') in ('a0', 'a1', 't0'):
            table_reads.append({'pc': row['pc'], 'base_register': row['rs'], 'offset': row['imm'],
                                'width': {'lbu':1,'lhu':2,'lw':4}[row['op']]})
    need(len(table_reads) == 5, 'Five bounded source table load sites')
    return {
      'adapter_labels': g['labels'], 'guard_labels': g['guard_asm'].labels,
      'code_words': g['code'], 'original_to_relocated_pc': g['mapping'],
      'main_code_range': [START, START + g['spans'][0]['code_bytes']],
      'external_code_range': [0x8015d974, 0x8015dc80], 'code_exec_pcs': sorted(g['code']),
      'table_range': [0x8015dc80, 0x8015dca8], 'table_read_sites': table_reads,
      'owner_range': [0x8015d974, 0x8015dcb4], 'external_padding_range': [0x8015dca8, 0x8015dcb4],
      'bootstrap_labels': b['labels'], 'bootstrap_exec_pcs': [r['pc'] for r in b['rows']],
      'bootstrap_read_sites': [{'pc':r['pc'], 'name':r['name']} for r in b['rows'] if r['name']=='lw'],
      'bootstrap_store_sites': [{'pc':r['pc'], 'name':r['name']} for r in b['rows'] if r['name']=='sw'],
      'bootstrap_frame_bytes': 24, 'source_range': [0x8013c080, 0x8013c3c0],
      'carrier_range': [ENTRY, ENTRY+2048], 'carrier_sha256': sha(carrier),
      'flushcache_target': 0x8010b140, 'original_entry': ORIGINAL_ENTRY,
      'copy_words': 208, 'copy_width': 4, 'copy_order': 'strictly increasing; exactly once',
      'copy_after_write_policy': 'forbidden', 'runtime_observer_tested': False,
      'ownership_safety_proved': False, 'native_runs': 0,
    }


def build():
    out = fresh(HERE / 'build-01')
    need(shutil.disk_usage(HERE).free > 2 * (579191760 + NEW_SIZE), 'Insufficient free space; nothing removed')
    before = protected_snapshot(); json_write(HERE / 'protected-before.json', before)
    gen, boot, audit, d, reference = dependencies()
    need({k:digest(p) for k,p in INPUTS.items()} == {k:PINS[k] for k in INPUTS}, 'Original media pins')
    layout = gen.generate(); shim = boot.generate(); startup = audit.startup_contract()
    need(layout['layout_digest'] == '12dfe8958b997130c998a51b4b76ad5ccabff977dda543a2cf5ce59b8bd5066c', 'Layout digest')
    boot.static_audit(shim); boot.BootstrapMachine(layout['spans'][1]['payload']).run().check()
    old = INPUTS['exe'].read_bytes()
    new, carrier = emit_exe(old, layout['spans'][0]['payload'], layout['spans'][1]['payload'], shim['payload'])
    verifier = module(HERE / 'verify_standalone_media.py', 'standalone_verify')
    exe_proof = verifier.verify_exe(old, new)
    with d.read_regular(INPUTS['bin']) as source:
        fp = d.fingerprint(source)
        need(d.hash_stream(source) == PINS['bin'], 'Original image pin before writing')
        patches = build_patches(source, old, new, d, reference)
        out.mkdir()
        for name, data in [('boot.exe', new), (CUE_NAME, cue_alias(INPUTS['cue'].read_bytes())),
                           ('main-span.bin', layout['spans'][0]['payload']), ('external-span.bin', layout['spans'][1]['payload']),
                           ('bootstrap.bin', shim['payload']), ('carrier.bin', carrier)]:
            write(out / name, data)
        with fresh(out / BIN_NAME).open('xb') as dest:
            source.seek(0)
            for lba in range(d.IMAGE_SIZE // d.RAW):
                sector = source.read(d.RAW); need(len(sector) == d.RAW, 'Original image truncated')
                dest.write(patches.get(lba, sector))
            dest.flush(); os.fsync(dest.fileno())
        need(d.fingerprint(source) == fp, 'Original image metadata changed')
    proof = verifier.verify_media(INPUTS['bin'], out / BIN_NAME, INPUTS['exe'], out / 'boot.exe', INPUTS['cue'], out / CUE_NAME)
    after = verify_protected(before); json_write(HERE / 'protected-after.json', after)
    candidate = {k:{'path': str(out / name), 'sha256':digest(out/name), 'size':(out/name).stat().st_size}
                 for k,name in [('exe','boot.exe'),('bin',BIN_NAME),('cue',CUE_NAME)]}
    manifest = {
      'schema': 'srw3-standalone-media-build-v1', 'status':'MEDIA_INTEGRITY_PASS_NATIVE_NOT_RUN',
      'source_checkout_main_commit_reported_by_parent': 'cd919449fc328ca59d95aa4c5a8b10cb50044b56',
      'source_checkout_has_git_metadata': False, 'source_files_sha256': source_manifest(),
      'control': {k:{'path':str(p),'sha256':digest(p),'size':p.stat().st_size} for k,p in INPUTS.items()},
      'candidate':candidate, 'observer':observer_manifest(layout, shim, carrier),
      'spans':[{k:v for k,v in s.items() if k!='payload'} | {'sha256':sha(s['payload'])} for s in layout['spans']],
      'bootstrap':{'address':ENTRY,'bytes':76,'slot_bytes':128,'sha256':sha(shim['payload'])},
      'heap':{'operand_site':HEAP_SITE,'operand_before_original_addi_plus4':0x8015dcb0,'base':0x8015dcb4,'size':0x9a350,'end':0x801f8004},
      'gates':{'media_integrity_pass':True,'protected_inputs_unchanged':True,'observer_gate':False,'native_execution':False},
      'protected_file_count':len(before),'protected_snapshot_sha256':digest(HERE/'protected-before.json'),
      'verification':proof,'exe_verification':exe_proof,
      'cue_change':'Only FILE basename: ps1-original.bin -> srw3-standalone-adapter.bin; all track/index text identical.',
      'scope':{'title_cache_ui_changes':False,'original_startup_beyond_heap_operand_modified':False,'game_runs':0,'native_runs':0},
      'limits':['Static media transport integrity only; native loader/copy/cache/owner epoch not observed.',
                'The fixed ISO-unassigned padding sector does not establish freedom from all direct readers.',
                'Observer positive/negative gate and authorized one-battle native observation remain separate.']}
    json_write(out / 'build-manifest.json', manifest)
    return manifest


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    m = build(); print(json.dumps({k:m[k] for k in ('status','candidate','gates','protected_file_count')}, indent=2))
