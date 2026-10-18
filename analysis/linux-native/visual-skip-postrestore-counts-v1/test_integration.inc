static void fade(Fixture& f,unsigned result,unsigned variant=0){
 f.put(0x80150d20,variant==1?0x80011e61:0x80011e64);
 f.dispatch(variant==2?0x80013868:0x80013869,0x70,variant==3?0x45:0x46,0x800d46d4,7);f.ret(result);
}
static void close(Fixture& f){f.dispatch(0x801606ad,0x30,0,0x80061234,8);f.commit_enter();f.tail();}
int main(){
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);fade(f,0x6002);close(f);
  check(f.h.ends==1&&f.h.cancels==0&&f.h.reports==1&&f.h.summary.valid&&f.h.summary.immediate==1,"immediate classification at normal tail");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);fade(f,0);fade(f,0);fade(f,0x6002);close(f);
  check(f.h.reports==1&&f.h.summary.valid&&f.h.summary.pending==2&&f.h.summary.completion==1,"pending then completion");f.tail();check(f.h.reports==1,"duplicate tail no report");}
 for(unsigned variant=1;variant<=3;++variant){Fixture f;f.request();f.reach_animation();f.ret(0xf000);fade(f,0,variant);fade(f,0x6002);close(f);
  check(f.h.summary.valid&&f.h.summary.immediate==1&&!f.h.summary.pending,"unqualified existing calls not classified");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);fade(f,0);f.note(999);
  check(f.h.cancels==1&&f.h.reports==1&&!f.h.summary.valid&&f.h.summary.incomplete,"cancel incomplete one report");f.note(999);check(f.h.reports==1,"repeat cancel no report");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);fade(f,0);f.h.restore();f.note(SRW_VISUAL_INPUT_BEGIN);
  check(f.h.reports==0,"restore discards old timeline counters");}
 {Fixture f;f.h.allow=false;f.request();f.reach_animation();check(f.h.reports==0&&f.h.begins==0,"refused begin no counter session");}
 {Fixture f;f.h.counts_enabled=false;f.request();f.reach_animation();f.ret(0xf000);fade(f,0);fade(f,0x6002);close(f);
  check(f.h.ends==1&&f.h.reports==0,"diagnostic off keeps normal lifecycle");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);fade(f,0x6001);close(f);
  check(f.h.ends==1&&!f.h.summary.valid,"unexpected observed return does not change functional behavior");}
 std::printf("PASS %u actual decoder integration checks; synthetic fixture only\n",checks);
}
