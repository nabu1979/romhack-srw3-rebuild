#include "card_rng_lifecycle.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <limits>
#include <string>
#include <tuple>
#include <type_traits>
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>

namespace c=srw3::card_rng;
namespace r=srw3::sfc_resolution;
static unsigned long checks=0;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x);std::exit(1);}}while(0)
bool same(const r::RngState& a,const r::RngState& b){return std::tie(a.words,a.byte_pointer)==std::tie(b.words,b.byte_pointer);}
bool same(const c::BootRecord& a,const c::BootRecord& b){return std::tie(a.policy,a.generation,a.next_seed)==std::tie(b.policy,b.generation,b.next_seed);}
bool same(const c::PreparedBoot& a,const c::PreparedBoot& b){return same(a.reservation,b.reservation)&&same(a.rng,b.rng)&&a.warmup_draws==b.warmup_draws;}
struct SessionView {bool started;std::uint64_t generation;r::RngState rng;};
SessionView snapshot(const c::Session& s){return {s.started(),s.generation(),s.rng()};}
bool same(const c::Session& a,const SessionView& b){return a.started()==b.started&&a.generation()==b.generation&&same(a.rng(),b.rng);}
static_assert(!std::is_copy_constructible<c::Session>::value&&!std::is_copy_assignable<c::Session>::value);
static_assert(!std::is_move_constructible<c::Session>::value&&!std::is_move_assignable<c::Session>::value);
std::vector<std::uint8_t> read(const std::string& path){std::ifstream f(path,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
void write(const std::string& path,const std::vector<std::uint8_t>& b){std::ofstream f(path,std::ios::binary);f.write(reinterpret_cast<const char*>(b.data()),static_cast<std::streamsize>(b.size()));CHECK(bool(f));}
struct Directory {
    std::string path;int fd=-1;
    Directory(){char name[]=".build/boot-test-XXXXXX";auto p=::mkdtemp(name);CHECK(p!=nullptr);path=p;fd=::open(path.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC);CHECK(fd>=0);}
    ~Directory(){if(fd>=0)::close(fd);std::filesystem::remove_all(path);}
    std::string file(const char* name)const{return path+"/"+name;}
};
struct Injection {
    bool fail=false;c::StorageStep step=c::StorageStep::lock;unsigned entropy_calls=0;std::uint16_t seed=0x1234;
    static bool allow(void* p,c::StorageStep s){auto& i=*static_cast<Injection*>(p);return !(i.fail&&i.step==s);}
    static bool entropy(void* p,std::uint16_t& out){auto& i=*static_cast<Injection*>(p);++i.entropy_calls;out=i.seed;return true;}
    c::StorageHooks hooks(){return {this,allow,entropy};}
};
void repair_crc(c::RecordBytes& b){std::uint32_t v=0xffffffffu;for(unsigned i=0;i<60;++i){v^=b[i];for(unsigned j=0;j<8;++j)v=(v>>1)^((v&1u)?0xedb88320u:0u);}v^=0xffffffffu;for(unsigned i=0;i<4;++i)b[60+i]=static_cast<std::uint8_t>(v>>(8*i));}
void codec_tests(){
    c::BootRecord sentinel{};sentinel.generation=7;sentinel.next_seed=42;
    c::RecordBytes wire{};const c::BootRecord golden{c::Policy::reserve_warmup_plus_one_v1,0x0102030405060708ull,0xabcd};
    CHECK(c::encode_record(golden,wire)==c::Error::none);
    CHECK(wire[8]==1&&wire[9]==0&&wire[10]==64&&wire[11]==0&&wire[12]==1);
    for(unsigned i=0;i<8;++i)CHECK(wire[48+i]==8-i);
    CHECK(wire[56]==0xcd&&wire[57]==0xab&&wire[58]==0&&wire[59]==0);
    // Explicit byte assembly, identical on a simulated big-endian host.
    std::uint64_t from_be_host=0;for(unsigned i=8;i--;)from_be_host=(from_be_host<<8)|wire[48+i];
    CHECK(from_be_host==golden.generation);
    c::BootRecord out=sentinel;CHECK(c::decode_record(wire.data(),wire.size(),out)==c::Error::none);CHECK(same(out,golden));
    std::array<std::uint8_t,65> unaligned{};std::copy(wire.begin(),wire.end(),unaligned.begin()+1);
    CHECK(c::decode_record(unaligned.data()+1,64,out)==c::Error::none);CHECK(same(out,golden));
    for(std::size_t n=0;n<=65;++n)if(n!=64){out=sentinel;CHECK(c::decode_record(unaligned.data(),n,out)!=c::Error::none);CHECK(same(out,sentinel));}
    out=sentinel;CHECK(c::decode_record(nullptr,64,out)==c::Error::null_data);CHECK(same(out,sentinel));
    for(unsigned bit=0;bit<512;++bit){auto bad=wire;bad[bit/8]^=std::uint8_t(1u<<(bit%8));out=sentinel;CHECK(c::decode_record(bad.data(),bad.size(),out)!=c::Error::none);CHECK(same(out,sentinel));}
    for(unsigned offset:{8u,10u,12u,16u,58u,59u}){auto bad=wire;bad[offset]^=0x80;repair_crc(bad);out=sentinel;CHECK(c::decode_record(bad.data(),64,out)!=c::Error::none);CHECK(same(out,sentinel));}
    auto zero=wire;std::fill(zero.begin()+48,zero.begin()+56,0);repair_crc(zero);out=sentinel;CHECK(c::decode_record(zero.data(),64,out)==c::Error::generation);CHECK(same(out,sentinel));
    for(unsigned seed=0;seed<65536;++seed){c::BootRecord record{c::Policy::reserve_warmup_plus_one_v1,std::uint64_t(seed)+1,seed};CHECK(c::encode_record(record,wire)==c::Error::none);CHECK(c::decode_record(wire.data(),64,out)==c::Error::none);CHECK(same(out,record));}
    for(auto invalid:{c::BootRecord{c::Policy(0),1,0},c::BootRecord{c::Policy::reserve_warmup_plus_one_v1,0,0},c::BootRecord{c::Policy::reserve_warmup_plus_one_v1,1,65536}}){const auto before=wire;CHECK(c::encode_record(invalid,wire)!=c::Error::none);CHECK(wire==before);}
}
void preparation_tests(const c::Source& source,const std::vector<std::uint8_t>& rom){
    srw3::sfc_seed::Input direct{};direct.profile=srw3::sfc_seed::Profile::verified_hardware_reset_path;
    for(unsigned j=0;j<3;++j)for(unsigned i=0;i<64;++i){auto p=0x10000+256*j+2*i;direct.tables[j][i]=unsigned(rom[p])+256u*rom[p+1];}
    c::PreparedBoot out{};out.reservation.generation=333;out.rng.byte_pointer=40;const auto original=out;
    CHECK(c::prepare_boot(c::Source{},nullptr,0,out)==c::Error::unverified_source);CHECK(same(out,original));
    CHECK(c::prepare_boot(source,nullptr,65536,out)==c::Error::seed_width);CHECK(same(out,original));
    for(unsigned seed=0;seed<65536;seed+=257){
        direct.seed_word=seed;srw3::sfc_seed::Result expected{};CHECK(srw3::sfc_seed::initialize_reset(direct,expected)==srw3::sfc_seed::Error::none);
        CHECK(c::prepare_boot(source,nullptr,seed,out)==c::Error::none);CHECK(same(out.rng,expected.ring_after_warmup));
        CHECK(out.warmup_draws==256&&out.reservation.generation==1);CHECK(out.reservation.next_seed==((unsigned(expected.seed_word_after_warmup)+1)&65535));
        auto record=out.reservation;record.generation=1000000;direct.seed_word=record.next_seed;
        CHECK(srw3::sfc_seed::initialize_reset(direct,expected)==srw3::sfc_seed::Error::none);
        CHECK(c::prepare_boot(source,&record,std::numeric_limits<std::uint32_t>::max(),out)==c::Error::none);
        CHECK(out.reservation.generation==1000001&&same(out.rng,expected.ring_after_warmup));
    }
    for(auto invalid:{c::BootRecord{c::Policy(0),1,0},c::BootRecord{c::Policy::reserve_warmup_plus_one_v1,0,0},c::BootRecord{c::Policy::reserve_warmup_plus_one_v1,1,65536},c::BootRecord{c::Policy::reserve_warmup_plus_one_v1,std::numeric_limits<std::uint64_t>::max(),0}}){const auto before=out;CHECK(c::prepare_boot(source,&invalid,0,out)!=c::Error::none);CHECK(same(out,before));}
}
void storage_tests(const c::Source& source){
    const c::StorageStep steps[]={c::StorageStep::lock,c::StorageStep::read_record,c::StorageStep::entropy,c::StorageStep::temporary,c::StorageStep::write,c::StorageStep::file_sync,c::StorageStep::replace,c::StorageStep::directory_sync};
    for(bool existing:{false,true})for(auto step:steps){
        if(existing&&step==c::StorageStep::entropy)continue;
        Directory dir;Injection injection{};c::Session initial{};
        if(existing)CHECK(c::start_boot_posix(dir.fd,source,initial,injection.hooks())==c::Error::none);
        const std::vector<std::uint8_t> card(131072,0xa7);write(dir.file("card1.mcd"),card);
        const auto before=read(dir.file(c::record_name));injection.fail=true;injection.step=step;
        c::Session out{};const auto unchanged=snapshot(out);const auto error=c::start_boot_posix(dir.fd,source,out,injection.hooks());
        CHECK(error!=c::Error::none);CHECK(same(out,unchanged));CHECK(read(dir.file("card1.mcd"))==card);
        if(step==c::StorageStep::directory_sync){
            CHECK(error==c::Error::durability_uncertain);
            const auto replacement=read(dir.file(c::record_name));CHECK(replacement!=before);
            c::BootRecord reserved{};CHECK(c::decode_record(replacement.data(),replacement.size(),reserved)==c::Error::none);
            c::PreparedBoot next{};CHECK(c::prepare_boot(source,&reserved,0,next)==c::Error::none);
            const auto entropy_before=injection.entropy_calls;injection.fail=false;
            CHECK(c::start_boot_posix(dir.fd,source,out,injection.hooks())==c::Error::none);
            CHECK(out.started()&&out.generation()==reserved.generation+1&&same(out.rng(),next.rng));
            CHECK(injection.entropy_calls==entropy_before);CHECK(read(dir.file("card1.mcd"))==card);
            const auto committed=read(dir.file(c::record_name));c::BootRecord checked{};
            CHECK(c::decode_record(committed.data(),committed.size(),checked)==c::Error::none);
            CHECK(same(checked,next.reservation));
        } else CHECK(read(dir.file(c::record_name))==before);
        CHECK(!std::filesystem::exists(dir.file(c::temporary_name)));
    }
    Directory dir;Injection injection{};c::Session session{};
    const auto missing=snapshot(session);CHECK(c::permit_card_operation(session,c::CardOperation::load,true)==c::Error::not_started);CHECK(same(session,missing));
    CHECK(c::start_boot_posix(dir.fd,source,session,injection.hooks())==c::Error::none);CHECK(session.started()&&session.generation()==1&&injection.entropy_calls==1);
    c::PreparedBoot expected{};CHECK(c::prepare_boot(source,nullptr,injection.seed,expected)==c::Error::none);CHECK(same(expected.rng,session.rng()));
    const auto record_bytes=read(dir.file(c::record_name));
    auto reference=session.rng();
    for(unsigned i=0;i<10000;++i){
        r::RngDraw got{},wanted{};CHECK(r::step_rng(*session.owned_rng(),got)==r::Error::none);CHECK(r::step_rng(reference,wanted)==r::Error::none);CHECK(got.raw_word==wanted.raw_word&&same(session.rng(),reference));
        const auto saved=snapshot(session);
        for(auto action:{c::CardOperation::save,c::CardOperation::load,c::CardOperation::cancel,c::CardOperation::import,c::CardOperation::rebind,c::CardOperation::new_campaign}){
            CHECK(c::permit_card_operation(session,action,true)==c::Error::none);CHECK(same(session,saved));
            CHECK(c::permit_card_operation(session,action,false)==c::Error::owner_busy);CHECK(same(session,saved));
        }
    }
    CHECK(read(dir.file(c::record_name))==record_bytes);const auto already=snapshot(session);
    CHECK(c::start_boot_posix(dir.fd,source,session,injection.hooks())==c::Error::already_started);CHECK(same(session,already));CHECK(injection.entropy_calls==1);
    CHECK(c::permit_card_operation(session,c::CardOperation(99),true)==c::Error::unknown_card_operation);CHECK(same(session,already));
    session.owned_rng()->byte_pointer=127;const auto broken=snapshot(session);CHECK(c::permit_card_operation(session,c::CardOperation::load,true)==c::Error::invalid_rng);CHECK(same(session,broken));
    c::BootRecord record{};CHECK(c::decode_record(record_bytes.data(),record_bytes.size(),record)==c::Error::none);
    CHECK(c::prepare_boot(source,&record,0,expected)==c::Error::none);
    injection.fail=true;injection.step=c::StorageStep::entropy;c::Session restarted{};
    CHECK(c::start_boot_posix(dir.fd,source,restarted,injection.hooks())==c::Error::none);CHECK(restarted.generation()==2&&same(restarted.rng(),expected.rng));CHECK(injection.entropy_calls==1);
    // Existing corrupt/unknown files must never silently become first-use.
    for(unsigned kind=0;kind<4;++kind){Directory bad;auto bytes=record_bytes;if(kind==0)bytes.clear();if(kind==1)bytes.push_back(0);if(kind==2)bytes[56]^=1;if(kind==3)bytes[8]=2;write(bad.file(c::record_name),bytes);c::Session out{};Injection no_entropy{};CHECK(c::start_boot_posix(bad.fd,source,out,no_entropy.hooks())!=c::Error::none);CHECK(!out.started()&&no_entropy.entropy_calls==0);CHECK(read(bad.file(c::record_name))==bytes);}
    {Directory stale;const std::vector<std::uint8_t> bytes{1,2,3};write(stale.file(c::temporary_name),bytes);c::Session out{};Injection i{};CHECK(c::start_boot_posix(stale.fd,source,out,i.hooks())==c::Error::temporary);CHECK(!out.started()&&read(stale.file(c::temporary_name))==bytes);CHECK(!std::filesystem::exists(stale.file(c::record_name)));}
    {Directory locked;const int lock=::open(locked.file(c::lock_name).c_str(),O_CREAT|O_RDWR,0600);CHECK(lock>=0&&::flock(lock,LOCK_EX|LOCK_NB)==0);c::Session out{};Injection i{};CHECK(c::start_boot_posix(locked.fd,source,out,i.hooks())==c::Error::lock);CHECK(!out.started()&&i.entropy_calls==0);::close(lock);}
    for(const char* name:{c::record_name,c::lock_name,c::temporary_name}){Directory symlink;const auto target=std::filesystem::absolute(symlink.file("preserve")).string();const std::vector<std::uint8_t> bytes{4,5,6};write(target,bytes);CHECK(::symlink(target.c_str(),symlink.file(name).c_str())==0);c::Session out{};Injection i{};CHECK(c::start_boot_posix(symlink.fd,source,out,i.hooks())!=c::Error::none);CHECK(!out.started()&&read(target)==bytes&&std::filesystem::is_symlink(symlink.file(name)));}
    c::Session out{};Injection i{};CHECK(c::start_boot_posix(-1,source,out,i.hooks())==c::Error::directory);CHECK(!out.started());CHECK(c::start_boot_posix(dir.fd,c::Source{},out,i.hooks())==c::Error::unverified_source);CHECK(!out.started());
}
int main(int argc,char** argv){
    CHECK(argc==2);const auto rom=read(argv[1]);CHECK(rom.size()==1572864);c::Source source{};
    CHECK(c::authenticate_source(rom,source)==c::Error::none&&source.verified());
    auto wrong=rom;wrong[0]^=1;CHECK(c::authenticate_source(wrong,source)==c::Error::source&&source.verified());
    CHECK(c::authenticate_source({},source)==c::Error::source&&source.verified());
    codec_tests();preparation_tests(source,rom);storage_tests(source);
    std::printf("PASS %lu checks; authenticated source read only; ordinary-card and boot policy candidate; runtime disconnected\n",checks);
}
