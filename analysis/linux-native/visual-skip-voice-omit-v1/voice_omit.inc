// Explicit, scoped omission of future voice creation. No request is completed here.
namespace {
unsigned voice_omitted_requests=0;
bool voice_omit_requested() noexcept {
 static const bool value=[](){const char* p=std::getenv("PSX_SRW_SEMANTIC_VOICE_OMIT");return p&&std::strcmp(p,"fixture-v1")==0;}();
 return value;
}
void voice_omit_reset() noexcept {voice_omitted_requests=0;}
void voice_omit_report() noexcept {
 const int saved=errno;
 if(voice_omit_requested()){
  std::fprintf(stderr,"[srw-semantic-voice-omit] omitted=%u\n",voice_omitted_requests);
  std::fflush(stderr);
 }
 errno=saved;
}
}
extern "C" int srw_semantic_omit_voice_enqueue(const CPUState* cpu) {
 struct RestoreErrno {int saved=errno;~RestoreErrno(){errno=saved;}} restore_errno;
 if(!enabled()||!voice_omit_requested()||!cpu||cpu->gpr[31]!=0x800d40a8u||
    (cpu->gpr[4]&0xfffe0080u)!=0x0d000000u)return 0;
 synchronize(srw_visual_skip_host_timeline_serial());
 if(owner.state()!=State::installed)return 0;
 if(busy||!srw_visual_skip_host_active()||memory_get_ram_ptr()!=context.ram||memory_get_ram_bytes()!=0x200000){
  event("failed-voice-omit-owner");stop();
 }
 context.cpu=cpu;
 if(!srw_semantic_health()||voice_omitted_requests>=60){event("failed-voice-omit-binding");stop();}
 ++voice_omitted_requests;
 return 1;
}
