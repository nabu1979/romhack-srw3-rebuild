// SPDX-License-Identifier: GPL-3.0-only
// Limited headless LoROM CPU probe. Links only previously approved bsnes objects.
#include <sfc/sfc.hpp>
#undef platform
#undef internal
#include <fstream>
#include <iostream>
#include <vector>
#include <iterator>
struct Host : Emulator::Platform {
 std::vector<uint8_t> rom, manifest;
 uint8_t ipl[64] = {0x2f,0xfe};
 Host(const char* r,const char* m) {
  std::ifstream a(r,std::ios::binary), b(m,std::ios::binary);
  rom.assign(std::istreambuf_iterator<char>(a),{});
  manifest.assign(std::istreambuf_iterator<char>(b),{});
  ipl[62]=0xc0; ipl[63]=0xff;
 }
 auto load(uint,string,string,vector<string>) -> Load override { return {0,"NTSC"}; }
 auto open(uint,string name,vfs::file::mode,bool required) -> shared_pointer<vfs::file> override {
  if(name=="ipl.rom") return vfs::memory::file::open(ipl,64);
  if(name=="manifest.bml") return vfs::memory::file::open(manifest.data(),manifest.size());
  if(name=="program.rom") return vfs::memory::file::open(rom.data(),rom.size());
  if(required) std::cerr<<"missing "<<name.data()<<"\n";
  return {};
 }
};
int main(int argc,char** argv) {
 if(argc!=4) return 2;
 Host host(argv[1],argv[2]); if(host.rom.size()!=0x200000) return 3;
 Emulator::platform=&host; SuperFamicom::Interface core;
 for(auto key:{"Hacks/Coprocessor/DelayedSync","Hacks/CPU/FastMath","Hacks/PPU/Fast","Hacks/DSP/Fast","Hacks/Hotfixes"})
  if(!core.configure(key,"false") || core.configuration(key)!="false") return 4;
 if(!core.configure("Hacks/CPU/Overclock","100") || core.configuration("Hacks/CPU/Overclock")!="100") return 4;
 if(!core.configure("Hacks/Entropy","None") || core.configuration("Hacks/Entropy")!="None") return 4;
 if(!core.load())return 5;
 if(SuperFamicom::cartridge.has.SA1) return 7;
 core.power(); SuperFamicom::random.seed(0,0);
 memset(SuperFamicom::cpu.wram,0,sizeof(SuperFamicom::cpu.wram));
 SuperFamicom::sa1.researchEnabled=false;
 bool done=false;
 SuperFamicom::bus.map([](uint,uint8 d)->uint8{return d;},[&](uint,uint8 d){if(d==255)done=true;},"00:2fff");
 unsigned frames=0;for(;frames<20 && !done;frames++)core.run();
 std::ofstream out(argv[3],std::ios::binary);
 out.write((char*)SuperFamicom::cpu.wram,sizeof(SuperFamicom::cpu.wram));out.close();
 std::cout<<"{\"done\":"<<(done?"true":"false")<<",\"frames\":"<<frames<<",\"configuration_readback_verified\":true,\"sa1_present\":false,\"research_enabled\":"<<(SuperFamicom::sa1.researchEnabled?"true":"false")<<"}\n";
 core.unload();return done?0:6;
}
