static void idempotent_test(){
    ready();srw_test_planner_reset_calls=0;
    const auto cycle=psx_cycle_count,stores=g_guest_store_count;
    for(unsigned i=0;i<1000;++i)srw_visual_wait_note(&cpu,0x80000000,1,0);
    check(srw_test_planner_reset_calls==(SRW_TEST_OPTIMIZED?0u:1000u),"empty detector does not need repeated full clearing");
    check(writes==0&&services==0&&cycle==psx_cycle_count&&stores==g_guest_store_count,"empty invalidations have no guest mutation");
    ready();passes(3,1,1,true);check(native_evidence_valid,"learned detector has evidence owner");
    srw_test_planner_reset_calls=0;
    for(unsigned i=0;i<1000;++i)srw_visual_wait_note(&cpu,0x80000000,1,0);
    check(srw_test_planner_reset_calls==(SRW_TEST_OPTIMIZED?1u:1000u),"first invalidation clears live evidence exactly once");
    check(!native_evidence_valid&&native_evidence_cpu==nullptr,"invalidation clears native ownership");
    passes(3,1,1,true);check(writes==0,"skip of redundant clears does not retain old streak");
    srw_visual_wait_boundary(0);srw_test_planner_reset_calls=0;
    for(unsigned i=0;i<1000;++i)srw_visual_wait_reset();
    check(srw_test_planner_reset_calls==(SRW_TEST_OPTIMIZED?0u:1000u),"repeated inactive boundary reset is idempotent");
}
