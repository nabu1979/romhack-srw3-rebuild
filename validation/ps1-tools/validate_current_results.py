# SPDX-License-Identifier: MIT
"""Check published assertions, including negative and limited results."""
import hashlib,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).resolve().parent
read=lambda name:json.loads((p/name).read_text())
# Fixture generation must happen first. The original measurement is not rerun here.
subprocess.run([sys.executable,str(p/'validate_stage2.py')],check=True,capture_output=True)
stage=read('evidence/stage2-validation.json')
assert stage['integrity_checks_passed']
assert not stage['ghidra_standard_and_psx_load_delay_conformance']
assert not stage['ghidra_standard_and_psx_gte_execution_supported']
assert not stage['default_disc_rebuild_byte_identical']
inputs=read('real-inputs/disc-inventory.json')['inputs']
assert len(inputs)==3
for item,serial,frames in zip(inputs,['SLPS-02530','SLPS-01727','SLPS-01924'],[232605,214414,223500]):
 assert item['reassembly']['part_order']==[1,2,3,4]
 assert len(item['reassembly']['parts'])==4
 assert sum(part['bytes'] for part in item['reassembly']['parts'])==item['reassembly']['combined_zip_bytes']
 assert all(z['crc_pass'] and z['expected_crc32']==z['observed_crc32'] for z in item['reassembly']['zip_members'])
 chd=item['chd'];assert chd['format_version']==5
 assert chd['raw_sha1_verify_pass'] and chd['overall_sha1_verify_pass']
 tracks=chd['track_metadata'];assert len(tracks)==2
 assert tracks[0]['type']=='MODE2_RAW' and tracks[0]['frames']==frames
 assert tracks[1]['type']=='AUDIO' and tracks[1]['frames']==13650 and tracks[1]['pregap']==150
 boot=item['boot_identification'];assert boot['product_code']==serial
 assert boot['boot_magic_valid'] and boot['declared_payload_fits_file']
 assert boot['boot_header']['magic']=='PS-X EXE' and boot['boot_header']['load_address']=='0x80010000'
 assert boot['boot_exe_bytes']==boot['boot_header']['payload_bytes']+2048
 assert boot['iso_volume_id'].replace('_','-')==serial
steps={s['step']:s for s in read('bridge-stage2/results/gdb-done.json')['steps']}
assert steps['put_registers']['ok'] and steps['put_ram_physical']['ok']
assert not steps['python_read_memory_0x80010e00']['ok'] and not steps['put_ram_virtual']['ok']
assert steps['python_read_memory_0xffffffff80010e00']['ok'] and steps['adapted_kseg0_ram']['ok']
assert 'Cannot access memory' in steps['sync_initial_stopped']['output']
trace=read('bridge-stage2/results/trace-readback.json')
saved=read('bridge-stage2/results/saved-trace-validation.json')
assert trace['trace_path']==saved['trace_path'] and saved['pass'] and saved['reopened_in_new_ghidra_process']
expected=read('fixtures/cpu-delay.json')['expected_words_no_irq']
for address in ['ram_80010e00','ram_10e00']:
 assert trace[address]['words']==saved[address]['words']==expected
 assert trace[address]['state']=='KNOWN' and saved[address]['all_bytes_known']
assert saved['registers']=={'pc':'0x8001008c','s0':'0x80010e00','a0':'0x80010f00','v0':'0x5','t0':'0x504f4331','ra':'0x80010078'}
summary={
 'scope':'Self-authored fixtures and read-only PS1 image identification; no game compatibility claim',
 'fixture_stage_assertions_passed':True,
 'ps1_pcode_load_delay_and_gte_execution_supported':False,
 'default_disc_rebuild_raw_byte_identical':False,
 'provided_zip_and_chd_integrity_checks_passed':3,
 'content_serials':[i['boot_identification']['product_code'] for i in inputs],
 'game_revision_and_known_good_dump_identity_verified':False,
 'complete_box_image_tested':False,
 'headless_trace_registers_and_physical_alias_verified':True,
 'stock_virtual_pc_sp_page_sync_verified':False,
 'bounded_sign_extension_adapter_virtual_ram_verified':True,
 'same_trace_reopened_in_new_ghidra_process':True,
 'gui_resume_step_reconnect_verified':False,
 'retail_bios_used':False,
 'game_executed':False,
 'note':'Checks evidence consistency; does not rerun external tools or authenticate a commercial release.'}
(p/'evidence/current-validation.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
