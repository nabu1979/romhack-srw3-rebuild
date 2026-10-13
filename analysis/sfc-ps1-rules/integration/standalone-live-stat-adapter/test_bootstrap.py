# SPDX-License-Identifier: MIT
import copy,struct,unittest
import bootstrap as boot
import generate_candidate as gen

class BootstrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g=boot.generate();cls.owner=gen.generate()['spans'][1]['payload']
    def run_model(self,payload=None,**kwargs):
        m=boot.BootstrapMachine(self.owner if payload is None else payload,**kwargs).run();m.check();return m
    def code(self):return {r['pc']:r['word'] for r in self.g['rows']}
    def test_actual_size_and_layout(self):
        self.assertEqual((len(self.g['payload']),boot.SLOT,boot.LENGTH),(76,128,832))
        self.assertEqual(boot.OWNER_END,0x8015dcb4)
        self.assertEqual(boot.sha(self.g['payload']),'52b6d43463d75e19e3085d7e0bd713a3bb3bbe3e4d284668e6e5b23cf0a6a314')
        self.assertEqual(boot.static_audit(self.g)['instructions'],19)
    def test_actual_guard_and_all_byte_patterns(self):
        for payload in [self.owner,bytes(832),bytes([255])*832,bytes((i*37+19)&255 for i in range(832)),bytes(i&255 for i in range(832))]:
            with self.subTest(digest=boot.sha(payload)):self.run_model(payload)
    def test_incoming_sp_ra_gp_and_opaque_flush_clobbers(self):
        for sp in [0x80030000,0x801e8000,0x801f7000,0x80200000]:
            for ra,gp in [(0,0),(0x80012340,0x13579bdf),(0xfffffffc,0xffffffff)]:
                m=self.run_model(sp=sp,ra=ra,gp=gp)
                self.assertEqual((m.r[29],m.r[31],m.r[28]),(sp,ra,gp))
                self.assertEqual(len(m.flush_writes),4)
                self.assertNotEqual(m.r[8],m.at_flush['source_pointer'])
    def test_one_flush_after_exact_208_word_copy_and_all_stores(self):
        m=self.run_model()
        self.assertEqual(len(m.writes),209);self.assertEqual(len(m.reads),209)
        self.assertEqual(m.writes[1][0],boot.OWNER);self.assertEqual(m.writes[-1][0],boot.OWNER_END-4)
        self.assertEqual(m.reads[0],boot.SOURCE);self.assertEqual(m.reads[-2],boot.SOURCE+828)
        self.assertEqual(len(m.flush_calls),1);self.assertEqual(m.pc,boot.ORIGINAL_ENTRY)
        self.assertEqual(m.at_flush['remaining'],0);self.assertEqual(len(m.trace),1261)
    def test_original_clear_geometry_after_completed_copy(self):
        m=self.run_model();before=m.blob(boot.OWNER,boot.LENGTH)
        # Arithmetic projection of the published clear range; not original CPU execution.
        for at in list(m.mem):
            if boot.CLEAR[0]<=at<boot.CLEAR[1]:m.mem[at]=0
        self.assertEqual(m.blob(boot.SOURCE,boot.LENGTH),bytes(boot.LENGTH))
        self.assertEqual(m.blob(boot.OWNER,boot.LENGTH),before)
        self.assertEqual(boot.OWNER-boot.CLEAR[1],4)
    def test_reject_unsupported_generation_inputs(self):
        for key,value in [('entry',boot.ENTRY+4),('source',boot.SOURCE+4),('destination',boot.OWNER+4),('length',828),('length',836),('length',0),('length',True),('length',832.0),('entry',-1)]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):boot.generate(**{key:value})
    def test_reject_unsupported_model_source(self):
        for payload in [None,bytearray(832),bytes(831),bytes(833)]:
            with self.subTest(kind=type(payload)),self.assertRaises(ValueError):boot.BootstrapMachine(payload)
    def test_reject_unsupported_model_stack_and_ra(self):
        for sp in [0,0x80000000,0x80200008,0xa01f7000,0x801f7004,boot.OWNER_END,boot.SOURCE+24,boot.ENTRY+24,0x8014c000,True]:
            with self.subTest(sp=sp),self.assertRaises(ValueError):boot.BootstrapMachine(self.owner,sp=sp)
        for ra in [1,-4,1<<32,True]:
            with self.subTest(ra=ra),self.assertRaises(ValueError):boot.BootstrapMachine(self.owner,ra=ra)
    def test_negative_load_delay_removal_is_detected(self):
        code=self.code();start=self.g['labels']['copy_begin']
        # Swap independent pointer increment and store: SW now sees stale loaded value.
        code[start+4],code[start+8]=code[start+8],code[start+4]
        with self.assertRaisesRegex(ValueError,'Owner bytes wrong'):boot.BootstrapMachine(self.owner,code=code).run()
        bad=copy.deepcopy(self.g);bad['rows'][8],bad['rows'][9]=bad['rows'][9],bad['rows'][8]
        with self.assertRaisesRegex(ValueError,'Load-delay hazard'):boot.static_audit(bad)
    def test_negative_short_and_overlong_copy_are_detected(self):
        for count,message in [(828,'Owner bytes wrong'),(836,'Unexpected bootstrap data read')]:
            code=self.code();code[boot.ENTRY+24]=(code[boot.ENTRY+24]&0xffff0000)|count
            with self.subTest(count=count),self.assertRaisesRegex(ValueError,message):boot.BootstrapMachine(self.owner,code=code).run()
    def test_negative_missing_final_destination_delay_is_detected(self):
        code=self.code();code[self.g['labels']['copy_begin']+20]=0
        with self.assertRaisesRegex(ValueError,'Owner bytes wrong'):boot.BootstrapMachine(self.owner,code=code).run()
    def test_negative_clear_before_copy_is_detected(self):
        m=boot.BootstrapMachine(self.owner);m.seed(boot.SOURCE,bytes(boot.LENGTH))
        with self.assertRaisesRegex(ValueError,'Owner bytes wrong'):m.run()
    def test_negative_missing_ra_restore_is_detected(self):
        code=self.code();code[self.g['labels']['flush_return']]=0
        m=boot.BootstrapMachine(self.owner,code=code).run()
        with self.assertRaisesRegex(ValueError,'Exact read order'):m.check()
    def test_unsupported_instruction_and_padding_execution_rejected(self):
        code=self.code();code[boot.ENTRY]=0xffffffff
        with self.assertRaisesRegex(ValueError,'Unapproved selfcode'):boot.BootstrapMachine(self.owner,code=code).run()
        code=self.code();del code[boot.ENTRY]
        with self.assertRaisesRegex(ValueError,'Non-code/padding'):boot.BootstrapMachine(self.owner,code=code).run()
    def test_no_flush_clobber_variant_and_heap_end(self):
        m=self.run_model(poison_flush=False);self.assertEqual(m.flush_writes,[])
        self.assertEqual(boot.HEAP_END-boot.OWNER_END,0x9a350)
        self.assertEqual(boot.OWNER_END-4,0x8015dcb0)

if __name__=='__main__':unittest.main()
