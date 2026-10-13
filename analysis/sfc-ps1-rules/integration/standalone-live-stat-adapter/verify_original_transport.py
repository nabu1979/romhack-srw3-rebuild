# SPDX-License-Identifier: MIT
"""Read-only reuse gate for the existing BOOT +1 sector / SYSTEM contract."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path

def need(ok, reason):
    if not ok: raise ValueError(reason)

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def verify(image, exe, helper):
    module_sha = digest(helper)
    need(module_sha == '250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b', 'Pinned existing ISO helper')
    spec = importlib.util.spec_from_file_location('standalone_disc_readonly', helper)
    d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
    reference = helper.with_name('test_patch_disc.py')
    need(digest(reference) == 'fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42', 'Pinned independent EDC/P/Q reference')
    sys.modules['patch_disc'] = d
    spec = importlib.util.spec_from_file_location('standalone_disc_reference', reference)
    ref = importlib.util.module_from_spec(spec); spec.loader.exec_module(ref)
    need(digest(exe) == 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7', 'Original executable')
    with d.read_regular(image) as f:
        before = d.fingerprint(f)
        need(before[2] == d.IMAGE_SIZE and d.hash_stream(f) == d.IMAGE_HASH, 'Original disc')
        checked = set(); entries = d.iso_entries(f, checked)
        need(len(entries) == 25, 'Existing inventory')
        for name, expected in [('SLPS_025.30', (230042,1230848)), ('SYSTEM.CNF',(230643,61)), ('Z_SMAP.BIN',(230644,2958992))]:
            need((entries[name]['lba'], entries[name]['size']) == expected, 'Original extent ' + name)
        system = d.payload(f,230643,61)
        need(d.sha(system) == '0480f482dba3c8f59f2f570924cb5e7328a35fd99e9c3c04eea46950fba8272c','Unchanged SYSTEM contents')
        need(d.payload(f,230042,1230848) == exe.read_bytes(), 'Full original embedded BOOT')
        selected = d.read_sector(f,232455)
        # The old file-data validator intentionally excludes padding submode 0.
        # Use the established full-sector independent reference, not a relaxed
        # data-file validator, for this exact original padding sector.
        need(selected == ref.reference_sector(232455,bytes(2048),0), 'Independent zero padding sector and EDC/P/Q')
        need(d.sha(selected) == '55b489fdeb5ccf8016adc5d94e01f53e899fc321b9e4273bbae41b2a2834b880','Previously selected SYSTEM sector')
        need(not any(selected[16:2072]), 'Zero subheaders and payload')
        need(not any(e['lba'] <= 232455 < e['lba']+(e['size']+2047)//2048 for e in entries.values()),'Selected extent remains ISO-unassigned')
        need(d.fingerprint(f) == before, 'Image unchanged')
    return {'schema':'srw3-standalone-original-transport-readonly-v1','passed':True,
            'disc_sha256':d.IMAGE_HASH,'exe_sha256':digest(exe),'existing_reader_sha256':module_sha,
            'iso_entries':25,'metadata_sectors':sorted(checked),'embedded_original_boot_full_match':True,
            'system_sha256':d.sha(system),'selected_original_raw_sector_sha256':d.sha(selected),
            'selected_sector':232455,'selected_iso_unassigned_and_original_zero_form1':True,
            'bounded_plan':{'boot_sectors_before':601,'boot_sectors_after':602,'boot_start':230042,
                            'boot_end_after':230644,'system_from':230643,'system_to':232455,
                            'system_bytes':61,'z_smap_start_unchanged':230644},
            'input_image_metadata_unchanged':True,'media_outputs':0,'game_runs':0,
            'limits':['Existing media contract only; no output has been generated.',
                      'Static ISO-unassigned extent is not proof against every direct reader.',
                      'New native loader/copy/owner lifetime remain to be observed.']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('image','exe','helper'):p.add_argument(name,type=Path)
    a=p.parse_args(); print(json.dumps(verify(a.image,a.exe,a.helper),indent=2,sort_keys=True))
