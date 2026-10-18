// SPDX-License-Identifier: MIT
#include "trial_gate.hpp"
#include <cstdlib>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <vector>
extern "C" {
extern int g_psx_precise_slice,g_ls_mode,g_ls_replay_active;
unsigned char* memory_get_ram_ptr(void);
unsigned memory_get_ram_bytes(void);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
}
#if defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Fixed trial requires PGXP and COSIM disabled
#endif
extern "C" unsigned srw_fixed_core_trial(const unsigned* g,unsigned original) {
 const char* path=std::getenv("SRW_FIXED_CORE_TRIAL_ROM");
 if(!path||!*path)return original;
 static bool ready=false,failed=false;static fixed_exchange::Result source{};static unsigned applied=0;
 if(failed)return original;
 try {
  if(!ready){
   std::ifstream f(path,std::ios::binary|std::ios::ate);
   if(!f||f.tellg()!=fixed_exchange::rom_size)throw std::runtime_error("ROM size");
   f.seekg(0);std::vector<unsigned char>b(fixed_exchange::rom_size);
   if(!f.read(reinterpret_cast<char*>(b.data()),b.size()))throw std::runtime_error("ROM read");
   source=fixed_exchange::verify(b);ready=true;
  }
  const unsigned ranges[]={0x7b598,1652,0x9510c,1672,0x957a8,1540,0xb3e88,8};
  unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
  bool overlap=false;for(unsigned k=0;k<4;k++)if(lo<ranges[2*k]+ranges[2*k+1]&&hi>ranges[2*k])overlap=true;
  if(g_psx_precise_slice||g_ls_mode||g_ls_replay_active||overlap||!dirty_ram_text_image_registered()||!dirty_ram_text_native_ok_ranges(ranges,4)){
   failed=true;std::fprintf(stderr,"SRW_CORE_TRIAL rejected backend; original core retained\n");return original;
  }
  unsigned result=original;
  auto status=srw_trial::compute(memory_get_ram_ptr(),memory_get_ram_bytes(),g,source,result);
  if(status==srw_trial::Outcome::prediction)return original;
  if(status!=srw_trial::Outcome::applied){failed=true;std::fprintf(stderr,"SRW_CORE_TRIAL rejected profile; original core retained\n");return original;}
  unsigned bit=g[30]==62?1U:2U;
  if(applied&bit){failed=true;std::fprintf(stderr,"SRW_CORE_TRIAL rejected repeated direction; original core retained\n");return original;}
  applied|=bit;
  std::fprintf(stderr,"SRW_CORE_TRIAL applied direction=%u core=%u mask=%u; PS1 final processing retained\n",bit,result,applied);
  return result;
 }catch(const std::exception& e){failed=true;std::fprintf(stderr,"SRW_CORE_TRIAL rejected source: %s\n",e.what());return original;}
}
