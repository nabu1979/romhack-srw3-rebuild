// Completed original-leaf replay; no guest reads are logged and no guest write
// or guest call is made here. The selected edge runs on the normal dispatcher.
namespace {
srw_drain_v1::Core drain_core;
bool drain_requested()noexcept {
 static const bool value=[](){const int saved=errno;const auto*p=std::getenv("PSX_SRW_SEMANTIC_HP_DRAIN");const bool r=p&&std::strcmp(p,"fixture-v1")==0;errno=saved;return r;}();return value;
}
void drain_reset()noexcept {drain_core.reset();}
void drain_report()noexcept {
 if(drain_core.armed()){event("failed-drain-unfinished");stop();}
 if(!drain_requested())return;
 const int saved=errno;
 std::fprintf(stderr,"[srw-semantic-hp-drain] added=%u completed_sides=%u\n",drain_core.added(),drain_core.completed_sides());std::fflush(stderr);errno=saved;
}
unsigned drain_unsupported(unsigned target)noexcept {if(drain_core.armed()){event("failed-drain-owner");stop();}return target;}
}
extern "C" unsigned srw_semantic_drain_return(const CPUState*cpu,unsigned target) {
 struct RestoreErrno{int saved=errno;~RestoreErrno(){errno=saved;}} restore_errno;
 if(!enabled()||!drain_requested())return target;
 synchronize(srw_visual_skip_host_timeline_serial());
 if(owner.state()!=State::installed)return drain_unsupported(target);
 if(!cpu){event("failed-drain-owner");stop();}
 if(target!=0x800cc7ccu||cpu->gpr[31]!=target)return drain_unsupported(target);
 if(busy||!srw_visual_skip_host_active()||memory_get_ram_ptr()!=context.ram||memory_get_ram_bytes()!=0x200000){event("failed-drain-owner");stop();}
 context.cpu=cpu;
 if(!srw_semantic_health()){event("failed-drain-binding");stop();}
 if(cpu->write_half!=psx_write_half||g_overlay_flush_pending_cycles||g_dma_exec_depth||g_psx_render_pass_active||g_ls_mode||g_ls_replay_active||g_ds_recording||g_psx_precise_slice||psx_get_in_exception()||!srw_semantic_no_frame_hooks())return drain_unsupported(target);
 srw_drain_v1::View v{};v.epoch=owner.timeline();v.battle=battle;
 v.sp=cpu->gpr[29];v.gp=cpu->gpr[28];v.s0=cpu->gpr[16];v.s1=cpu->gpr[17];
 if((v.sp&3)||v.sp<0x801f0000u||v.sp>0x801fffe8u)return drain_unsupported(target);
 v.saved_s0=u(v.sp+16);v.saved_ra=u(v.sp+20);v.p=u(0x80151450);v.scene=u(0x80156cb8);
 constexpr unsigned S=0x80156cb8,T=0x80153350,A=0x8018201c;
 for(unsigned i=0;i<3;++i){v.queue[i]=u(S+1904+2*i,2);v.done[i]=u(S+1910+i,1);}
 for(unsigned i=0;i<2;++i){v.counts[i]=u(S+1913+i,1);const auto result=i?0x8013c108u:0x8013c110u;v.flags[i]=u(result,2);v.amount[i]=u(result+2,2);v.remainder[i]=u(result+4,2);const auto d=i?0x8015d948u:0x8015a428u;v.hp[i]=u(d+14,2);v.max_hp[i]=u(d+16,2);v.en[i]=u(d+18,2);v.pending_en[i]=u(d+24,2);v.receiving_en[i]=u(d+27,1);}
 v.task_retired=u(T+2,2)==64&&u(T+16)==A&&!(u(A+8*40)&1)&&u(A+8*40+16)==0&&u(A+8*40+20)==0;
 for(unsigned i=0;i<32;++i)if(u(T+520+16*i+1,1)==8)v.task_retired=false;
 v.supported=u(0x8015bd3c)==0x8005be78u&&u(0x8015bd44)==0x800cc748u;
 for(unsigned a:std::array<unsigned,5>{{S+1904,S+1908,0x8015a434u,0x8015a438u,0x8015d954u}})if(!srw_visual_wait_plain_word(cpu,a))v.supported=false;
 if(!srw_visual_wait_plain_word(cpu,0x8015d958u))v.supported=false;
 const auto decision=drain_core.completed_return(v);
 if(decision==srw_drain_v1::Decision::stop){event("failed-drain-trajectory");stop();}
 return decision==srw_drain_v1::Decision::replay?0x800cc7c4u:target;
}
