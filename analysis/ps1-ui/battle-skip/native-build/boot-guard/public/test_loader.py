# SPDX-License-Identifier: MIT
"""Generated-instruction tests with real MIPS-I load/control delay modeling.

BIOS calls are adversarial ABI stubs here. This is not emulator evidence.
"""
import json, unittest
from fixture import *
from mips_model import Machine

class LoaderMachine(Machine):
    def __init__(self,f,name='success',irq=0,fault=None):
        g=f['generated'];super().__init__(dict(g,bootstrap_rows=f['aux_rows']),'entry',seed=1729)
        self.put_bytes(BASE,g['exe'][2048:]);self.files={f'cdrom:\\{k};1':v for k,v in case_files(f,name).items()};self.fd={};self.next_fd=3;self.irq=irq;self.log=[];self.fault=fault;self.counts={};self.flushes=0;self.f=f;self.init_calls=0
    def clobber(self):
        for r in ['at','v0','v1','a0','a1','a2','a3']+[f't{i}'for i in range(10)]:self.r[R[r]]=0xaabb0000+R[r]
        self.hi=0xabcd;self.lo=0x1234
        for i in range(4):self.put(self.r[R['sp']]+i*4,0xbadd0000+i)
    def syscall(self):
        n=self.r[4];self.log.append(dict(kind='critical',n=n,before=self.irq))
        if n==1:self.r[2]=self.irq;self.irq=0
        elif n==2:self.irq=1
        else:raise ValueError('Unexpected syscall')
        self.pc+=4;self.step_count+=1
    def bios(self):
        need(self.branch is None and self.load is None,'ABI delay boundary');pc=self.pc;ra=self.r[31];n=self.r[9];args=self.r[4:7];result=0
        if pc==0xa0:
            need(n==0x44,'Only FlushCache A0');self.flushes+=1;self.log.append(dict(kind='flush',irq=self.irq))
        else:
            need(self.irq==1,'BIOS I/O requires active event delivery')
            if n==0x32:
                name='';p=args[0]
                while self.get(p,1):name+=chr(self.get(p,1));p+=1
                result=self.next_fd if name in self.files else -1
                if result>=0:self.fd[result]=[name,0];self.next_fd+=1
                self.log.append(dict(kind='open',name=name,result=result))
            elif n==0x34:
                fd,addr,size=args;need(fd in self.fd,'Read valid fd');name,pos=self.fd[fd];data=self.files[name];chunk=data[pos:pos+size];self.put_bytes(addr,chunk.ljust(size,b'\0'));result=len(chunk);self.fd[fd][1]+=len(chunk)
                role='header' if 'TARGET' in name and pos==0 else 'body' if 'TARGET' in name else 'aux'
                if self.fault and self.fault[0]==role:result=self.fault[1]
                self.log.append(dict(kind='read',role=role,fd=fd,size=size,result=result))
            elif n==0x36:
                fd=args[0];need(fd in self.fd,'Close valid fd exactly once');name=self.fd.pop(fd)[0]
                if self.fault and self.fault[0]=='close' and ('SKIP' in name)==bool(self.fault[1]):result=-1
                self.log.append(dict(kind='close',fd=fd,result=result))
            else:raise ValueError('Unexpected B0 selector')
        self.clobber();self.r[2]=result&0xffffffff;self.r[31]=ra;self.pc=ra
    def execute(self):
        g=self.f['generated'];stop={g['contract']['entry'],g['labels']['diagnostic_stop']};before=self.snapshot();inirq=self.irq;modified=False
        while self.pc not in stop:
            need(self.step_count<1000000,'Finite modeled instruction bound')
            if self.pc==AUX:self.init_calls+=1;need(self.flushes==1 and self.irq==0,'Init after first flush, critical section')
            if self.fault and self.fault[0]=='preimage' and self.pc==g['labels']['preimage_loop'] and not modified:
                self.put(g['contract']['patches'][-1][0],0xbadbad);modified=True
            if self.pc in (0xa0,0xb0):self.bios()
            elif self.code[self.pc]==12:self.syscall()
            else:self.step()
        target=self.pc==g['contract']['entry'];published=[w for w in self.writes if w[1] in {p[0]for p in g['contract']['patches']}]
        need(not self.fd,'All successfully opened fds closed once')
        if target:
            need(self.irq==inirq,'Incoming critical state restored')
            for reg in PRESERVE+['sp']:need(self.r[R[reg]]==before['r'][R[reg]],'Entry register '+reg)
        success=self.init_calls==1
        need(len(published)==(11 if success else 0),'All-or-none patch stores')
        if success:
            for p in g['contract']['patches']:need(self.get(p[0])==p[2],'Success patch content')
            for i in range(16):need(self.get(STATE+4*i)=={0:0x53514b31,3:1,15:0x51cafe51}.get(i,0),'Complete initial state')
        return dict(target_entered=target,success=success,patch_stores=len(published),flushes=self.flushes,init_calls=self.init_calls,steps=self.step_count,irq_before=inirq,irq_after=self.irq,outer_min_sp=self.min_sp,io=self.log)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.f=fixtures();cls.results=[]
    def test_media_failure_matrix(self):
        for name in CASES:
            with self.subTest(name=name):
                m=LoaderMachine(self.f,name);r=m.execute();r['case']=name;self.results.append(r)
                self.assertEqual(r['success'],name=='success')
                self.assertEqual(r['target_entered'],name in ('success','missing_aux','short_aux','corrupt_aux'))
    def test_returned_read_failures(self):
        for role in ('header','body','aux'):
            for value in (-1,0,2047):
                with self.subTest(role=role,value=value):
                    m=LoaderMachine(self.f,fault=(role,value));r=m.execute();r['case']=f'{role}_return_{value}';self.results.append(r)
                    self.assertFalse(r['success']);self.assertEqual(r['target_entered'],role=='aux')
    def test_critical_enabled_entry(self):
        r=LoaderMachine(self.f,irq=1).execute();r['case']='success_irq_enabled';self.results.append(r);self.assertTrue(r['success'])
    def test_last_preimage_mismatch_no_partial_publish(self):
        r=LoaderMachine(self.f,fault=('preimage',0)).execute();r['case']='last_preimage_mismatch';self.results.append(r);self.assertTrue(r['target_entered']);self.assertFalse(r['success'])
    def test_close_failure(self):
        for aux in (0,1):
            r=LoaderMachine(self.f,fault=('close',aux)).execute();r['case']=f'close_failure_{aux}';self.results.append(r);self.assertFalse(r['success']);self.assertFalse(r['target_entered'])
    def test_contract_rejects_wrong_identity_and_owners(self):
        f=self.f;c=f['generated']['contract'];patches=[(p[0],p[2])for p in c['patches']]
        with self.assertRaises(ValueError):make_contract(f['target'],'0'*64,f['aux'],patches,AUX)
        with self.assertRaises(ValueError):make_contract(f['target'],sha(f['target']),f['aux'],patches,STATE)
        bad=bytearray(f['target']);struct.pack_into('<I',bad,0x18,BASE)
        with self.assertRaises(ValueError):make_contract(bytes(bad),sha(bad),f['aux'],patches,AUX)
        badaux=bytearray(f['aux']);badaux[-1]=1
        with self.assertRaises(ValueError):make_contract(f['target'],sha(f['target']),bytes(badaux),patches,AUX)
    def test_bounded_filename_api(self):
        f=self.f;c=f['generated']['contract'];default=generate(c)
        prior=json.loads((HERE.parent/'private/run-02-success/manifest.json').read_text()) if (HERE.parent/'private/run-02-success/manifest.json').exists() else None
        if prior:self.assertEqual(sha(default['exe']),prior['files']['WRAP.EXE']['sha256'])
        alias=generate(c,target_name='SLPS_025.30;1');self.assertLessEqual(alias['code_data_bytes'],2048)
        self.assertEqual(default['labels']['code_end'],alias['labels']['code_end'])
        named=dict(f,generated=alias);m=LoaderMachine(named)
        m.files['cdrom:\\SLPS_025.30;1']=m.files.pop('cdrom:\\TARGET.EXE;1')
        r=m.execute();r['case']='bounded_original_boot_filename';self.results.append(r);self.assertTrue(r['success'])
        for bad in ['', 'TARGET.EXE', 'TARGET.EXE;2', 'TARGET.EXE;01', '../TARGET.EXE;1', 'cdrom:TARGET.EXE;1', '\\TARGET.EXE;1', 'TARGET.EXE;1/EXTRA', 'TARGET.EXE;1\0', 'Ａ.EXE;1', 'target.exe;1', 'TOO_LONG9.EXE;1', 'TARGET.TOOLONG;1', 'WRAP.EXE;1', 'SKIP.BIN;1', 'SYSTEM.CNF;1', None]:
            with self.subTest(name=repr(bad)):
                with self.assertRaises(ValueError):generate(c,target_name=bad)
    def test_delay_slots_are_explicit(self):
        rows=self.f['generated']['rows'];code_end=self.f['generated']['labels']['code_end']
        for i,r in enumerate(rows):
            if r['pc']>=code_end:break
            op=r['word']>>26;fn=r['word']&63
            if op in (35,36):self.assertEqual(rows[i+1]['word'],0)
            if op in (2,3,4,5) or (op==0 and fn==8):
                self.assertNotIn(rows[i+1]['word']>>26,(2,3,4,5,35,36))

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests);result=unittest.TextTestRunner(verbosity=2).run(suite)
    if result.wasSuccessful():
        out=HERE.parent/'private/model-results.json';out.write_text(json.dumps(dict(passed=True,results=Tests.results),indent=2)+'\n')
    raise SystemExit(not result.wasSuccessful())
