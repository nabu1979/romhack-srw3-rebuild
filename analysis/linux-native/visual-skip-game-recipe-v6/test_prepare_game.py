import importlib.util
import json
import struct
from pathlib import Path
import tempfile
import unittest
HERE=Path(__file__).resolve().parent
BASE=HERE.parent.parent
spec=importlib.util.spec_from_file_location('recipe',HERE/'prepare_game.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
G=BASE/'private/project/generated';B=BASE/'private/project/disc/SLPS_025.30'
class Test(unittest.TestCase):
    def test_pristine_roundtrip_and_counts(self):
        out,m=p.prepare(G,B)
        self.assertEqual(len(m['sites']),16)
        for n,b in out.items():
            if n.endswith('.c'):
                old=(G/n).read_text();new=b.decode()
                self.assertEqual(p.strip_insertions(new),old)
                for term in ['cpu->write_', 'cpu->pc =', 'psx_check_interrupts_at(', 'psx_cyc_step(', 'psx_slice_block(']:
                    self.assertEqual(new.count(term),old.count(term))
        self.assertEqual(sum(x['event']=='VM_DISPATCH' for x in m['sites']),2)
        self.assertEqual(sum(x['event']=='VM_RETURN' for x in m['sites']),2)
        self.assertEqual(sum(x['event']=='COMMIT_TAIL' for x in m['sites']),1)
        self.assertEqual(sum(x['event']=='ANIMATION_BEGIN' for x in m['sites']),1)
    def test_scope_boundaries(self):
        out,_=p.prepare(G,B)
        s=out['SLPS_025.30_full_158.c'].decode();lo,hi=p.function_span(s,'func_800D5638');s=s[lo:hi]
        self.assertLess(s.index('psx_slice_block(cpu, 0x800D5660u'),s.index('SRW_VISUAL_ANIMATION_BEGIN'))
        self.assertLess(s.index('SRW_VISUAL_ANIMATION_BEGIN'),s.index('g_debug_last_store_pc = 0x800D568Cu'))
        s=out['SLPS_025.30_full_137.c'].decode();lo,hi=p.function_span(s,'func_800957A8');s=s[lo:hi]
        tail=s[s.index('uint32_t _jt_80095DA4 ='):]
        self.assertLess(tail.index('psx_cyc_bb_defer_flush();'),tail.index('SRW_VISUAL_COMMIT_TAIL'))
        self.assertLess(tail.index('SRW_VISUAL_COMMIT_TAIL'),tail.index('psx_check_interrupts_at'))
    def test_confirm_only_local_s0(self):
        out,_=p.prepare(G,B);s=out['SLPS_025.30_full_123.c'].decode()
        actual='if (srw_visual_game_confirm(cpu, cpu->gpr[2]) == 1) cpu->gpr[16] |= 0x0020u;'
        self.assertEqual(s.count(actual),1)
        pos=s.index(actual)
        self.assertLess(s.index('g_debug_last_store_pc = 0x8006A7A4u'),pos)
        self.assertLess(s.index('cosim_instr(0x8006A7A8u);'),pos)
        self.assertLess(pos,s.index('cosim_instr(0x8006A7ACu);'))
    def test_pin_drift_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);g=root/'g';g.mkdir()
            names=[f'SLPS_025.30_full_{k}.c' for k in p.PINS]+['SLPS_025.30_dispatch.c']
            for n in names:(g/n).write_bytes((G/n).read_bytes())
            boot=root/'boot';boot.write_bytes(B.read_bytes())
            for f in [boot]+[g/n for n in names]:
                before=f.read_bytes();f.write_bytes(before+b' ')
                with self.assertRaises(ValueError):p.materialize(g,boot,root/'out',root)
                self.assertFalse((root/'out').exists());f.write_bytes(before)
    def test_anchor_drift_refusal(self):
        site=p.SITES[-1];s=(G/'SLPS_025.30_full_137.c').read_text()
        anchor='    psx_check_interrupts_at(cpu, _jt_80095DA4);\n'
        for altered in [s.replace(anchor,''),s.replace(anchor,anchor+anchor)]:
            with self.assertRaises(ValueError):p.insertion(altered,site)
    def test_unlinked_private_output_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/'copy';m=p.materialize(G,B,out,root)
            self.assertIn('unlinked',m['status'])
            for n,h in m['outputs'].items():self.assertEqual(p.sha((out/n).read_bytes()),h)
            with self.assertRaises(ValueError):p.materialize(G,B,out,root)
            with self.assertRaises(ValueError):p.materialize(G,B,root.parent/'elsewhere',root)
            with self.assertRaises(ValueError):p.materialize(G,B,G/'new',BASE/'private')
    def test_bridge_without_unrelated_toggles(self):
        h=(HERE/'game_notifications.h').read_text()
        self.assertNotIn('host_begin(',h)
        self.assertNotIn('set_savestate_blocked',h)
        self.assertNotIn('set_rewind_blocked',h)
        out,m=p.prepare(G,B)
        self.assertIn('srw_visual_runtime_bridge.cpp',out)
        self.assertIn('srw_visual_title_decoder.cpp',out)
        self.assertNotIn('srw_visual_skip_scope.cpp',out)
        self.assertIn('v4',m['requires_runtime'])
        for name in ['runtime_bridge.cpp','title_decoder.cpp']:
            text=(HERE/name).read_text()
            for forbidden in ['set_savestate_blocked','set_rewind_blocked','cpu->write_', 'psx_cyc_step(', 'fprintf(', 'printf(']:
                self.assertNotIn(forbidden,text)
    def test_boot_route_facts(self):
        boot=B.read_bytes();base=struct.unpack_from('<I',boot,0x18)[0]
        def value(address):return struct.unpack_from('<I',boot,address-base+0x800)[0]
        expected={6:0x80069e40,0x51:0x8006a5cc,0x61:0x800dcce8,0x70:0x800d46d4,0x89:0x800934f4}
        decoder=(HERE/'title_decoder.cpp').read_text()
        for opcode,target in expected.items():
            self.assertEqual(value(0x8011dc08+opcode*4),target)
            self.assertIn(hex(target)+'u',decoder)
        self.assertEqual(value(0x8011e024+4),0x8006a72c)
        self.assertEqual(value(0x8011e024+8),0x8006ae90)
        for address,expected in {0x80011d55:b'\x51\x01\x00',0x80011d5e:b'\x51\x02',
            0x80011dfb:b'\x61\x04',0x80011e5c:b'\x06\x8f',0x8001845e:b'\x70\x05',
            0x80011eee:b'\x89\x05'}.items():
            offset=address-base+0x800
            self.assertEqual(boot[offset:offset+len(expected)],expected)
    def test_cleanup_reset_source_proof(self):
        boot=B.read_bytes();base=struct.unpack_from('<I',boot,0x18)[0]
        def data(address,n):return boot[address-base+0x800:address-base+0x800+n]
        def word(address):return struct.unpack('<I',data(address,4))[0]
        self.assertEqual(data(0x800138c1,3),bytes([0x51,0,0]))
        self.assertEqual(data(0x80011ee3,3),bytes([0x51,0,0]))
        self.assertEqual(word(0x8011e024),0x8006a610)
        # Exact existing guest-relative call targets and the two stacked returns.
        for opcode,operand,target,ret in [(0x80011e61,0x80011e62,0x8001385e,0x80011e64),
                                         (0x8001385e,0x8001385f,0x80013871,0x80013861)]:
            self.assertEqual(data(opcode,1),bytes([5]))
            self.assertEqual(operand+struct.unpack('<h',data(operand,2))[0],target)
            self.assertEqual(operand+2,ret)
        # 4E yields a frame, not a VM stack pop; return-class8 keeps depth.
        self.assertEqual(word(0x8011dc08+4*0x4e),0x80069848)
        self.assertEqual(word(0x80069848),0x03e00008)
        self.assertEqual(word(0x8006984c),0x34028000)
        self.assertEqual(word(0x8006a724),0x03e00008)
        self.assertEqual(word(0x8006a728),0x24026001)
        source=(G/'SLPS_025.30_full_123.c').read_text();lo,hi=p.function_span(source,'func_8006A610')
        reset=source[lo:hi]
        self.assertNotIn('CPS jal',reset)
        self.assertNotIn('0x801557',reset)
        self.assertNotIn('0x801564',reset)
        self.assertIn('cpu->gpr[4] + 1',reset)
        decoder=(HERE/'title_decoder.cpp').read_text()
        for constant in ['0x800138c2u','0x80011ee4u','0x80013861u','0x80011e64u','0x8011e024u','0x8006a610u']:
            self.assertIn(constant,decoder)
        self.assertIn('call.depth==8&&prefix(8)',decoder)
        self.assertIn('cleanup_menu_reset(call)||a!=0x6001u',decoder)
    def test_cleanup_commit_depth_source_proof(self):
        boot=B.read_bytes();base=struct.unpack_from('<I',boot,0x18)[0]
        def data(address,n):return boot[address-base+0x800:address-base+0x800+n]
        def word(address):return struct.unpack('<I',data(address,4))[0]
        self.assertEqual(data(0x80011e87,3),bytes([5,0x61,0]))
        self.assertEqual(0x80011e88+struct.unpack('<h',data(0x80011e88,2))[0],0x80011ee9)
        self.assertEqual(data(0x80011ee9,7),bytes([0x82,3,6,0x90,3,0x89,5]))
        self.assertEqual(word(0x8011dc08+5*4),0x80069de0)
        self.assertEqual(word(0x80069e04),0x24820002) # original return=operand+2
        self.assertEqual(word(0x80069e08),0xac620000) # original stack[olddepth]=return
        self.assertEqual(word(0x80069e10),0xac25bf98) # original depth=olddepth+1
        self.assertEqual(data(0x80011f50,1),bytes([8]))
        decoder=(HERE/'title_decoder.cpp').read_text()
        entry=decoder[decoder.index('if(event==SRW_VISUAL_COMMIT_ENTER)'):decoder.index('if(event==SRW_VISUAL_COMMIT_TAIL)')]
        tail=decoder[decoder.index('if(event==SRW_VISUAL_COMMIT_TAIL)'):]
        self.assertIn('prefix(7)&&r.u(stack+24)==0x80011e8au',entry)
        self.assertIn('prefix(7)&&r.u(stack+24)==0x80011e8au',tail)
    def test_precise_capability_not_changed(self):
        bridge=(HERE/'runtime_bridge.cpp').read_text()
        self.assertIn('extern int g_psx_precise_slice;',bridge)
        self.assertIn('if (g_psx_precise_slice != 0) return false;',bridge)
        self.assertLess(bridge.index('if (g_psx_precise_slice != 0)'),bridge.index('dirty_ram_span_get(&lo,&hi)'))
        self.assertNotRegex(bridge,r'g_psx_precise_slice\s*=(?!=)')
    def test_normal_end_is_not_cancellation(self):
        decoder=(HERE/'title_decoder.cpp').read_text()
        self.assertEqual(decoder.count('h.end('),1)
        self.assertGreaterEqual(decoder.count('h.cancel('),2)
        normal=decoder.index('policy_.normal_tail(')
        end=decoder.index('h.end(')
        self.assertLess(normal,end)
        self.assertLess(end,decoder.index('terminal_=true;',normal))
        bridge=(HERE/'runtime_bridge.cpp').read_text()
        self.assertIn('srw_visual_skip_host_cancel(',bridge)
        self.assertIn('virtual bool cancel(Lease)',(HERE/'title_decoder.h').read_text())
    def test_authored_dependency_drift_refusal(self):
        old=p.AUTHOR_PINS
        try:
            p.AUTHOR_PINS=dict(old)
            p.AUTHOR_PINS['runtime_bridge.cpp']='0'*64
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                with self.assertRaises(ValueError):p.materialize(G,B,root/'out',root)
                self.assertFalse((root/'out').exists())
        finally:p.AUTHOR_PINS=old
if __name__=='__main__':unittest.main()
