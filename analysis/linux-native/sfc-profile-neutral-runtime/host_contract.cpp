#include "host_contract.hpp"
#include <atomic>
#include <cstring>
#include <stdexcept>
namespace srw3::profile_neutral {
namespace {
std::atomic_flag busy=ATOMIC_FLAG_INIT;
thread_local bool held=false;
void acquire(){if(busy.test_and_set(std::memory_order_acquire))throw std::runtime_error("concurrent/nested profile callback");held=true;}
void release()noexcept{held=false;busy.clear(std::memory_order_release);}
}
CallbackScope::CallbackScope(){acquire();acquired_=true;}
CallbackScope::~CallbackScope(){if(acquired_)release();}
bool CallbackScope::held_here()noexcept{return held;}
InternalScope::InternalScope(){if(!held){acquire();acquired_=true;}}
InternalScope::~InternalScope(){if(acquired_)release();}
Digest digest_from_hex(const char* hex){
 if(!hex||std::strlen(hex)!=64)throw std::runtime_error("digest encoding");
 const auto nib=[](char c)->unsigned{if(c>='0'&&c<='9')return unsigned(c-'0');if(c>='a'&&c<='f')return unsigned(c-'a'+10);throw std::runtime_error("digest encoding");};
 Digest d{};for(unsigned i=0;i<32;++i)d[i]=static_cast<std::uint8_t>((nib(hex[2*i])<<4)|nib(hex[2*i+1]));return d;
}
bool Host::initialize_test_once(Selection selected,const profile_session::RngState& rng)noexcept{
 if(selected_!=Selection::none||lifetime_.started()||(selected!=Selection::rifle_fixture_v3&&selected!=Selection::gm_saber_initial_nonlethal_v1))return false;
 if(lifetime_.initialize_test_once(profile_session::TestBootstrap::explicit_ring_once_v1,rng)!=profile_session::Error::none)return false;
 selected_=selected;return true;
}
bool Host::restore_allowed()const noexcept{
 return lifetime_.started()&&!admitted_&&lifetime_.phase()==profile_session::Phase::idle&&
  lifetime_.boot_generation()==1&&lifetime_.progress_generation()==1&&lifetime_.operation_serial()==0&&
  lifetime_.encounter_epoch()==0&&lifetime_.publications()==0&&lifetime_.completed_battles()==0;
}
bool Host::mark_admitted()noexcept{
 if(admitted_||selected_==Selection::none||lifetime_.phase()!=profile_session::Phase::battle||lifetime_.encounter_epoch()!=1)return false;
 if(selected_==Selection::gm_saber_initial_nonlethal_v1&&saber_receipt_!=ReceiptPhase::ready)return false;
 admitted_=true;if(selected_==Selection::gm_saber_initial_nonlethal_v1)saber_receipt_=ReceiptPhase::consumed;return true;
}
bool Host::invalidation_already_acknowledged()const noexcept{
 return lifetime_.phase()==profile_session::Phase::card&&lifetime_.operation_serial()!=0&&invalidated_serial_==lifetime_.operation_serial();
}
bool Host::mark_invalidated()noexcept{
 if(lifetime_.phase()!=profile_session::Phase::card||lifetime_.operation_serial()==0)return false;
 invalidated_serial_=lifetime_.operation_serial();saber_receipt_=ReceiptPhase::invalid;return true;
}
bool Host::saber_request()noexcept{
 if(selected_!=Selection::gm_saber_initial_nonlethal_v1||!restore_allowed())return false;
 saber_receipt_=ReceiptPhase::requested;return true;
}
bool Host::saber_begin()noexcept{
 if(!restore_allowed()||saber_receipt_!=ReceiptPhase::requested){saber_receipt_=ReceiptPhase::invalid;return false;}
 saber_receipt_=ReceiptPhase::restoring;return true;
}
bool Host::saber_applied(const Digest& digest)noexcept{
 static const Digest expected={{0xe7,0x2a,0xe7,0xe3,0xab,0x9b,0x0c,0x74,0x6f,0xf7,0x91,0xd1,0xa3,0x2d,0xc4,0x54,0x64,0x88,0x26,0x26,0x20,0xaf,0x38,0xee,0x3f,0xd4,0xc1,0xa6,0xfb,0x63,0x24,0x21}};
 if(!restore_allowed()||saber_receipt_!=ReceiptPhase::restoring||digest!=expected){saber_receipt_=ReceiptPhase::invalid;return false;}
 saber_receipt_=ReceiptPhase::applied;return true;
}
bool Host::saber_commit()noexcept{
 if(!restore_allowed()||saber_receipt_!=ReceiptPhase::applied){saber_receipt_=ReceiptPhase::invalid;return false;}
 saber_receipt_=ReceiptPhase::ready;return true;
}
void Host::saber_abort()noexcept{saber_receipt_=ReceiptPhase::invalid;}
bool Host::saber_admission_ready()const noexcept{return selected_==Selection::gm_saber_initial_nonlethal_v1&&restore_allowed()&&saber_receipt_==ReceiptPhase::ready;}
}
