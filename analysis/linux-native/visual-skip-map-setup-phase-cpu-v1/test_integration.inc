static void setup(Fixture& f){f.dispatch(0x80011e62,5,0xfc,0x80069de0,6);f.ret(0xf000);}
static void inner(Fixture& f,unsigned result=0xf000){f.put(0x80150d20,0x80011e64);f.dispatch(0x8001385f,5,0x12,0x80069de0,7);f.ret(result);}
static void layout(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013878,0x80,1,0x8008550c,8);f.ret(0x6001);}
static void resources(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013899,0x81,0x0d,0x800a44a4,8);f.ret(0x6003);}
static void finalmap(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x800138bd,0x81,0x1d,0x800a44a4,8);f.ret(0xd002);}
static void publish(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013862,0x80,0x0c,0x8008550c,7);f.ret(0xd002);}
static void close(Fixture& f){f.dispatch(0x801606ad,0x30,0,0x80061234,8);f.commit_enter();f.tail();}
int main(){
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);inner(f);layout(f);resources(f);finalmap(f);publish(f);close(f);
  check(f.h.ends==1&&f.h.cancels==0&&f.h.reports==1&&f.h.summary.valid&&f.h.clock_reads==5,"one exact five-clock normal summary");for(auto ns:f.h.summary.cpu_ns)check(ns==1000,"exact boundary interval");f.tail();check(f.h.reports==1,"tail duplicate inert");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);layout(f);resources(f);finalmap(f);publish(f);close(f);check(f.h.ends==1&&!f.h.summary.valid&&f.h.summary.incomplete&&f.h.clock_reads==1,"absent inner caller cannot qualify deeper phase");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);inner(f,0x6001);layout(f);resources(f);finalmap(f);publish(f);close(f);check(f.h.ends==1&&f.h.summary.error&&f.h.clock_reads==1,"wrong inner return diagnostic invalid only");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);inner(f);layout(f);layout(f);resources(f);finalmap(f);publish(f);close(f);check(f.h.ends==1&&f.h.summary.error&&!f.h.summary.valid&&f.h.clock_reads==2,"duplicate phase diagnostic invalid only");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);f.note(999);check(f.h.cancels==1&&f.h.reports==1&&f.h.summary.incomplete&&f.h.clock_reads==1,"cancel incomplete without finish clock");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);f.h.restore();f.note(SRW_VISUAL_INPUT_BEGIN);check(f.h.reports==0,"old timeline discarded");}
 {Fixture f;f.h.allow=false;f.request();f.reach_animation();check(f.h.reports==0&&!f.h.clock_reads,"refused begin zero clocks");}
 {Fixture f;f.h.phase_enabled=false;f.request();f.reach_animation();f.ret(0xf000);setup(f);inner(f);layout(f);resources(f);finalmap(f);publish(f);close(f);check(f.h.ends==1&&!f.h.reports&&!f.h.clock_reads,"opt-out zero clocks normal lifecycle");}
 {Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);inner(f);
  f.dispatch(0x80013878,0x80,2,0x8008550c,8);f.ret(0x6001);layout(f);resources(f);finalmap(f);publish(f);close(f);
  check(f.h.ends==1&&f.h.summary.error&&!f.h.summary.valid&&f.h.clock_reads==1,"malformed candidate cannot be repaired by later valid sequence");}
 for(unsigned bad=0;bad<4;++bad){Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);inner(f);
  if(bad==0)f.put(0x80150d08,0);
  f.dispatch(bad==1?0x80013879:0x80013878,0x80,bad==2?2:1,bad==3?0x80085510:0x8008550c,8);f.ret(0x6002);
  check(f.h.clock_reads==1,"wrong captured owner/site/sub/target no clock");}
 std::printf("PASS %u actual decoder map phase checks; synthetic fixture only\n",checks);
}
