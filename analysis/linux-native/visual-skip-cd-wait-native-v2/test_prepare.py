#!/usr/bin/env python3
from pathlib import Path
import hashlib,unittest
import prepare as p
TEST_SHA='e85a69f91587b1a33c9e52334bf14115192b8040129cce19c163409eae730985'
class Test(unittest.TestCase):
 def test_source_prepare(self):
  out=p.prepare(p.ROOT/'private/visual-cd-wait-native-v1');self.assertEqual(set(out),{'runtime/src/psx_cycles.c'})
  b=p.HERE/'.build';b.mkdir(exist_ok=True);(b/'runtime_cycles.inc').write_bytes(out['runtime/src/psx_cycles.c'])
  raw=(p.HERE.parent/'visual-skip-cd-wait-v1/test_api.c').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),TEST_SHA)
  t=raw.decode().replace('int main(void){','static int original_api_main(void){').replace('reset();psx_cycle_sample_period=1;CHECK(!srw_cd_wait_clock_snapshot(&c));','reset();psx_cycle_sample_period=1;psx_cycle_sample_hook=sample_note;s_next_cycle_sample=0;CHECK(!srw_cd_wait_clock_snapshot(&c));')
  t=t.replace(' puts("PASS source-backed',' return 0;\n puts("PASS source-backed')
  prefix='''#include <stdint.h>
static uint64_t sample_notes,sample_last,sample_weight;
static void sample_note(uint64_t cycle,uint32_t periods){++sample_notes;sample_last=cycle;sample_weight+=periods;}
'''
  extra='''
static void sample_ready(void){reset();sample_notes=sample_last=sample_weight=0;psx_cycle_sample_period=4096;psx_cycle_sample_hook=sample_note;s_next_cycle_sample=1600;psx_devices_recompute_deadline();}
int main(void){
 CHECK(original_api_main()==0);SrwCdClock c;CPUState cpu={0};SrwCdIrq irq;uint32_t polls,room;
 sample_ready();for(unsigned i=0;i<5;++i)original_loop();CHECK(!sample_notes);for(unsigned i=0;i<2;++i)original_loop();
 Result expected=result();uint64_t expected_next=s_next_cycle_sample,expected_last=sample_last,expected_weight=sample_weight;CHECK(sample_notes==1);
 sample_ready();CHECK(srw_cd_wait_clock_snapshot(&c)&&c.distance==600);CHECK(!srw_cd_wait_clock_apply(&c,600));CHECK(!sample_notes);
 CHECK(srw_cd_wait_irq_snapshot(&cpu,&irq)&&srw_cd_wait_gpu_snapshot(&polls,&room));
 CHECK(srw_cd_wait_gpu_apply(polls,5)&&srw_cd_wait_irq_apply(&cpu,&irq,95)&&srw_cd_wait_clock_apply(&c,480));
 CHECK(!sample_notes&&s_next_cycle_sample==1600);for(unsigned i=0;i<2;++i)original_loop();Result now=result();
 CHECK(!memcmp(&expected,&now,sizeof now));CHECK(sample_notes==1&&sample_last==expected_last&&sample_weight==expected_weight&&s_next_cycle_sample==expected_next);
 // The helper's initialization/rewind and due branches stay in original code.
 for(unsigned k=0;k<4;++k){sample_ready();if(k==0)s_next_cycle_sample=0;if(k==1)s_next_cycle_sample=psx_cycle_count;if(k==2)s_next_cycle_sample=psx_cycle_count+4097;if(k==3)s_next_cycle_sample=psx_cycle_count-1;
  Result before=result();uint64_t next=s_next_cycle_sample;CHECK(!srw_cd_wait_clock_snapshot(&c));Result after=result();CHECK(!memcmp(&before,&after,sizeof before)&&!sample_notes&&next==s_next_cycle_sample);
 }
 sample_ready();psx_cycle_sample_period=0;CHECK(srw_cd_wait_clock_snapshot(&c));CHECK(srw_cd_wait_clock_apply(&c,480)&&!sample_notes);
 sample_ready();psx_cycle_sample_hook=NULL;CHECK(srw_cd_wait_clock_snapshot(&c));CHECK(srw_cd_wait_clock_apply(&c,480)&&!sample_notes);
 // Active period changes are revalidated; no stale prior ticket can cross it.
 sample_ready();CHECK(srw_cd_wait_clock_snapshot(&c));psx_cycle_sample_period=100;CHECK(!srw_cd_wait_clock_apply(&c,480)&&!sample_notes&&psx_cycle_count==1000);
 sample_ready();CHECK(srw_cd_wait_clock_snapshot(&c));s_next_cycle_sample=1200;CHECK(!srw_cd_wait_clock_apply(&c,480)&&!sample_notes&&psx_cycle_count==1000);
 // Checked C+period arithmetic: do not rely on uint64 wrap in the original helper.
 for(unsigned k=0;k<2;++k){sample_ready();psx_cycle_count=UINT64_MAX-100;s_devices_synced_cycle=psx_cycle_count-20;psx_next_service_cycle=UINT64_MAX;s_next_watchdog=s_next_pc_sample=UINT64_MAX;s_next_cycle_sample=psx_cycle_count+50;psx_cycle_sample_period=k?100:101;CHECK(!srw_cd_wait_clock_snapshot(&c)&&!sample_notes);}
 sample_ready();psx_cycle_count=UINT64_MAX-200;s_devices_synced_cycle=psx_cycle_count-20;psx_next_service_cycle=UINT64_MAX;s_next_watchdog=s_next_pc_sample=UINT64_MAX;s_next_cycle_sample=psx_cycle_count+150;psx_cycle_sample_period=150;
 CHECK(srw_cd_wait_clock_snapshot(&c)&&c.distance==50);CHECK(!srw_cd_wait_clock_apply(&c,50));CHECK(srw_cd_wait_clock_apply(&c,49)&&!sample_notes);
 puts("PASS sample deadline differential: original callback timing/order retained; due/rewind/uninitialized/stale/overflow refusal; disabled sampler stays disabled");
}
'''
  (b/'test_api.c').write_text(prefix+t+extra)
if __name__=='__main__':unittest.main()
