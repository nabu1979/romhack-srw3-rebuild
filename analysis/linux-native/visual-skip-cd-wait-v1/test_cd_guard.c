#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);abort();}}while(0)
#include "runtime_cd.inc"
uint64_t psx_cycle_count=1000;
static int dma_active;
int dma_cdrom_transfer_active(void){return dma_active;}
static void reset(void){
 cdda_playing=cdda_data_end_pending=xa_data_end_pending=s_lid_irq_pending=0;
 memset(&s_lid,0,sizeof s_lid);memset(&pending,0,sizeof pending);memset(&queued_cmd,0,sizeof queued_cmd);
 pending_dataready=0;pending_present_due=0;s_warm_route_active=0;
 irq_flag=irq_enable=0;cdrom_intc_request_latched=0;cdrom_irq_present_due=0;
 reading=1;read_delay=2000;g_disc_speed_divisor=1;xa_stream_active=0;mode_reg=0;
 s_accel_block_accum=0;dma_active=0;
}
int main(void){
 reset();CHECK(srw_cd_wait_cd_distance(980)==1980);CHECK(read_delay==2000);
 cdda_playing=1;cdda_delay=10;CHECK(!srw_cd_wait_cd_distance(980));CHECK(cdda_delay==10);
 reset();cdda_data_end_pending=1;CHECK(!srw_cd_wait_cd_distance(980));
 reset();xa_data_end_pending=1;CHECK(!srw_cd_wait_cd_distance(980));
 reset();queued_cmd.pending=1;CHECK(!srw_cd_wait_cd_distance(980));
 reset();s_lid.physical_open=1;s_lid.close_due=1100;CHECK(!srw_cd_wait_cd_distance(980));
 reset();s_lid_irq_pending=1;CHECK(!srw_cd_wait_cd_distance(980));
 reset();s_lid.shell_open_latched=1;CHECK(!srw_cd_wait_cd_distance(980));
 reset();pending_dataready=1;CHECK(!srw_cd_wait_cd_distance(980));
 reset();pending_present_due=1100;CHECK(!srw_cd_wait_cd_distance(980));
 reset();s_warm_route_active=1;CHECK(!srw_cd_wait_cd_distance(980));
 reset();pending.pending=1;pending.due_cyc=1100;CHECK(srw_cd_wait_cd_distance(980)==100);
 pending.due_cyc=1000;CHECK(!srw_cd_wait_cd_distance(980));CHECK(pending.pending==1);
 reset();irq_enable=1;irq_flag=1;cdrom_irq_present_due=1050;CHECK(srw_cd_wait_cd_distance(980)==50);
 cdrom_irq_present_due=0;CHECK(!srw_cd_wait_cd_distance(980));
 cdrom_irq_present_due=1000;CHECK(!srw_cd_wait_cd_distance(980));
 cdrom_intc_request_latched=1;CHECK(srw_cd_wait_cd_distance(980)==1980);
 reset();g_disc_speed_divisor=4;irq_flag=1;s_accel_block_accum=authentic_sector_period()-20;
 CHECK(!srw_cd_wait_cd_distance(980));CHECK(s_accel_block_accum==authentic_sector_period()-20);
 s_accel_block_accum=authentic_sector_period()+20;CHECK(!srw_cd_wait_cd_distance(980));
 dma_active=1;CHECK(srw_cd_wait_cd_distance(980)==1980);
 reset();read_delay=20;CHECK(!srw_cd_wait_cd_distance(980));
 reset();reading=0;CHECK(srw_cd_wait_cd_distance(980)==UINT32_MAX);
 puts("PASS pinned CD guard: CDDA, queued/end/lid/data/accelerated-hold rejection; pending/read/IRQ exclusive ceilings");
}
