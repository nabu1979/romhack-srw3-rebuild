#include "title_decoder.h"
#include <limits>
namespace srw3::visual_game {
namespace {
constexpr std::uint32_t gp=0x8013bcf0u,operand=0x8013bf78u,depth=0x8013bf98u,stack=0x80150d08u;
constexpr std::uint32_t prompt=0x80011d56u,choice=0x80011d5fu,join=0x80011dfcu,root=0x80011e5du;
constexpr std::uint32_t animation=0x8001845fu,commit=0x80011eefu;
struct Read {
    Memory m;bool ok;
    explicit Read(Memory value):m(value),ok(value.bytes&&value.size==0x200000u){}
    bool range(std::uint32_t a,std::uint32_t n) noexcept {
        const bool good=ok&&n&&n<=0x200000u&&a>=0x80000000u&&a<=0x80200000u-n;
        if(!good)ok=false;
        return good;
    }
    std::uint32_t u(std::uint32_t a,unsigned n=4) noexcept {
        if((n!=1&&n!=2&&n!=4)||!range(a,n)){ok=false;return 0;}
        std::uint32_t v=0;for(unsigned k=0;k<n;++k)v|=std::uint32_t(m.bytes[a-0x80000000u+k])<<(8*k);
        return v;
    }
};
std::uint16_t swap(std::uint32_t w) noexcept {return std::uint16_t((w<<8)|(w>>8));}
bool increment(std::uint64_t& n) noexcept {if(n==std::numeric_limits<std::uint64_t>::max())return false;++n;return true;}
Capability expected_profile() noexcept {Capability c;c.renderer=Renderer::software_sdl2;c.aspect_4_3=c.input_supported=true;return c;}
bool menu(Read& r) noexcept {const auto id=r.u(0x8013c12cu,1);if(id!=11)return false;const auto row=r.u(0x80156168u+id,1);return row==0&&r.u(0x80152660u+row,1)==0&&r.ok;}
bool mapping(Read& r) noexcept {for(unsigned i=0;i<16;++i)if(r.u(0x80156010u+2*i,2)!=(0xffffu^(1u<<i)))return false;return r.ok;}
}
Status Decoder::status() const noexcept {return {stage_,policy_.snapshot().phase,epoch_,battle_,generation_,consumed_,terminal_,policy_.suppress_outputs()};}
void Decoder::cancel(Host& h) noexcept {
    if(lease_.serial&&h.active())(void)h.cancel(lease_);
    if(context_.epoch)(void)policy_.cancel(context_);
    stage_=Stage::closed;confirm_call_=0;
    // Once consumed, keep the battle locked until its original normal tail.
}
bool Decoder::sync(Host& h) noexcept {
    const auto e=h.timeline();
    if(!e){cancel(h);disabled_=true;return false;}
    if(e!=epoch_){
        if(e<epoch_){cancel(h);disabled_=true;return false;}
        // Runtime already released an old-timeline scope. Never end a new owner.
        *this=Decoder{};epoch_=e;context_.epoch=e;
        if(policy_.restore(e)!=Result::ok){disabled_=true;return false;}
    }
    if(disabled_)return false;
    if(policy_.suppress_outputs()&&!h.active())cancel(h);
    return true;
}
void Decoder::note(Cpu c,Memory memory,std::uint32_t event,std::uint32_t a,std::uint32_t b,
                   bool native_ok,Host& h) noexcept {
    if(!sync(h))return;
    if(!native_ok||!c.g||c.g[0]){cancel(h);return;}
    Read r(memory);if(!r.ok){cancel(h);return;}
    const auto* g=c.g;
    if(event>=SRW_VISUAL_INPUT_BEGIN&&event<=SRW_VISUAL_INPUT_PUBLISH){
        if(event==SRW_VISUAL_INPUT_BEGIN){
            if(input_.active){packet_.valid=false;cancel(h);}
            input_={};input_.active=true;input_.sp=g[29];input_.ra=g[31];return;
        }
        const bool owner=input_.active&&g[29]==input_.sp-24u&&g[31]==input_.ra;
        const auto port=g[15];
        if(!owner||port>1){packet_.valid=false;input_={};cancel(h);return;}
        if(event==SRW_VISUAL_INPUT_PORT_BEGIN){
            if(input_.port_open||port!=input_.next_port||a!=port){packet_.valid=false;input_={};cancel(h);return;}
            input_.port=port;input_.port_open=true;input_.header=input_.valid_branch=input_.word=false;
            if(port==0)packet_.valid=false;
        }
        const bool pointers=g[12]==0x80156440u+port*0x22u&&g[10]==0x801557e0u+port*8u;
        if(!input_.port_open||input_.port!=port||!pointers){packet_.valid=false;cancel(h);return;}
        switch(event){
        case SRW_VISUAL_INPUT_PORT_BEGIN: break;
        case SRW_VISUAL_INPUT_HEADER:
            if(input_.header){packet_.valid=false;input_={};cancel(h);return;}
            input_.header=true;input_.status=a;input_.id=b;break;
        case SRW_VISUAL_INPUT_VALID_BRANCH:
            if(!input_.header||input_.valid_branch||a!=port){packet_.valid=false;input_={};cancel(h);return;}
            input_.valid_branch=true;break;
        case SRW_VISUAL_INPUT_WORD:
            if(!input_.valid_branch||input_.word||b!=port||a>0xffffu){packet_.valid=false;input_={};cancel(h);return;}
            input_.word=true;input_.raw_word=a;break;
        case SRW_VISUAL_INPUT_PUBLISH:
            if(a!=port){packet_.valid=false;cancel(h);return;}
            if(port==0){
                if(!increment(generation_)){cancel(h);disabled_=true;return;}
                Packet next;next.generation=generation_;next.raw_word=input_.raw_word;
                for(unsigned i=0;i<3;++i){next.bank[i]=std::uint16_t(r.u(0x801557e2u+2*i,2));next.bank[i+3]=std::uint16_t(r.u(0x801557f2u+2*i,2));}
                next.identity=mapping(r);
                next.valid=r.ok&&input_.header&&input_.valid_branch&&input_.word&&input_.status==0&&input_.id==0x41&&
                    next.bank[1]==std::uint16_t(~next.raw_word)&&next.bank[4]==next.bank[1];
                packet_=next;
            }
            input_.port_open=false;++input_.next_port;if(port==1)input_.active=false;break;
        default: packet_.valid=false;cancel(h);break;
        }
        return;
    }
    if(g[28]!=gp){cancel(h);return;}
    auto prefix=[&](unsigned d) noexcept {
        if(r.u(depth)!=d)return false;
        for(unsigned i=0;i<6;++i)if(r.u(stack+4*i)!=prefix_[i])return false;
        return r.ok;
    };
    auto cleanup_menu_reset=[&](const Call& call) noexcept {
        // Original non-interactive 51/00/00 cleanup, bound to this battle.
        // 05 at 11E61 pushes 11E64, then 05 at 1385E pushes 13861.
        const bool owner=(call.operand==0x800138c2u&&call.depth==8&&prefix(8)&&
                          r.u(stack+24)==0x80011e64u&&r.u(stack+28)==0x80013861u)||
                         (call.operand==0x80011ee4u&&call.depth==6&&prefix(6));
        return stage_==Stage::active&&!terminal_&&!commit_.valid&&
            confirm_root_==root_generation_&&call.op==0x51&&call.sub==0&&
            call.target==0x8006a5ccu&&r.u(call.operand+1,1)==0&&
            r.u(0x8011e024u)==0x8006a610u&&owner&&r.ok;
    };
    if(event==SRW_VISUAL_VM_ROOT_RESET){cancel(h);input_={};packet_={};call_={};commit_={};
        consumed_=terminal_=false;stage_=Stage::idle;if(!increment(root_generation_))disabled_=true;return;}
    if(event==SRW_VISUAL_VM_DISPATCH){
        if(call_.valid){cancel(h);call_={};}
        if(!increment(call_serial_)){cancel(h);disabled_=true;return;}
        Call call;call.serial=call_serial_;call.operand=r.u(operand);call.op=r.u(gp+0x28cu);
        call.sub=r.u(call.operand,1);call.sp=g[29];call.target=a;call.depth=r.u(depth);
        if(call.depth<=32)for(unsigned i=0;i<call.depth&&i<7;++i)call.stack[i]=r.u(stack+4*i);
        call.valid=r.ok&&g[31]==0x80069af4u&&g[2]==a&&call.op<=255&&
            r.u(0x8011dc08u+4*call.op)==a&&r.u(call.operand-1,1)==call.op&&call.depth<=32&&r.range(stack,call.depth*4u)&&
            !(call.sp&3u)&&r.range(call.sp,0x20u);
        call_=call;if(!call.valid){cancel(h);return;}
        const bool is_prompt=call.operand==prompt&&call.op==0x51&&call.sub==1&&call.target==0x8006a5ccu&&r.u(prompt+1,1)==0&&
            call.depth==6&&call.stack[5]==0x800173b1u&&menu(r);
        if(is_prompt&&stage_!=Stage::idle&&stage_!=Stage::closed&&stage_!=Stage::prompt&&stage_!=Stage::confirm_return)cancel(h);
        if(is_prompt&&(stage_==Stage::idle||stage_==Stage::closed)&&(!consumed_||terminal_)){
            if(!increment(battle_)){cancel(h);disabled_=true;return;}
            context_={epoch_,battle_,battle_};
            if(policy_.open_prompt(context_)!=Result::ok){cancel(h);return;}
            for(unsigned i=0;i<6;++i)prefix_[i]=call.stack[i];
            prompt_floor_=generation_;stage_=Stage::prompt;consumed_=terminal_=false;lease_={};commit_={};
        }
        if(stage_==Stage::prompt&&!is_prompt){cancel(h);return;}
        if(consumed_&&call.op==0x51&&!cleanup_menu_reset(call)){cancel(h);return;}
        // Every other interactive/unknown opcode51 remains fail-open.
        if(stage_==Stage::join&&call.operand==join){
            if(call.op!=0x61||call.sub!=4||call.target!=0x800dcce8u||!prefix(6)){cancel(h);return;}stage_=Stage::root;
        }
        if(stage_==Stage::root&&call.operand==root){
            if(call.op!=6||call.sub!=0x8f||call.target!=0x80069e40u||!prefix(6)){cancel(h);return;}stage_=Stage::animation;
        }
        return;
    }
    if(event==SRW_VISUAL_VM_RETURN){
        const Call call=call_;call_.valid=false;
        if(!call.valid||g[29]!=call.sp||g[31]!=0x80069af4u||a!=g[2]){cancel(h);return;}
        if(consumed_&&stage_==Stage::active&&call.op==0x51&&
           (!cleanup_menu_reset(call)||a!=0x6001u)){cancel(h);return;}
        if(stage_==Stage::confirm_return){
            if(call.serial!=confirm_call_||call.operand!=prompt||a!=0x5002u||!prefix(6)){cancel(h);return;}
            stage_=Stage::choice;
        }else if(stage_==Stage::choice&&call.operand==choice){
            if(call.op!=0x51||call.sub!=2||call.target!=0x8006a5ccu||a!=0x5001u||!prefix(6)||!menu(r)){cancel(h);return;}
            stage_=Stage::join;
        }else if(stage_==Stage::prompt&&call.operand==prompt&&a!=0){cancel(h);}
        else if(stage_==Stage::animation&&call.operand==animation){cancel(h);}
        return;
    }
    if(event==SRW_VISUAL_CONFIRM_ENTER){
        if(stage_!=Stage::prompt)return;
        if(!call_.valid||call_.operand!=prompt||call_.sub!=1||g[31]!=0x8006a600u||
           g[29]+24u!=call_.sp||r.u(g[29]+16u)!=0x80069af4u||!prefix(6)){cancel(h);return;}
        confirm_call_=call_.serial;confirm_sp_=g[29];confirm_root_=root_generation_;return;
    }
    if(event==SRW_VISUAL_ANIMATION_BEGIN){
        if(stage_!=Stage::animation)return;
        const bool route=call_.valid&&call_.operand==animation&&call_.op==0x70&&call_.sub==5&&call_.target==0x800d46d4u&&
            g[31]==0x800d4708u&&g[29]+24u==call_.sp&&r.u(g[29]+16u)==0x80069af4u&&
            prefix(7)&&r.u(stack+24)==0x80011e61u&&confirm_root_==root_generation_&&mapping(r)&&
            r.u(0x8013c110u,2)==3&&r.u(0x8013c108u,2)==2;
        const auto cap=expected_profile();const auto lease=policy_.pending_lease();
        if(!route||!r.ok||policy_.can_begin(lease,cap,true,true)!=Result::ok){cancel(h);return;}
        if(!h.begin(lease))return; // Keep request unconsumed; original guest still runs.
        if(policy_.begin(lease,cap,{true,true,true})!=Result::ok){(void)h.cancel(lease);cancel(h);return;}
        lease_=lease;consumed_=true;stage_=Stage::active;return;
    }
    if(event==SRW_VISUAL_COMMIT_ENTER){
        if(!consumed_||terminal_)return;
        if(commit_.valid){cancel(h);return;}
        const bool route=call_.valid&&call_.operand==commit&&call_.op==0x89&&call_.sub==5&&call_.target==0x800934f4u&&
            g[31]==0x80093528u&&g[29]+24u==call_.sp&&r.u(g[29]+16u)==0x80069af4u&&
            prefix(7)&&r.u(stack+24)==0x80011e8au&&
            r.range(g[29]-0x208u,0x220u)&&!(g[29]&3u);
        if(!route||!r.ok){cancel(h);return;}
        commit_.valid=true;commit_.occurrence=call_.serial;commit_.sp=g[29];commit_.ra=g[31];commit_.outer=r.u(g[29]+16u);
        for(unsigned i=0;i<8;++i)commit_.saved[i]=g[16+i];
        commit_.saved[8]=g[30];
        if(policy_.suppress_outputs()){
            if(policy_.commit_enter(lease_,{commit_.occurrence,commit_.sp,commit_.ra,true})!=Result::ok){cancel(h);return;}
            stage_=Stage::committing;
        }
        return;
    }
    if(event==SRW_VISUAL_COMMIT_TAIL){
        if(!consumed_||terminal_)return;
        bool valid=commit_.valid&&a==commit_.ra&&g[31]==a&&g[29]==commit_.sp&&g[2]==0x6001u&&
            r.u(g[29]+16u)==commit_.outer&&prefix(7)&&r.u(stack+24)==0x80011e8au;
        for(unsigned i=0;i<8;++i)valid=valid&&g[16+i]==commit_.saved[i];
        valid=valid&&g[30]==commit_.saved[8]&&r.ok;
        if(!valid){cancel(h);return;}
        if(policy_.suppress_outputs()){
            if(policy_.normal_tail(lease_,{commit_.occurrence,g[29],a,g[2],true,true})!=Result::ok){cancel(h);return;}
            if(!h.end(lease_)){cancel(h);return;}
        }
        terminal_=true;stage_=Stage::closed;commit_.valid=false;return;
    }
    cancel(h);
}
bool Decoder::confirm(Cpu c,Memory memory,std::uint32_t synthetic,bool native_ok,Host& h) noexcept {
    if(!sync(h))return false;
    if(!native_ok||!c.g||c.g[0]){cancel(h);return false;}
    if(stage_!=Stage::prompt)return false;
    Read r(memory);const auto* g=c.g;
    if(!call_.valid||call_.serial!=confirm_call_||confirm_root_!=root_generation_||g[28]!=gp||
       g[29]+40u!=confirm_sp_||r.u(g[29]+32u)!=0x8006a600u||
       g[2]!=synthetic||r.u(operand)!=prompt||r.u(depth)!=6){cancel(h);return false;}
    for(unsigned i=0;i<6;++i)if(r.u(stack+4*i)!=prefix_[i]){cancel(h);return false;}
    if(packet_.generation<=prompt_floor_)return false;
    bool banks=true;for(unsigned i=0;i<3;++i)banks=banks&&r.u(0x801557e2u+2*i,2)==packet_.bank[i]&&r.u(0x801557f2u+2*i,2)==packet_.bank[i+3];
    const auto& p=packet_;const bool square_down=p.bank[1]==0x80&&p.bank[4]==0x80;
    const bool fresh_banks=p.bank[0]==0x80&&p.bank[3]==0x80&&
        (p.bank[0]&p.bank[1]&~p.bank[2])==0x80&&(p.bank[3]&p.bank[4]&~p.bank[5])==0x80;
    Sample s;s.context=context_;s.raw_generation=s.mapped_generation=p.generation;
    s.raw_active_low=swap(std::uint16_t(~p.bank[1]));s.mapped_active_low=swap(std::uint16_t(~p.bank[4]));
    s.synthetic=synthetic;s.packet_valid=p.valid&&banks&&r.ok;s.identity_mapping=p.identity&&mapping(r);
    s.eligible=menu(r)&&g[19]==p.bank[0]&&g[16]==(g[19]|synthetic)&&(!square_down||fresh_banks);
    if(policy_.sample(s)!=Result::request_created)return false;
    stage_=Stage::confirm_return;return true;
}
}
