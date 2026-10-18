#include <cerrno>
extern "C" void srw_semantic_note(const CPUState*,uint32_t,uint64_t,uint64_t,int,int){}
extern "C" int srw_semantic_health(void){return 1;}
extern "C" void srw_semantic_reentered(void){}
static void fade(Fixture& f,unsigned result){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013869,0x70,0x46,0x800d46d4,7);f.ret(result);}
static void close(Fixture& f){f.dispatch(0x801606ad,0x30,0,0x80061234,8);f.commit_enter();errno=EDOM;f.tail();check(errno==EDOM,"report preserves errno");}
int main(){
 Fixture f;f.request();f.reach_animation();f.ret(0xf000);fade(f,0x6002);close(f);
 f.h.restore();f.request();f.reach_animation();f.ret(0xf000);fade(f,0);fade(f,0x6002);close(f);
 f.h.restore();f.request();f.reach_animation();f.ret(0xf000);fade(f,0);errno=ERANGE;f.note(999);check(errno==ERANGE,"cancel report preserves errno");
 check(f.h.ends==2&&f.h.cancels==1,"actual bridge lifecycle preserved");
 std::printf("PASS %u bridge checks\n",checks);
}
