# SPDX-License-Identifier: MIT
"""Reject false-success summaries; inspect files, not process return codes alone."""
import json,pathlib,hashlib
p=pathlib.Path(__file__).resolve().parent
read=lambda f:json.loads((p/f).read_text())
cpu=read('evidence/redux-cpu.json');fixture=read('fixtures/cpu-delay.json')
for source in ['evidence/redux-cpu-run.json','evidence/psx_map3-run.json','evidence/psx_semantics-run.json']:
 run=read(source);assert run['returncode']==0 and not run['timed_out']
assert cpu['pass'] and cpu['result_words']==fixture['expected_words_no_irq']
assert len(cpu['write_watchpoint_hits'])==8
assert [h['address'] for h in cpu['write_watchpoint_hits']]==list(range(0x80010e00,0x80010e20,4))
assert cpu['pc']==fixture['labels']['done']
mapping=read('evidence/psx-map.json');raw=(p/'fixtures/cpu-delay.exe').read_bytes()
assert hashlib.sha256(raw).hexdigest()==fixture['sha256']
assert mapping['language']=='PSX:LE:32:default' and mapping['entries']==['80010000']
assert mapping['entry_bytes']==list(raw[0x800:0x810]) and mapping['data_word']==34
assert any(b['name']=='CODE' and b['start']=='80010000' and b['end']=='80010fff' for b in mapping['blocks'])
for source in ['evidence/mips-probe.json','evidence/psx-semantics.json']:
 cases={r['name']:r for r in read(source)['cases']}
 assert cases['load_delay_hazard']['observed']['v0']==34
 assert not cases['load_delay_hazard']['matches_ps1_expectation']
 assert not cases['gte_rtps']['step_ok']
for c in ['rtps','nclip_positive','nclip_negative']:
 r=read(f'evidence/redux-gte-{c}.json')
 assert r['pass'] and all(r['observed'][k]==v for k,v in r['expected'].items())
 run=read(f'evidence/redux-gte-{c}-run.json');assert run['returncode']==0 and not run['timed_out']
disc=read('disc-stage2/results/fixture-validation.json')
assert disc['chd_roundtrip_byte_identical']
assert disc['cue_tracks_and_indices_equal'] and disc['audio_pcm_equal']
assert not disc['default_rebuild_byte_identical'] and disc['default_rebuild_different_bytes']==552
assert disc['default_rebuild_differences_only_edc_ecc_in_lba_0_to_11']
assert disc['no_license_fixture_rebuild_byte_identical']
gdb=read('disc-stage2/results/gdb-connect-validation.json')
gdb_reads=read('disc-stage2/results/gdb-remote-reads.json')
assert gdb['read_success'] and gdb['gdb_returncode']==0 and not gdb['permission_error_reported']
assert gdb_reads['words']==fixture['expected_words_no_irq'] and gdb_reads['registers']['pc']==fixture['labels']['done']
assert gdb_reads['registers']=={'pc':0x8001008c,'s0':0x80010e00,'a0':0x80010f00,'v0':5,'t0':0x504f4331,'ra':0x80010078}
summary={
 'scope':'self-authored CPU, GTE, disc fixtures; no real hardware or broad game compatibility',
 'integrity_checks_passed':True,
 'psx_loader_fixture_passed':True,
 'psx_loader_sp_context_initialized':False,
 'independent_ps1_emulator_cpu_fixture_passed':True,
 'lua_exec_breakpoint_and_eight_writes_observed':True,
 'ghidra_standard_and_psx_load_delay_conformance':False,
 'ghidra_standard_and_psx_gte_execution_supported':False,
 'redux_gte_numeric_cases_passed':3,
 'redux_mfc2_load_delay_passed':True,
 'disc_chd_roundtrip_byte_identical':True,
 'default_disc_rebuild_byte_identical':False,
 'real_chd_inventory_verified':False,
 'gdb_remote_connection_and_register_ram_reads':True,
 'gdb_python_bulk_read_memory_verified':False,
 'ghidra_live_debugger_bridge_verified':False,
 'commercial_bios_used':False}
(p/'evidence/stage2-validation.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
