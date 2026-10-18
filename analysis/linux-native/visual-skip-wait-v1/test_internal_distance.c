#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int s_in_device_service,psx_in_device_service;
static uint32_t g_psx_cyc_batch;
static uint32_t* g_psx_cyc_local_acc;
static uint64_t psx_cycle_count,s_devices_synced_cycle,psx_next_service_cycle;
static uint32_t next_internal;
static uint32_t devices_cycles_to_next_internal_event(void){return next_internal;}
#include "internal_distance.inc"
static unsigned checks;
static void check(int ok){++checks;if(!ok){fputs("distance FAIL\n",stderr);exit(1);}}
int main(void){
    psx_cycle_count=1000;s_devices_synced_cycle=900;psx_next_service_cycle=2000;next_internal=768;
    check(srw_visual_wait_internal_distance()==668);
    psx_next_service_cycle=1050;check(srw_visual_wait_internal_distance()==50);
    next_internal=100;check(srw_visual_wait_internal_distance()==0);
    next_internal=99;check(srw_visual_wait_internal_distance()==0);
    next_internal=768;psx_next_service_cycle=0;check(srw_visual_wait_internal_distance()==0);
    psx_next_service_cycle=1000;check(srw_visual_wait_internal_distance()==0);
    psx_next_service_cycle=2000;s_in_device_service=1;check(srw_visual_wait_internal_distance()==0);s_in_device_service=0;
    psx_in_device_service=1;check(srw_visual_wait_internal_distance()==0);psx_in_device_service=0;
    g_psx_cyc_batch=1;check(srw_visual_wait_internal_distance()==0);g_psx_cyc_batch=0;
    g_psx_cyc_local_acc=&g_psx_cyc_batch;check(srw_visual_wait_internal_distance()==0);g_psx_cyc_local_acc=0;
    s_devices_synced_cycle=1000;check(srw_visual_wait_internal_distance()==768);
    printf("PASS %u checks\n",checks);return 0;
}
