/* Read-only, mask-blind limit for the title-scoped whole-loop compressor. */
uint32_t srw_visual_wait_internal_distance(void) {
    if (s_in_device_service || psx_in_device_service || g_psx_cyc_batch ||
        g_psx_cyc_local_acc || psx_next_service_cycle <= psx_cycle_count)
        return 0;
    uint64_t distance = devices_cycles_to_next_internal_event();
    const uint64_t lag = psx_cycle_count > s_devices_synced_cycle
        ? psx_cycle_count - s_devices_synced_cycle : 0;
    if (distance <= lag) return 0;
    distance -= lag;
    const uint64_t service = psx_next_service_cycle - psx_cycle_count;
    if (service < distance) distance = service;
    return distance > UINT32_MAX ? UINT32_MAX : (uint32_t)distance;
}
