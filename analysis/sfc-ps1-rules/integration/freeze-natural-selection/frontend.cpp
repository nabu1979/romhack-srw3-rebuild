// SPDX-License-Identifier: GPL-3.0-only
// Natural controller/video frontend; no CPU/core modifications or game-memory writes.
#include <sfc/sfc.hpp>
#undef platform
#undef internal
#include <fstream>
#include <iostream>
#include <vector>
#include <iterator>
#include <cmath>
#include <cstring>
#include <stdexcept>
#include <string>
struct Host : Emulator::Platform {
 std::vector<uint8_t> rom,manifest,ipl; unsigned frame=0,mask=0,w=0,h=0;
 std::vector<uint16_t> pixels; uint64_t samples=0; double energy=0;
 Host(const char* r,const char* m,const char* i) {
  for(auto pair:{std::make_pair(r,&rom),std::make_pair(m,&manifest),std::make_pair(i,&ipl)}){
   std::ifstream f(pair.first,std::ios::binary);if(!f)throw std::runtime_error("missing input");pair.second->assign(std::istreambuf_iterator<char>(f),{});
  }
 }
 auto load(uint id,string,string,vector<string>) -> Load override {return {id,"NTSC"};}
 auto open(uint id,string name,vfs::file::mode mode,bool required) -> shared_pointer<vfs::file> override {
  if(mode!=vfs::file::mode::read)return {}; // never persist cartridge SRAM or write any input
  if(name=="ipl.rom")return vfs::memory::file::open(ipl.data(),ipl.size());
  if(name=="manifest.bml")return vfs::memory::file::open(manifest.data(),manifest.size());
  if(name=="program.rom")return vfs::memory::file::open(rom.data(),rom.size());
  if(required)std::cerr<<"missing "<<id<<" "<<name.data()<<"\n";return {};
 }
 auto videoFrame(const uint16* data,uint pitch,uint width,uint height,uint scale)->void override{
  w=width;h=height;pixels.resize(w*h);
  for(unsigned y=0;y<h;y++)memcpy(pixels.data()+y*w,(const char*)data+y*pitch,w*2);
 }
 auto audioFrame(const double* s,uint n)->void override{for(unsigned i=0;i<n;i++){energy+=s[i]*s[i];samples++;}}
 auto inputPoll(uint port,uint device,uint input)->int16 override{
  static const unsigned bits[]={0x800,0x400,0x200,0x100,0x8000,0x80,0x4000,0x40,0x20,0x10,0x2000,0x1000};
  return port==0 && input<12 && (mask&bits[input]);
 }
 void screenshot(const std::string& p){
  std::ofstream out(p,std::ios::binary);out<<"P6\n"<<w<<" "<<h<<"\n255\n";
  for(auto c:pixels){unsigned char rgb[]={(unsigned char)(((c>>10)&31)*255/31),(unsigned char)(((c>>5)&31)*255/31),(unsigned char)((c&31)*255/31)};out.write((char*)rgb,3);}
 }
};
static unsigned word(const uint8_t* r,unsigned at){return r[at]|(r[at+1]<<8);}
#include "observer.inc"
static bool target_source(const uint8_t* r){auto u=word(r,0xe82);return u<128 && !(u&1) && word(r,0x1506+u)==0x1504;}
static bool selected_rejected(const uint8_t* r){if(!target_source(r))return false;for(unsigned i=0;i<32;i+=2)if((word(r,0x17c00+i)&0x3ff)==34 && (word(r,0x17c00+i)&0x8000))return true;return false;}
static void snapshot(std::ostream& o,unsigned frame,const char* phase){
 const auto& c=SuperFamicom::cpu;const auto* r=c.wram;unsigned u=word(r,0xe82);
 o<<"{\"kind\":\"frame_snapshot\",\"phase\":\""<<phase<<"\",\"frame\":"<<frame<<",\"cpu\":{\"pc\":"<<c.r.pc.d<<",\"a\":"<<c.r.a.w<<",\"x\":"<<c.r.x.w<<",\"y\":"<<c.r.y.w<<",\"s\":"<<c.r.s.w<<",\"dp\":"<<c.r.d.w<<",\"p\":"<<(unsigned)(uint8_t)c.r.p<<",\"dbr\":"<<(unsigned)c.r.b<<",\"e\":"<<(unsigned)c.r.e<<"},\"source_index\":"<<u<<",\"selector_0e9b\":"<<word(r,0xe9b)<<",\"word0e88\":"<<word(r,0xe88)<<",\"word0e8a\":"<<word(r,0xe8a)<<",\"raw_0e80_0eb0\":[";
 for(unsigned i=0xe80;i<0xeb0;i++){if(i>0xe80)o<<',';o<<(unsigned)r[i];}o<<"],\"candidate_rows\":[";
 for(unsigned i=0;i<128;i+=2){if(i)o<<',';o<<"{\"unit_byte_index\":"<<i<<",\"word1306\":"<<word(r,0x1306+i)<<",\"word1487\":"<<word(r,0x1487+i)<<",\"word1506\":"<<word(r,0x1506+i)<<",\"word1586\":"<<word(r,0x1586+i)<<",\"en1786\":"<<(unsigned)r[0x1786+i]<<"}";}
 o<<"],\"cache_words\":[";for(unsigned i=0;i<32;i+=2){if(i)o<<',';o<<"{\"byte_index\":"<<i;for(auto off:{0,0x20,0x40,0x60,0x80,0xa0})o<<",\"cache"<<off<<"\":"<<word(r,0x17c00+off+i);o<<"}";}o<<"],\"target_source_position_match\":"<<(target_source(r)?"true":"false")<<",\"freeze34_reject_bit\":"<<(selected_rejected(r)?"true":"false")<<"}\n";
}
static int selftest(){std::vector<uint8_t> r(0x20000,0);if(target_source(r.data())||selected_rejected(r.data()))return 1;r[0xe82]=4;r[0x150a]=4;r[0x150b]=21;if(!target_source(r.data())||selected_rejected(r.data()))return 2;r[0x17c08]=34;if(selected_rejected(r.data()))return 3;r[0x17c09]=128;if(!selected_rejected(r.data()))return 4;r[0xe82]=5;if(selected_rejected(r.data()))return 5;std::cout<<"{\"selftest\":\"passed\",\"checks\":5,\"emulator_executed\":false}\n";return 0;}
int main(int argc,char** argv){
 if(argc==2&&std::string(argv[1])=="--selftest"){int r=selftest();return r?r:observer_selftest();}
 if(argc<7){std::cerr<<"rom manifest ipl frames output-prefix input-file [load-state] [stop-on-freeze-reject]\n";return 2;}
 Host host(argv[1],argv[2],argv[3]);if(host.ipl.size()!=64||host.rom.size()!=1572864)return 3;
 unsigned frames=std::stoul(argv[4]);if(frames>10000)return 7;std::string out=argv[5];std::vector<unsigned> masks(frames,0);
 std::ifstream inputs(argv[6]);unsigned f,v;while(inputs>>f>>v){if(f>=frames||v>65535)return 8;masks[f]=v;}
 Emulator::platform=&host;SuperFamicom::Interface core;
 for(auto key:{"Hacks/Coprocessor/DelayedSync","Hacks/CPU/FastMath","Hacks/PPU/Fast","Hacks/DSP/Fast","Hacks/Hotfixes","Video/BlurEmulation"})if(!core.configure(key,"false"))return 4;
 core.configure("Hacks/CPU/Overclock","100");core.configure("Hacks/SA1/Overclock","100");core.configure("Hacks/Entropy","None");
 if(!core.load())return 5;if(SuperFamicom::cartridge.has.SA1)return 9;core.connect(SuperFamicom::ID::Port::Controller1,SuperFamicom::ID::Device::Gamepad);core.power();SuperFamicom::random.seed(0,0);
 if(argc>7&&std::string(argv[7])!="-"){std::ifstream f(argv[7],std::ios::binary);std::vector<uint8_t>b((std::istreambuf_iterator<char>(f)),{});serializer s(b.data(),b.size());if(!core.unserialize(s))return 6;}
 SuperFamicom::sa1.researchEnabled=false;
 events.open(out+".events.jsonl");
 if(argc>9&&std::string(argv[9])=="observer-on")SuperFamicom::naturalObserver=observe_cpu;
 std::ofstream trace(out+".jsonl");snapshot(trace,0,"before_segment");unsigned completed=0;bool stopped=false;bool arm=argc>8&&std::string(argv[8])=="stop-on-freeze-reject";
 for(unsigned f=0;f<frames;f++){host.frame=f;observed_frame=f;host.mask=masks[f];core.run();completed=f+1;if(arm)snapshot(trace,completed,"after_frame");if(arm&&selected_rejected(SuperFamicom::cpu.wram)){stopped=true;break;}if((f+1)%600==0)std::cerr<<"frame "<<f+1<<"\n";}
 snapshot(trace,completed,"observation_end_before_serializer");host.screenshot(out+".ppm");std::ofstream ram(out+".wram",std::ios::binary);ram.write((char*)SuperFamicom::cpu.wram,sizeof(SuperFamicom::cpu.wram));ram.close();
 std::cout<<"{\"frames\":"<<completed<<",\"stopped_on_frame_reject\":"<<(stopped?"true":"false")<<",\"audio_samples\":"<<host.samples<<",\"audio_rms\":"<<std::sqrt(host.energy/std::max<uint64_t>(1,host.samples))<<",\"cpu_pc\":"<<SuperFamicom::cpu.r.pc.d<<"}\n";
 // Synchronizing state saving may advance ordinary emulation; it is outside the observation window.
 SuperFamicom::naturalObserver=nullptr;events<<"{\"kind\":\"observer_end\",\"consumption_boundary_hits\":"<<commit_boundary_hits<<",\"en_changes\":"<<en_changes<<"}\n";events.close();
 auto s=core.serialize();std::ofstream state(out+".state",std::ios::binary);state.write((char*)s.data(),s.size());state.close();snapshot(trace,completed,"after_serializer");core.unload();return 0;
}
