static void native_evidence_test(){
    ready();g_dirty_interp_active=1;passes(4,1,1,true);
    check(writes==1&&applications==1,"pinned native edges apply inside dirty dispatch with dispatcher duplicates");
    check(services==0,"native-origin path keeps event-free prefix");
    const auto applied=writes;srw_visual_wait_note(&cpu,0x800fd010,1,0);
    check(writes==applied,"generic notification after application never reapplies");
    srw_visual_wait_boundary(0);
    ready();g_dirty_interp_active=1;passes(12,1,0,true);
    check(writes==0&&applications==0,"generic boundaries alone never learn or apply inside dirty wrapper");
    ready();passes(12,1,0,true);check(writes==0,"generic boundaries alone never apply even outside dirty wrapper");
    ready();passes(8,1,2,true);check(writes==0,"invalid origin enum never grants native authority");
    ready();passes(3,1,1,true);srw_visual_wait_note(&cpu,0x800fd010,0,0);passes(3,1,1,true);
    check(writes==0,"unsafe duplicate resets native evidence before identity check");
    ready();passes(3,1,1,true);srw_visual_wait_note(&cpu,0x80000000,1,0);passes(3,1,1,true);
    check(writes==0,"other PC invalidates native ownership");
    ready();srw_visual_wait_note(&cpu,0x800fd010,1,1);CPUState other=cpu;
    srw_visual_wait_note(&other,0x800fd010,1,0);
    check(!native_evidence_valid&&writes==0,"identical other CPU cannot inherit native evidence");
    ready();passes(3,1,1,true);other=cpu;srw_visual_wait_note(&other,0x800fd010,1,1);passes(3,1,1,true);
    check(writes==0,"trusted native CPU changes cannot bridge prior learning");
    for(unsigned field=0;field<23;++field){
        ready();srw_visual_wait_note(&cpu,0x800fd010,1,1);
        check(native_evidence_valid,"trusted source seeds duplicate identity");
        switch(field){
        case 0:++generation;break;case 1:++psx_cycle_count;break;case 2:++g_guest_store_count;break;
        case 3:++g_mmio_access_count;break;case 4:put(cpu.gpr[29]+16,9999);break;case 5:put(0x80125550,9);break;
        case 6:cpu.gpr[5]^=1;break;case 7:++cpu.hi;break;case 8:++cpu.lo;break;
        case 9:++cpu.read_absorb[32];break;case 10:cpu.read_absorb_which=1;break;
        case 11:cpu.read_fudge=0;break;case 12:cpu.ld_which_t=0;break;case 13:++cpu.ld_absorb;break;
        case 14:++cpu.muldiv_ts_done;break;case 15:++cpu.gte_ts_done;break;
        case 16:--distance;break;case 17:cpu.gpr[29]-=4;break;case 18:native_registered=false;break;
        case 19:g_overlay_flush_pending_cycles=[](){};break;case 20:g_psx_precise_slice=1;break;
        case 21:plain_word=false;break;case 22:host_active=false;break;
        }
        srw_visual_wait_note(&cpu,0x800fd010,1,0);
        check(!native_evidence_valid&&writes==0,"changed duplicate or safety condition invalidates evidence without application");
    }
    ready();passes(3,1,1,true);srw_visual_wait_reset();passes(3,1,1,true);
    check(writes==0,"reset discards both learned plan and native identity");
    srw_visual_wait_boundary(0);
}
