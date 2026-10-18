extern "C" int srw_visual_skip_host_begin(uint64_t epoch, uint64_t battle,
                                           uint64_t prompt, uint64_t serial) {
    SrwVisualHostOps host;
    const srw3::visual_skip::Lease lease{{epoch, battle, prompt}, serial};
    if (s_srw_visual_checking_health) {
        s_srw_visual_health_reentered = true;
        srw_visual_admission_record(SrwVisualAdmission::reentrant);
        return 0;
    }
    SrwVisualAdmission input_reason = SrwVisualAdmission::unsupported_build;
    const auto cap = srw_visual_skip_capability(&input_reason);
    if (!s_srw_visual_scope.can_begin(lease, cap)) {
        srw_visual_admission_record(s_srw_visual_scope.active() ? SrwVisualAdmission::lease
            : srw_visual_admission_capability(cap, input_reason));
        return 0;
    }
    if (!srw_visual_skip_title_healthy()) {
        srw_visual_admission_record(SrwVisualAdmission::title_health);
        return 0;
    }
    if (!s_srw_visual_scope.begin(lease, cap, host)) {
        srw_visual_admission_record(SrwVisualAdmission::begin_transition);
        return 0;
    }
    srw_visual_admission_record(SrwVisualAdmission::accepted);
    srw_visual_skip_record(SrwVisualTransition::begin);
    return 1;
}
