// SPDX-License-Identifier: MIT
#include "trial_gate.hpp"
#include <stdexcept>
namespace srw_trial {
Outcome compute(const unsigned char* ram,unsigned bytes,const unsigned* g,const fixed_exchange::Result& src,unsigned& output) noexcept {
 try {
 auto check=[](bool b){if(!b)throw std::runtime_error("guard");};
 check(ram&&g&&bytes==0x200000);
 auto u=[&](unsigned a,unsigned n=1){unsigned p=a&0x1fffffffU;check(n<=bytes&&p<=bytes-n);unsigned v=0;for(unsigned k=0;k<n;k++)v|=unsigned(ram[p+k])<<(k*8);return v;};
 unsigned sp=g[29];check((sp&3)==0 && sp>=0x80000000U && sp<=0x801ffa2cU);
 if(u(sp+0x404,4)!=0x80095284U)return Outcome::prediction;
 unsigned dir;
 if(g[30]==62&&g[21]==7&&g[20]==1)dir=0;
 else if(g[30]==7&&g[21]==62&&g[20]==2)dir=1;
 else return Outcome::rejected;
 const unsigned ids[2]={224,211},pids[2]={322,170},levels[2]={4,2},slots[2]={62,7},rows[2]={22,9},weapons[2]={825,784},ws[2]={1,2},hp[2]={800,900},en[2]={91,80},words[2]={0x2b161303,0x0f091403};
 unsigned ub=u(0x8013bd28,4),rb=u(0x8013bd34,4),pb=u(0x8013bd38,4),tiles=u(0x80150cf0,4);
 check(ub>=0x80000000&&ub<=0x801ff000&&rb>=0x80000000&&rb<=0x801ff000&&pb>=0x80000000&&pb<=0x801ff000&&tiles>=0x80000000&&tiles<=0x801fe000);
 for(unsigned a=0;a<2;a++){
  unsigned unit=ub+16*slots[a],robot=rb+30*rows[a],pilot=pb+12*rows[a];
  check(u(0x8013bffc+a)==slots[a]&&u(0x8013c0ac+a)==ws[a]);
  check(u(unit,4)==words[a]&&u(unit+2)==rows[a]&&u(unit+8,4)==65535&&(u(unit+4)&1)==0);
  check(u(robot,2)==ids[a]&&u(robot+16)==rows[a]&&u(pilot,2)==pids[a]&&u(pilot+2)==levels[a]&&u(pilot+9)==100);
  unsigned w2=u(robot+2,2),w4=u(robot+4,2),w6=u(robot+6,2);
  check(((w2>>9)&15)==0&&(w2>>13)==0&&(w4&0xffff)==0&&(w6&1)==0);
  for(unsigned k=0;k<4;k++)check(u(robot+18+k)==0);
  check(u(robot+22,2)==hp[a]&&u(robot+24,2)==en[a]);
  unsigned stage=(u(robot+7+ws[a]/2)>>(ws[a]%2?0:4))&15;
  check(stage==(a==0?3U:0U));
  check(u(tiles+64*u(unit+1)+u(unit))==24);
 }
 check((u(0x80150391)&15)==9);
 unsigned state=u(0x8013bd3c,4);check(state>=0x80000000&&state<=0x801fe000);
 check(u(state+0x10a+0x12*7+1)==8);
 const unsigned ds[4]={0x8015a428,0x801557c0,0x8015d948,0x80156278};
 for(unsigned k=0;k<4;k++){check(u(0x80052818+4*k,4)==ds[k]);check(u(ds[k]+0x16,2)==0&&u(ds[k]+0x18,2)==0&&u(ds[k]+0x1a)==0);}
 unsigned result=u(sp+0x3ec,4);check(result==(dir==0?0x8013c110U:0x8013c108U)&&u(result,2)==(dir==0?3U:2U));
 check(g[18]==0x51eb851f&&u(sp+0x3d8)==0&&u(sp+0x5d0)==255);
 check(g[19]==sp+0x10+20*ws[dir]&&u(g[19]+0x2c,2)==weapons[dir]);
 check(g[16]==100&&g[23]==100&&u(sp+0x3d0)==120&&u(sp+0x3d1)==120);
 check(u(sp+0x379)==100&&u(sp+0x3a9)==100);
 check(u(g[19]+0x30,2)==(dir==0?500U:420U));
 unsigned selector=(u(g[19]+0x32,2)>>8)&1;
 check(selector==dir&&u(sp + 0x37eU + selector)==(dir==0?76U:84U)&&u(sp+0x1de,2)==(dir==0?100U:80U));
 check(u(sp+0x26,2)==hp[dir]&&u(sp+0x2a,2)==hp[dir]&&u(sp+0x1d6,2)==hp[1-dir]&&u(sp+0x1da,2)==hp[1-dir]);
 unsigned wf=u(g[19]+0x32,2),df=u(sp+0x364,4),wt=u(g[19]+0x3e);
 check(!(wf&0x200&&df&0x20)&&!(wt>=2&&df&0x80));
 auto input=src.exchanges[dir].prepared;
 input.attack_morale=u(sp+0x379);input.defense_morale=u(sp+0x3a9);
 srw3::sfc_reference::CoreResult core{};
 check(srw3::sfc_reference::evaluate_prepared_core(input,core)==srw3::sfc_reference::Error::none);
 check(core.damage_core>=10&&core.damage_core<hp[1-dir]);
 output=core.damage_core;return Outcome::applied;
 }catch(...){return Outcome::rejected;}
}
}
