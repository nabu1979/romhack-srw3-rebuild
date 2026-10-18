#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);abort();}}while(0)
#include "runtime_sio.inc"
int main(void){
 sio_irq_pending=0;sio_irq_countdown=0;CHECK(srw_cd_wait_sio_quiet());
 sio_irq_pending=1;CHECK(!srw_cd_wait_sio_quiet());sio_irq_countdown=1;CHECK(srw_cd_wait_sio_quiet());sio_irq_pending=0;
#if SIO_MODEL_CYCLE_PACED
 g_sio_timing_active=1;sio_shift_active=1;sio_shift_remaining=0;CHECK(!srw_cd_wait_sio_quiet());
 sio_shift_remaining=1;CHECK(srw_cd_wait_sio_quiet());sio_shift_active=0;
 sio_pending_ack=1;sio_ack_remaining=-1;CHECK(!srw_cd_wait_sio_quiet());
 sio_ack_remaining=1;CHECK(srw_cd_wait_sio_quiet());
#endif
 puts("PASS pinned SIO guard: overdue active shift/ACK/IRQ rejected without servicing");
}
