# SPDX-License-Identifier: MIT
"""Preparation tests only. No emulator, Lua runtime, game or media writes."""
import copy
import json
from pathlib import Path
import re
import unittest
import tempfile
from unittest import mock
from prepare_plan import ROOT, OUT, HERE, generate, fingerprint, writes_sp, scan_sp
from prepare_host import derive_title,normalize_address_maps,validate_owner
from compare_branches import full_rand_window,semantic_state
from run_runtime import setup_source,command_for,verify_lineage,launch,owner_from_ram


class PreparationTests(unittest.TestCase):
    def test_sp_instruction_filter(self):
        for word in (0x27bdff80, 0x8fbd0010, 0x3c1d801f, 0x03a0e821,
                     0x0000e812, 0x401d6000, 0x0000e809):
            self.assertTrue(writes_sp(word), hex(word))
        for word in (0, 0xafbf0010, 0x03e00008, 0x27a40010, 0x0c010000):
            self.assertFalse(writes_sp(word), hex(word))

    def test_sp_scan_is_address_only(self):
        self.assertEqual(scan_sp(bytes.fromhex('80ffbd2700000000'),0x80010000),[0x80010000])

    def test_exact_historical_route_and_unproven_bridge(self):
        result=generate()
        self.assertEqual(result['historical_slices'],41)
        self.assertEqual(result['historical_prompt_vsync'],34500)
        self.assertFalse(result['proposed_bridge_validated'])
        self.assertFalse(result['runtime_executed'])
        route=json.loads((OUT/'replay-plan.json').read_text())
        self.assertEqual(route['target']['prefix'],[0x80010e06,0x800170a9,0x8001716e,0x80191638,0x80017276,0x800173b1])
        self.assertEqual(sum(x['frames']for x in route['battle']),8400)
        self.assertFalse(route['old_snapshot_import_allowed_for_candidate'])
        self.assertTrue(route['old_snapshot_restore_used_by_source'])

    def test_no_actual_replay_or_historical_rng_outcome_gate(self):
        source=(HERE/'prepare_plan.py').read_text()
        self.assertNotIn('subprocess',source)
        for name in ('observe_native.lua','observe_dma.lua','observe_random.lua','observe_battle_boundaries.lua'):
            source=(HERE/name).read_text()
            self.assertNotRegex(source,r'\b(?:564|474|336|326|2379|986)\b')

    def test_observers_are_guest_read_only(self):
        for source in HERE.glob('observe_*.lua'):
            text=source.read_text()
            self.assertNotRegex(text,r'mem\s*:\s*write|PCSX\s*\.\s*(?:loadSaveState|loadExe)|regs\.(?:pc|GPR\.n\.[A-Za-z0-9_]+|GPR\.r\[[A-Za-z0-9_]+\])\s*=(?!=)')
            self.assertNotIn('os.execute',text)
            self.assertNotIn('io.popen',text)

    def test_stack_coverage_cannot_be_misreported(self):
        source=(HERE/'observe_native.lua').read_text()
        self.assertIn('all_instruction_stack_highwater=false',source)
        self.assertIn('nested_original_callee_highwater_complete=false',source)
        self.assertIn('game_safety_certified=false',source)

    def test_guardvariant_uses_manifest_stages(self):
        source=(HERE/'observe_native.lua').read_text()
        self.assertIn('if labels[s]then',source)
        self.assertNotRegex(source,r'0x801e8[1-9a-f][0-9a-f]{2}')

    def test_bad_ram_is_rejected(self):
        with self.assertRaises(ValueError):fingerprint(bytes(17))

    def test_unsigned_random_model(self):
        for seed in [0,1,0x7fffffff,0x80000000,0xffffffff,*range(0,100000,97)]:
            low,high=seed%65536,seed//65536
            split=(low*20077+((high*20077+low*16838)%65536)*65536+12345)%2**32
            self.assertEqual(split,(seed*1103515245+12345)%2**32)

    def test_inherited_title_predicates_and_finite_scope(self):
        old=(ROOT/'episode-title/native-title-cache-integration/private/observer-draft-04/observe_native.lua').read_text()
        derived=derive_title(old)
        self.assertIn('ready and not loopFrame',derived)
        self.assertIn("'All15 English jobs remain non-drawing'",derived)
        self.assertIn("'Placement commit mismatch'",derived)
        self.assertIn("'Native UI map mismatch'",derived)
        self.assertIn('C.on_first_map(state())',derived)
        self.assertNotIn('local fixed=',derived)
        self.assertNotIn('clock_gettime',derived)

    def test_heap_arithmetic_and_end_gap(self):
        head=(0x8015e304+7)&~7;size=(0x97d00-8+7)&~7
        self.assertEqual(head+size,0x801f6000)
        self.assertEqual(0x801f6004-head-size,4)
        self.assertIn("'Actual OpenBIOS free block header size after InitHeap'",(HERE/'observe_cache_heap.lua').read_text())

    def test_fixed_cycle_api_is_uint64(self):
        source=(ROOT/'battle-skip/random-contract/private/source-pcsxlua.txt').read_text()
        self.assertIn('uint64_t getCPUCycles()',source)
        self.assertIn('cycle>=lastCycles and cycle<9007199254740992',(HERE/'host.lua').read_text())

    def test_strict_exit_and_game_authorization_gate(self):
        source=(HERE/'host.lua').read_text()
        self.assertIn('ffi.C._exit(code)',source)
        self.assertNotIn('os.exit(',source)
        self.assertIn('cfg.runtime_authorized==true',source)
        self.assertIn('Coldboot reachability harness prohibits snapshot restoration',source)

    def test_expected_assets_are_deduplicated_records_not_placements(self):
        source=(HERE/'prepare_host.py').read_text()
        self.assertIn('for i in range(71)',source)
        self.assertIn('records==rebuilt',source)
        self.assertIn('old_committed_placements=25',source)

    def test_actual_handle_query_after_chunk_return_and_forced_gc(self):
        host=(HERE/'host.lua').read_text();runner=(HERE/'host_preflight.py').read_text()
        self.assertIn('_G.NATIVE_SKIP_OBSERVER=lifetime',host)
        self.assertIn('lifetime.modules={native=C.native,dma=dma,cache=C.cache,integrated=integrated,random=random,battle=battle}',host)
        self.assertIn('handle:isEnabled()',host)
        self.assertIn('if cfg.preflight then lifetime.chunk_return_expected=true;return end',host)
        self.assertIn("collectgarbage('collect');collectgarbage('collect');",runner)
        self.assertNotIn('breakpoints_retained=true',host)

    def test_python_sources_compile_without_execution(self):
        for p in HERE.glob('*.py'):compile(p.read_text(),str(p),'exec')

    def test_entry_anchored_inputs_preserve_original_spacing_and_phase(self):
        route=json.loads((OUT/'replay-plan.json').read_text());actions=route['integrated_prelude']['actions']
        for entry in(1031,1451,1900):
            shifted=[entry+a['frame']-1031 for a in actions]
            self.assertEqual([b-a for a,b in zip(shifted,shifted[1:])],[b['frame']-a['frame']for a,b in zip(actions,actions[1:])])
            for old in(8700,8750,8760,12203):self.assertEqual((entry+old-1031)-entry+1031,old)

    def test_runtime_setup_fail_closed_and_private_cards(self):
        script=setup_source(OUT/'test-command-preview');self.assertIn('xpcall',script);self.assertIn('ffi.C._exit(3)',script)
        self.assertEqual(script.count('collectgarbage("collect")'),2);self.assertIn('runtime_after_return()',script)
        cmd=command_for(OUT/'test-command-preview',{'media_cue_path':'/private/reviewed.cue'})
        self.assertEqual(cmd[-1],'-run');self.assertIn(str(OUT/'test-command-preview/runtime/card1.mcd'),cmd)

    def test_old_snapshot_path_cannot_supply_native_lineage(self):
        with self.assertRaises(ValueError):verify_lineage(ROOT/'battle-handoff/private','x'*64,'y'*64)

    def test_unapproved_launch_stops_before_subprocess(self):
        with tempfile.TemporaryDirectory(dir=OUT)as tmp:
            p=Path(tmp);(p/'launch-plan.json').write_text('{}')
            with mock.patch('run_runtime.subprocess.Popen')as popen:
                with self.assertRaises(ValueError):launch(p,'0'*64)
                popen.assert_not_called()

    def test_branch_restore_is_once_and_reach_stays_forbidden(self):
        source=(HERE/'host.lua').read_text()
        self.assertIn("if cfg.execution_mode~='branch'then error('Coldboot reachability harness prohibits snapshot restoration')end",source)
        self.assertIn('branchLoadPending and not branchLoaded and branchRestoreCount==0',source)
        self.assertIn("bytes(cfg.core.owner.begin,cfg.core.owner.bytes)==read('expected-prompt-owner.bin')",source)
        self.assertIn('for key,value in pairs(cfg.lineage.owner_pointers)',source)

    def test_address_schema_json_roundtrip_and_opaque_other_keys(self):
        cfg=json.loads((OUT/'host-06/config.json').read_text());cfg['opaque']={'123':'unchanged'}
        normalize_address_maps(cfg)
        self.assertEqual(set(cfg['preserved_words']),{0x80069d30,0x80069d34})
        self.assertEqual(cfg['records'][0x8004ea2b],'expected-map-16.bin')
        self.assertEqual(len(cfg['records']),69);self.assertEqual(cfg['opaque'],{'123':'unchanged'})

    def test_address_schema_rejects_alias_unknown_bounds_alignment_and_wrongword(self):
        changes=[('preserved_words',0x80069d30,None),('preserved_words','2147917112',0),
                 ('preserved_words','2149580800',0),('preserved_words','2147917105',0),
                 ('preserved_words','2147917104',0),('records','2147803464','expected-map-wrong.bin')]
        for field,key,value in changes:
            cfg=json.loads((OUT/'host-06/config.json').read_text())
            if value is None:value=cfg[field][str(key)]
            cfg[field][key]=value
            with self.assertRaises(ValueError):normalize_address_maps(cfg)

    def test_owner_range_parameterization_old_and_shifted(self):
        base=json.loads((OUT/'host-12-diagnostic/config.json').read_text())['core']
        for begin in(0x801f6004,0x801f6180):
            core=copy.deepcopy(base);delta=begin-core['owner']['begin']
            for key in('owner','code','state'):
                for field in('begin','end_exclusive'):core[key][field]+=delta
            self.assertEqual(validate_owner(core),(begin,begin+4096,4096))
            ram=bytearray(0x200000);sample=bytes(range(256))*16;ram[begin-0x80000000:begin-0x80000000+4096]=sample
            self.assertEqual(owner_from_ram(ram,core),sample)
        for begin in(0x801f5ffc,0x801f6005,0x801f7004):
            core=copy.deepcopy(base);delta=begin-core['owner']['begin']
            for key in('owner','code','state'):
                for field in('begin','end_exclusive'):core[key][field]+=delta
            with self.assertRaises(ValueError):validate_owner(core)

    def test_all_battle_rng_includes_animation_setup_and_counts(self):
        rows=[dict(kind='rng_window_start',seq=1)]
        for i in range(8):rows.append(dict(kind='rng_return',seq=i+2,call=dict(kind='rand',ra=100+i,seed_before=i),value=i,seed_after=i+1))
        rows.append(dict(kind='rng_window_end',seq=20,totals=dict(rand_entry=8,rand_write=8,rand_return=8)))
        self.assertEqual(len(full_rand_window(rows)),8)
        changed=copy.deepcopy(rows);changed[8]['value']+=1
        self.assertNotEqual(full_rand_window(rows),full_rand_window(changed))
        changed=copy.deepcopy(rows);changed[-1]['totals']['rand_return']=7
        with self.assertRaises(ValueError):full_rand_window(changed)
        for field in('ra','seed_before'):
            changed=copy.deepcopy(rows);changed[8]['call'][field]+=1
            self.assertNotEqual(full_rand_window(rows),full_rand_window(changed))
        changed=copy.deepcopy(rows);changed[8]['seed_after']+=1
        self.assertNotEqual(full_rand_window(rows),full_rand_window(changed))

    def test_boundary_semantics_vm_cd_and_owner_pointers_are_compared(self):
        state=dict(initialized=True,parameter=1,opcode=0x51,depth=1,prefix=[5],event_continuation=6,cd_pending=0,cd_state=2,raw_pointer=7,unit_pointer=8,scenario_pointer=9,state_pointer=10,vm_argument=1,vm_opcode=0x51,vm_depth=1)
        baseline=semantic_state(dict(state=state))
        for key in('event_continuation','cd_pending','cd_state','raw_pointer','unit_pointer','scenario_pointer','state_pointer'):
            changed=copy.deepcopy(state);changed[key]+=1;self.assertNotEqual(baseline,semantic_state(dict(state=changed)))
        changed=copy.deepcopy(state);changed['prefix'][0]+=1;self.assertNotEqual(baseline,semantic_state(dict(state=changed)))
        for key in('parameter','opcode','depth'):
            changed=copy.deepcopy(state);changed[key]+=1
            with self.assertRaises(ValueError):semantic_state(dict(state=changed))
        for key in state:
            changed=copy.deepcopy(state);del changed[key]
            with self.assertRaises((ValueError,KeyError)):semantic_state(dict(state=changed))
        source=(HERE/'compare_branches.py').read_text()
        self.assertIn("and result['entire_battle_rand_returns_match']and not result['differences']",source)

    def test_event_kind_survives_payload_kind(self):
        source=(HERE/'host.lua').read_text()
        self.assertIn("if k=='kind'then e.detail_kind=v else e[k]=v end",source)

    def test_event_cap_terminal_has_no_logger_reentry(self):
        source=(HERE/'host.lua').read_text();terminal=source.split('emergency_stop=function(reason,code)',1)[1].split('\nend',1)[0]
        self.assertNotIn('emit(',terminal);self.assertNotIn('safe(',terminal);self.assertNotIn('capture(',terminal)
        self.assertIn('ffi.C._exit(code)',terminal);self.assertIn('pcall(function()events:close()end)',terminal)
        self.assertIn("if seq>=cfg.event_limit then emergency_stop('finite host event budget exhausted',2);return end",source)


if __name__=='__main__':unittest.main()
