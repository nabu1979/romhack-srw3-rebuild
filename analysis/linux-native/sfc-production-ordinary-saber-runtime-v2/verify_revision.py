#!/usr/bin/env python3
# Private authored explicit revision comparison; no new license grant.
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OLD=ROOT/'public/sfc-production-ordinary-saber-runtime'
def expected(name):
 s=(OLD/name).read_text()
 for a,b in [('sfc-ordinary-saber-owner/','sfc-ordinary-saber-owner-v2/'),('sfc-ordinary-saber-producer-receipt/','sfc-ordinary-saber-producer-receipt-v2/')]:s=s.replace(a,b)
 for n in ['ordinary_saber_host','ordinary_saber_endpoint','ordinary_saber_producer','ordinary_saber_owner','ordinary_gm_saber','srw_ordinary_saber_runtime']:s=s.replace(n,n+'_v2')
 s=s.replace('ordinary_saber_counter_once_v1','ordinary_saber_counter_once_v2')
 if name=='card_backend.cpp':s=s.replace('0xbe3e8,0x1740};','0xbe3e8,0x1740,0xc06ac,0x1e0,0xc1d34,0x38,0xc8c9c,0x2e4,0xb4b78,0x54,0xb48d8,0x9c};')
 return s

def verify():
 for name in ('production_host.cpp','production_host.hpp','runtime_bridge.cpp','runtime_bridge.hpp','card_backend.cpp','card_backend.hpp'):
  if (HERE/name).read_text()!=expected(name):raise ValueError('unexpected host ordering/guard change '+name)
 return {'explicit_revision_files':6,'same_publication_card_boot_ordering':True,'new_executable_spans':5}
if __name__=='__main__':print(verify())
