/* Non-mutating admission check for the single source-proven stack word. */
int srw_visual_wait_plain_word(const CPUState *cpu, uint32_t addr) {
    extern void (*g_overlay_flush_pending_cycles)(void);
    if (!cpu || !sr_ptr || sr_ptr != &cpu->cop0[12] || (*sr_ptr & 0x10000u) ||
        g_host_store_depth || g_dma_exec_depth || g_overlay_flush_pending_cycles ||
        (addr & 3u) || addr < 0x8013C810u || addr > 0x801FFFF0u ||
        RAM_LIVE != 0x200000u) return 0;
    const uint32_t phys = addr & 0x1FFFFFFFu;
    if (text_ref_image && phys >= text_ref_lo && phys < text_ref_hi) return 0;
    const uint32_t page = phys >> DIRTY_RAM_PAGE_SHIFT;
    const uint32_t bit = 1u << (page & 31u);
    return !(overlay_watch_bitmap[page >> 5] & bit) &&
           !(g_dirty_ram_exec_page_bitmap[page >> 5] & bit);
}
