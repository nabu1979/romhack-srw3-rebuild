// Production endpoint + actual frozen whole-input verifier, using only
// deliberately invalid, authored buffers. No source/save/card files are read.
#include "saber_endpoint.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
namespace n=srw3::profile_saber_neutral;
namespace l=srw3::profile_session;
unsigned checks=0;
#define CHECK(value) do{++checks;if(!(value)){std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#value);std::exit(1);}}while(0)
template<class T>auto bytes(const T& value){std::array<unsigned char,sizeof(T)> result{};std::memcpy(result.data(),&value,sizeof(value));return result;}
int main(){
    l::Lifetime life;n::Endpoint endpoint(life);n::InitialEpochCapability capability;
    const auto state=bytes(endpoint.inspection());const auto initial=bytes(capability);
    const std::vector<std::uint8_t> rom(fixed_exchange::rom_size,0),boot(saber_source::boot_size,0);
    auto rejects=[&](const auto& r,const auto& b){
        const auto status=endpoint.prepare_source(r,b);
        CHECK(!status&&status.error==n::Error::source);
        CHECK(!endpoint.source_ready()&&!endpoint.active()&&!endpoint.consumed());
        CHECK(life.phase()==l::Phase::unstarted&&life.boot_generation()==0&&life.progress_generation()==0&&
            life.encounter_epoch()==0&&life.operation_serial()==0&&life.publications()==0&&life.completed_battles()==0);
        CHECK(state==bytes(endpoint.inspection()));
        CHECK(!endpoint.arm_initial_epoch(capability)&&initial==bytes(capability));
    };
    rejects(std::vector<std::uint8_t>{},boot);rejects(rom,std::vector<std::uint8_t>{});rejects(rom,boot);
    auto short_rom=rom;short_rom.pop_back();rejects(short_rom,boot);
    auto long_boot=boot;long_boot.push_back(0);rejects(rom,long_boot);
    auto altered=rom;altered[0x1234]=1;rejects(altered,boot);
    CHECK(!endpoint.verify_static({}));
    std::printf("PASS %u production-source rejection checks; actual frozen verifier; authored invalid buffers only\n",checks);
}
