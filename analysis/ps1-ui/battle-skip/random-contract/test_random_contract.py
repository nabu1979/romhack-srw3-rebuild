#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import copy,ctypes,hashlib,json,os,random,unittest
from pathlib import Path
from inspect_random import audit,step
from compare_journals import validate,compare
HERE=Path(__file__).parent

def journal(extra=0):
    j={'schema':'srw3-random-journal-v1','coverage_verified':True,'faults':[],'unfinished':0,'start_boundary':'restored_original_prompt','end_boundary':'same_map_return_gate','start_seed':1,'mutations':[]}
    s=j['start_seed']
    for _ in range(extra+1):
        n,v=step(s);j['mutations'].append({'ordinal':len(j['mutations'])+1,'kind':'rand','before':s,'after':n,'v0':v,'ra':0x800d3b58,'store_pc':0xbfc06318,'post_store_verified':True,'return_verified':True});s=n
    j['mutations'].append({'ordinal':len(j['mutations'])+1,'kind':'srand','before':s,'after':0x9000,'argument':0x9000,'ra':0x80068ff4,'store_pc':0xbfc06330,'post_store_verified':True,'return_verified':True})
    j.update(end_seed=0x9000,rand_entry_count=extra+1,rand_return_count=extra+1,srand_entry_count=1,srand_return_count=1,state_write_count=extra+2)
    return j

class ContractTests(unittest.TestCase):
    def test_exact_reference_boundaries(self):
        cases={0:(0x3039,0),0xffffffff:(0xbe39e1cc,0x3e39),0x80000000:(0x80003039,0),1:(0x41c67ea6,0x41c6)}
        for s,want in cases.items():self.assertEqual(step(s),want)
    def test_reference_rejects_nonuint32(self):
        for s in [-1,2**32,0.5,float('nan'),True,'1']:
            with self.assertRaises(ValueError):step(s)
    @unittest.skipUnless(os.environ.get('RUN_EXISTING_LIBLUA_TEST')=='1','historical system-Lua check; fixed LuaJIT gate supersedes it')
    def test_lua_explicit_double_against_bigint(self):
        # Pre-existing system library only. This is Lua5.4 host validation, not LuaJIT/emulator execution.
        library=os.environ.get('SYSTEM_LUA_LIBRARY','/lib/x86_64-linux-gnu/liblua5.4.so.0')
        lib=ctypes.CDLL(library)
        lib.luaL_newstate.restype=ctypes.c_void_p
        lib.luaL_openlibs.argtypes=[ctypes.c_void_p]
        lib.luaL_loadstring.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lib.luaL_loadstring.restype=ctypes.c_int
        lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p];lib.lua_pcallk.restype=ctypes.c_int
        lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p
        lib.lua_close.argtypes=[ctypes.c_void_p]
        rng=random.Random(20261012);seeds=[0,1,0xffff,0x10000,0x7fffffff,0x80000000,0xfffffffe,0xffffffff]+[rng.randrange(2**32) for _ in range(2048)]
        checks=[]
        for s in seeds:
            n,v=step(s);checks.append(f'do local n,v=m.step({s}.0);assert(math.type(n)=="float");assert(n=={n}.0 and v=={v}.0) end')
        text='local m=dofile('+json.dumps(str(HERE/'random_math.lua'))+');assert(_VERSION=="Lua 5.4");\n'+'\n'.join(checks)+'\nfor _,s in ipairs({-1.0,4294967296.0,0.5,0/0,"1",true}) do assert(not pcall(m.step,s)) end'
        state=lib.luaL_newstate();self.assertTrue(state);lib.luaL_openlibs(state)
        try:
            rc=lib.luaL_loadstring(state,text.encode());self.assertEqual(rc,0,lib.lua_tolstring(state,-1,None))
            rc=lib.lua_pcallk(state,0,0,0,0,None);self.assertEqual(rc,0,lib.lua_tolstring(state,-1,None))
        finally:lib.lua_close(state)
    def test_complete_identical_journals(self):
        j=journal();validate(j);self.assertTrue(compare(j,j)['strict_mutation_equivalence'])
    def test_extra_draw_hidden_by_reseed_detected(self):
        r=compare(journal(),journal(1));self.assertTrue(r['same_end_seed']);self.assertFalse(r['same_draw_count']);self.assertFalse(r['strict_mutation_equivalence'])
    def test_missing_draw_hidden_by_reseed_detected(self):
        r=compare(journal(1),journal());self.assertTrue(r['same_end_seed']);self.assertFalse(r['same_ordered_draws'])
    def test_fail_closed_journal_faults(self):
        mutations=[lambda j:j.update(coverage_verified=False),lambda j:j.update(unfinished=1),lambda j:j.update(faults=['unknown_writer']),lambda j:j.update(state_write_count=999),lambda j:j.update(rand_entry_count=0),lambda j:j['mutations'][0].update(v0=99999),lambda j:j['mutations'][0].update(ordinal=2),lambda j:j['mutations'][1].update(store_pc=0xbfc06334),lambda j:j['mutations'][0].update(return_verified=False),lambda j:j['mutations'][1].update(before=1),lambda j:j['mutations'][1].update(argument=-1),lambda j:j.update(end_seed=1)]
        for mutate in mutations:
            j=journal();mutate(j)
            with self.assertRaises((ValueError,KeyError)):validate(j)
    def test_existing_trace_pairs_and_tamper(self):
        name=os.environ.get('PS1_RANDOM_TRACE')
        if not name:self.skipTest('set PS1_RANDOM_TRACE for existing captured trace')
        from check_existing_trace import check
        blob=Path(name).read_bytes();r=check(blob)
        self.assertEqual((r['rand_pairs'],r['srand_entries']),(8,1301))
        self.assertFalse(r['state_write_coverage_verified'])
        self.assertFalse(r['unknown_writer_absence_proven'])
        self.assertNotIn('draws',r)
        self.assertNotIn('start_seed',r)
        self.assertNotIn('end_frame',r)
        self.assertEqual(len(check(blob,include_private_details=True)['draws']),8)
        wait=r['preinput_prompt_wait_aggregate']
        self.assertEqual((wait['srand_entries'],wait['distinct_seed_arguments'],wait['rand_entries'],wait['prompt_input_entries']),(30,30,0,30))
        self.assertTrue(wait['all_reseed_branch_flag_bit_20_clear'])
        self.assertTrue(wait['seed_arguments_increase_by_one_between_recorded_entries'])
        self.assertFalse(wait['alternative_input_timing_experiment_run'])
        events=[json.loads(x) for x in blob.decode().splitlines()]
        event=next(e for e in events if e['kind']=='rng_return');event['value']^=1
        with self.assertRaises(ValueError):check(('\n'.join(json.dumps(e) for e in events)+'\n').encode())
    def test_private_input_gates(self):
        paths=[os.environ.get(n) for n in ('PS1_EXE','PS1_BIOS','PS1_RAM')]
        if not all(paths):self.skipTest('set PS1_EXE/PS1_BIOS/PS1_RAM for supplied-input read-only gates')
        data=[Path(p).read_bytes() for p in paths];self.assertTrue(audit(*data)['gates_passed'])
        for i,off in [(0,0x1000),(1,0x6300),(2,0x2bc),(2,0x2998)]:
            changed=data.copy();v=bytearray(changed[i]);v[off]^=1;changed[i]=bytes(v)
            with self.assertRaises(ValueError):audit(*changed)
        self.assertEqual([Path(p).read_bytes() for p in paths],data)
if __name__=='__main__':unittest.main()
