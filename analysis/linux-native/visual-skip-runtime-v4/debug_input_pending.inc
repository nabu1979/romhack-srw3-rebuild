/* Non-consuming capability probe. Scheduled routes count as pending too.
 * Emulation-thread only; never call the frame-consuming override getters. */
int debug_server_input_override_pending(void)
{
    return s_input_route_active || s_input_override >= 0 ||
           s_input_override_p2 >= 0 || s_axis_override || s_trigger_override ||
           s_host_layer || s_pad_type_override >= 0 ||
           s_pad_connected_override[0] >= 0 || s_pad_connected_override[1] >= 0;
}

