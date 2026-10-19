#!/usr/bin/env python3
# Private authored explicit-copy recipe; no new license grant.
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
FILES=('trial_model.hpp','trial_model.cpp','cleanup_guard.hpp','cleanup_guard.cpp','runtime_owner.hpp','runtime_owner.cpp')
def rendered(name):
 s=(ROOT/'public/sfc-gm-saber-trial'/name).read_text()
 s=s.replace('sfc_gm_saber_trial','ordinary_gm_saber_v2').replace('srw_saber_runtime','srw_ordinary_saber_runtime_v2')
 if name=='trial_model.hpp':
  s=s.replace('#include "saber_source.hpp"','#include "../sfc-gm-saber-trial/saber_source.hpp"').replace('#include "saber_packet_contract.hpp"','#include "../sfc-gm-saber-trial/saber_packet_contract.hpp"')
  s=s.replace('bool fixed_fields_verified=false;','bool fixed_fields_verified=false;\n    bool manual_selection_snapshot_verified=false;')
  s=s.replace('// Exactly one first encounter from pristine idle. Full HP/morale100/EN91,80,\n// source-derived nonlethality and fixed coordinates are mandatory.','// Exactly one first qualified encounter. Full HP/morale100 and the original\n// source-derived nonlethality remain. Current coordinates/EN are bound to the\n// separately authenticated real manual selection snapshot, never a PST.')
 if name=='trial_model.cpp':
  s=s.replace('    constexpr std::array<std::array<std::uint32_t,2>,2> coordinates{{{3,19},{3,20}}};\n','')
  s=s.replace('if(!live.fixed_fields_verified||!nonzero(live.raw_snapshot)||','if(!live.fixed_fields_verified||!live.manual_selection_snapshot_verified||!nonzero(live.raw_snapshot)||')
  s=s.replace('live.en!=std::array<std::uint32_t,2>{91,80}||live.coordinates!=coordinates','live.en[0]>100||live.en[1]>80||\n       live.coordinates[0][0]>=64||live.coordinates[0][1]>=64||\n       live.coordinates[1][0]>=64||live.coordinates[1][1]>=64')
  s=s.replace('// Use wide unsigned differences only after equality to the retained fixed\n    // coordinates. No inferred PS1-to-SFC tile class or generic minimum range.','// Coordinates are bounded then tied to the original writer/Start snapshot\n    // by the borrowing adapter. Original range 1 and typed-space checks remain.')
 if name=='runtime_owner.hpp':
  s=s.replace('#include "cleanup_guard.hpp"','#include "cleanup_guard.hpp"\n#include "../sfc-ordinary-saber-producer-receipt-v2/producer_receipt.hpp"')
  s=s.replace('std::array<Sample,256>','std::array<Sample,512>')
  s=s.replace('Error admit(Memory, const unsigned* gpr, const Source&, State&) noexcept;','// Internal reader: the enclosing Adapter validates the opaque producer receipt.\nError admit(Memory, const unsigned* gpr, const Source&,\n            const srw3::ordinary_saber_producer_v2::Snapshot&,State&) noexcept;')
 if name=='runtime_owner.cpp':
  s=s.replace('const unsigned initial_words[2]={0x2b161303u,0x0f091403u};','const unsigned required_headers[2]={0x2b160000u,0x0f090000u};')
  s=s.replace('need(r.u(unit,4)==initial_words[i],Error::raw_initial_position);','need((r.u(unit,4)&0xffff0000u)==required_headers[i],Error::raw_unit_header);')
  s=s.replace('Error admit(Memory memory,const unsigned* g,const Source& source,State& out)noexcept{','Error admit(Memory memory,const unsigned* g,const Source& source,\n            const srw3::ordinary_saber_producer_v2::Snapshot& selection,State& out)noexcept{')
  s=s.replace('const auto battle=classify(r,g);model::Route selected{};', '''need(selection.count==132,Error::raw_profile);
        for(unsigned i=0;i<selection.count;++i){const auto&f=selection.fields[i];need(r.u(f.address,f.width)==f.value,Error::raw_profile);}
        const auto battle=classify(r,g);model::Route selected{};''')
  s=s.replace('        next.raw_seal=digest(next.raw);\n        model::Token token{};', '''        for(unsigned i=0;i<2;++i){
            const auto& key=battle.actors[i];const auto base=roots(r);
            need(selection.units[i]==base[0]+16*key.slot&&selection.robots[i]==base[1]+30*key.row&&
                 selection.pilots[i]==base[2]+12*key.row&&live.coordinates[i][0]==selection.x[i]&&
                 live.coordinates[i][1]==selection.y[i]&&live.en[i]==selection.en[i],Error::raw_profile);
        }
        for(unsigned i=0;i<selection.count;++i)add(next.raw,r,selection.fields[i].address,selection.fields[i].width);
        next.raw_seal=digest(next.raw);live.raw_snapshot=next.raw_seal;live.manual_selection_snapshot_verified=true;
        model::Token token{};''')
 return '// Explicit authored ordinary-receipt derivative; no new license grant.\n'+s
if __name__=='__main__':
 import sys
 for name in FILES:
  result=rendered(name)
  if '--write' in sys.argv:(HERE/name).write_text(result)
  elif (HERE/name).read_text()!=result:raise ValueError('explicit copy mismatch '+name)
 print('PASS six explicit owner copies; all other source body preserved')
