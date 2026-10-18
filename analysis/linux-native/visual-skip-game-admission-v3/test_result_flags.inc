static void result_flag_test(Fixture& f){
    for(unsigned v=0;v<=0xffffu;++v)
        check(ordinary_secondary_result(v)==(v==0||v==2||v==6),"exact halfword allowlist, no masked unknown bits");
    for(unsigned v:{0x10000u,0x10002u,0x10006u,0xffffffffu})
        check(!ordinary_secondary_result(v),"out-of-field values rejected by pure predicate");
    for(unsigned flag:{0u,2u,6u}){
        f.h.restore();f.put(0x8013c110,3,2);f.put(0x8013c108,flag,2);
        const auto begins=f.h.begins,ends=f.h.ends,cancels=f.h.cancels;
        f.request();f.reach_animation();check(f.h.on&&f.h.begins==begins+1,"source-backed secondary result begins");
        f.commit_enter();check(f.h.on&&f.h.ends==ends,"original commit entry never ends early");
        f.tail();check(!f.h.on&&f.h.ends==ends+1&&f.h.cancels==cancels,"each accepted form ends only at normal tail");
        f.tail();check(f.h.ends==ends+1,"duplicate tail cannot end another lease");
        f.ret(0x6001);f.prompt();check(!f.sample(0x80,0x80)&&!f.h.on,"held square cannot carry result scope to next battle");
    }
    for(unsigned flag:{1u,3u,4u,5u,7u,8u,10u,14u,0x10u,0x12u,0x16u,0x80u,0x82u,0x86u,0x102u,0x202u,0x402u,0x8002u,0xffffu}){
        f.h.restore();f.put(0x8013c110,3,2);f.put(0x8013c108,flag,2);
        const auto begins=f.h.begins,ends=f.h.ends,cancels=f.h.cancels;
        f.request();f.reach_animation();check(!f.h.on&&f.h.begins==begins&&f.h.ends==ends&&f.h.cancels==cancels,
            "context, orphan critical, lethal and special/unknown bits never begin");
    }
    for(unsigned primary:{0u,1u,2u,7u,9u,11u,15u,0xffffu}){
        f.h.restore();f.put(0x8013c110,primary,2);f.put(0x8013c108,6,2);
        const auto begins=f.h.begins;f.request();f.reach_animation();
        check(!f.h.on&&f.h.begins==begins,"primary profile remains exactly three");
    }
    for(unsigned flag:{0u,6u}){
        f.h.restore();f.put(0x8013c110,3,2);f.put(0x8013c108,flag,2);
        f.request();f.reach_animation();const auto ends=f.h.ends,cancels=f.h.cancels;
        f.commit_enter();f.g[16]^=1;f.tail();
        check(!f.h.on&&f.h.ends==ends&&f.h.cancels==cancels+1,"miss and critical malformed tail cancel, never end");
        f.h.restore();f.request();f.reach_animation();f.ret(0xf000);
        const auto ends2=f.h.ends,cancels2=f.h.cancels;
        f.dispatch(0x80014001,0x51,1,0x8006a5cc,8);
        check(!f.h.on&&f.h.ends==ends2&&f.h.cancels==cancels2+1,"unproven interactive script still cancels admitted result");
        f.h.restore();f.request();f.reach_animation();const auto ends3=f.h.ends,cancels3=f.h.cancels;
        f.h.restore();f.note(SRW_VISUAL_INPUT_BEGIN);
        check(!f.h.on&&f.h.ends==ends3&&f.h.cancels==cancels3+1,"restore releases result scope without normal-end claim");
    }
}
