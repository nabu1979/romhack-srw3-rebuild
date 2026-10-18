#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct CPUState {uint32_t cop0[32];} CPUState;
static CPUState cpu;
static uint32_t* sr_ptr;
static unsigned g_host_store_depth,g_dma_exec_depth;
static uint32_t ram_live=0x200000;
#define RAM_LIVE ram_live
#define DIRTY_RAM_PAGE_SHIFT 12
static unsigned char dummy;
static unsigned char* text_ref_image=&dummy;
static uint32_t text_ref_lo=0x10000,text_ref_hi=0x13c800;
static uint32_t overlay_watch_bitmap[64],g_dirty_ram_exec_page_bitmap[64];
void (*g_overlay_flush_pending_cycles)(void);
#include "plain_word.inc"
static unsigned checks;
static void check(int ok){++checks;if(!ok){fputs("plain word FAIL\n",stderr);exit(1);}}
static void callback(void){check(0);}
int main(void){
    const uint32_t addr=0x801ff010,page=(addr&0x1fffffff)>>12,bit=1u<<(page&31);
    sr_ptr=&cpu.cop0[12];check(srw_visual_wait_plain_word(&cpu,addr));
    g_overlay_flush_pending_cycles=callback;check(!srw_visual_wait_plain_word(&cpu,addr));
    check(g_overlay_flush_pending_cycles==callback);g_overlay_flush_pending_cycles=0;
    overlay_watch_bitmap[page>>5]=bit;check(!srw_visual_wait_plain_word(&cpu,addr));check(overlay_watch_bitmap[page>>5]==bit);overlay_watch_bitmap[page>>5]=0;
    g_dirty_ram_exec_page_bitmap[page>>5]=bit;check(!srw_visual_wait_plain_word(&cpu,addr));check(g_dirty_ram_exec_page_bitmap[page>>5]==bit);g_dirty_ram_exec_page_bitmap[page>>5]=0;
    g_dma_exec_depth=1;check(!srw_visual_wait_plain_word(&cpu,addr));g_dma_exec_depth=0;
    g_host_store_depth=1;check(!srw_visual_wait_plain_word(&cpu,addr));g_host_store_depth=0;
    cpu.cop0[12]=0x10000;check(!srw_visual_wait_plain_word(&cpu,addr));cpu.cop0[12]=0;
    ram_live=0x800000;check(!srw_visual_wait_plain_word(&cpu,addr));ram_live=0x200000;
    check(!srw_visual_wait_plain_word(&cpu,addr+1));check(!srw_visual_wait_plain_word(&cpu,0x80010000));
    check(!srw_visual_wait_plain_word(0,addr));
    sr_ptr=0;check(!srw_visual_wait_plain_word(&cpu,addr));
    printf("PASS %u checks\n",checks);return 0;
}
