#ifndef SRW_TEST_RUNTIME_BRIDGE
static void diagnostic_test(){
    {Fixture f;f.request();check(f.h.reports==0,"no diagnostic output per input or VM event");f.reach_animation();
     check(f.h.reports==1,"one summary on existing animation hook");
     check(f.h.reported.get(AdmissionDecision::request_created)==1&&f.h.reported.get(AdmissionDecision::animation_hook)==1,"request and animation decisions counted");
     check(f.h.reported.get(AdmissionDecision::publish_valid)>=2&&f.h.reported.get(AdmissionDecision::prompt_open)==1,"input publish and owned prompt counted");
     check(f.h.reported.get(AdmissionDecision::sample_wait)>=1&&f.h.reported.get(AdmissionDecision::host_begin_refused)==0,"accepted path has prior wait and no host refusal");}
    {Fixture f;f.prompt();f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reports==1&&f.h.reported.get(AdmissionDecision::animation_stage_reject)==1&&f.h.begins==0,"animation hook without request identifies stage refusal");}
    {Fixture f;f.prompt();f.enter_confirm();f.confirm();f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reported.get(AdmissionDecision::packet_floor_wait)==1,"same-generation packet is not fresh release");}
    {Fixture f;f.prompt();f.sample(0,0,0,false);f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reported.get(AdmissionDecision::publish_invalid)==1&&f.h.reported.get(AdmissionDecision::sample_invalid)==1,"invalid packet classification never output values");}
    {Fixture f;f.prompt();f.packet(0,0,0);f.enter_confirm();f.g[29]^=4;f.confirm();f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reported.get(AdmissionDecision::confirm_owner_reject)==1,"confirm owner rejection counted");}
    {Fixture f;f.request();f.reach_animation(false);f.put(0x8013c110,0,2);f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reported.get(AdmissionDecision::animation_route_reject)==1&&f.h.begins==0,"route failure remains no host attempt");}
    {Fixture f;f.request();f.h.allow=false;f.reach_animation();
     check(f.h.reported.get(AdmissionDecision::host_begin_refused)==1&&!f.h.on,"host refusal distinguished from decoder rejection");}
    {Fixture f;f.request();f.reach_animation(false);f.note(SRW_VISUAL_ANIMATION_BEGIN,0,0,false);
     check(f.h.reported.get(AdmissionDecision::native_reject)==1&&f.h.reports==1,"animation native failure still emits summary");}
    {Fixture f;f.request();f.h.restore();f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reported.get(AdmissionDecision::request_created)==0&&f.h.reported.get(AdmissionDecision::animation_hook)==1,"diagnostic generation resets with host restore");}
    {Fixture f;f.request();f.reach_animation(false);f.g[31]^=4;f.put(0x8013c110,0,2);f.put(0x8013c108,0,2);f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reported.get(AdmissionDecision::animation_ra_reject)==1&&
           f.h.reported.get(AdmissionDecision::animation_primary_flag_reject)==0&&
           f.h.reported.get(AdmissionDecision::animation_secondary_flag_reject)==0,"early caller rejection short circuits flags");}
    {Fixture f;f.request();f.reach_animation(false);f.put(0x8013c110,0,2);f.put(0x8013c108,0,2);f.note(SRW_VISUAL_ANIMATION_BEGIN);
     check(f.h.reported.get(AdmissionDecision::animation_primary_flag_reject)==1&&
           f.h.reported.get(AdmissionDecision::animation_secondary_flag_reject)==0,"first flag rejection short circuits second flag");}
    {AdmissionCounters c;auto i=static_cast<unsigned>(AdmissionDecision::input_begin);c.values[i]=UINT64_MAX;c.add(AdmissionDecision::input_begin);
     check(c.values[i]==UINT64_MAX,"diagnostic counters saturate");const auto before=c.values;c.add(static_cast<AdmissionDecision>(999));
     check(c.values==before&&c.get(static_cast<AdmissionDecision>(999))==0,"invalid category cannot index outside fixed counters");}
}
#endif
