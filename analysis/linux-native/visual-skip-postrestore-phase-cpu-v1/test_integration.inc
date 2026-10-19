static void shutdown(Fixture& f){f.put(0x80150d20,0x80011e61);f.dispatch(0x80018461,0x70,0x0f,0x800d46d4,7);}
static void setup(Fixture& f){f.dispatch(0x80011e62,5,0xfc,0x80069de0,6);f.ret(0xf000);}
static void publish(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013862,0x80,0x0c,0x8008550c,7);f.ret(0xd002);}
static void fade(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013869,0x70,0x46,0x800d46d4,7);f.ret(0x6002);}
static void close(Fixture& f){f.dispatch(0x801606ad,0x30,0,0x80061234,8);f.commit_enter();f.tail();}
int main(){
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);shutdown(f);f.ret(0x9000);shutdown(f);f.ret(0x9000);shutdown(f);f.ret(0x6001);setup(f);publish(f);fade(f);close(f);
  check(f.h.ends==1&&f.h.cancels==0&&f.h.reports==1&&f.h.summary.valid&&f.h.clock_reads==5,"one exact five-clock normal summary");for(auto ns:f.h.summary.cpu_ns)check(ns==1000,"exact boundary interval");f.tail();check(f.h.reports==1,"tail duplicate inert");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);shutdown(f);f.ret(0x6001);publish(f);fade(f);close(f);check(f.h.ends==1&&!f.h.summary.valid&&f.h.summary.incomplete&&f.h.summary.error&&f.h.clock_reads==1,"missing boundary invalidates diagnostic only");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);shutdown(f);f.ret(0x6001);setup(f);publish(f);publish(f);fade(f);close(f);check(f.h.ends==1&&f.h.summary.error&&!f.h.summary.valid&&f.h.clock_reads==3,"unexpected duplicate publish invalidates only diagnostic");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);shutdown(f);f.ret(0x6001);f.note(999);check(f.h.cancels==1&&f.h.reports==1&&f.h.summary.incomplete&&f.h.clock_reads==1,"cancel incomplete, no final clock");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);shutdown(f);f.h.restore();f.note(SRW_VISUAL_INPUT_BEGIN);check(f.h.reports==0,"old timeline summary discarded");}
 {Fixture f;f.h.allow=false;f.request();f.reach_animation();check(f.h.reports==0&&!f.h.clock_reads,"refused begin zero clocks");}
 {Fixture f;f.h.phase_enabled=false;f.request();f.reach_animation();f.ret(0xf000);shutdown(f);f.ret(0x6001);setup(f);publish(f);fade(f);close(f);check(f.h.ends==1&&!f.h.reports&&!f.h.clock_reads,"opt-out zero clocks, normal lifecycle");}
 for(unsigned bad=0;bad<4;++bad){Fixture f;f.request();f.reach_animation();f.ret(0xf000);shutdown(f);f.ret(0x6001);
  if(bad==0)f.put(0x80150d08,0);
  f.dispatch(bad==1?0x80011e63:0x80011e62,5,bad==2?0xfd:0xfc,bad==3?0x80069e40:0x80069de0,6);f.ret(0xf000);
  check(f.h.clock_reads==1,"wrong captured owner/site/sub/target cannot add clock");}
 std::printf("PASS %u actual decoder phase checks; synthetic fixture only\n",checks);
}
