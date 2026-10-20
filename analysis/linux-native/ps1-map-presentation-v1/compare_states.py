#!/usr/bin/env python3
"""Read test-created PST sections; emit bounded comparison metrics, never RAM dumps."""
from pathlib import Path
import argparse,hashlib,json,struct,zlib
ROOT=Path(__file__).resolve().parents[2]
def ram(path):
 path=path.resolve()
 if ROOT/'private' not in path.parents:raise ValueError('private test state required')
 b=path.read_bytes();off=36
 for _ in range(struct.unpack_from('<I',b,28)[0]):
  tag,flags,n=struct.unpack_from('<IIQ',b,off);d=b[off+16:off+16+n];off+=16+n
  if len(d)!=n:raise ValueError('truncated section')
  if tag==2:
   out=zlib.decompress(d[4:]) if flags&1 else d
   if len(out)!=0x200000:raise ValueError('unexpected RAM length')
   return out
 raise ValueError('RAM section absent')
def u(r,a,n=4):
 at=a-0x80000000
 if at<0 or at+n>len(r):raise ValueError('RAM bounds')
 return int.from_bytes(r[at:at+n],'little')
def block(r,a,n):
 u(r,a,n);return r[a-0x80000000:a-0x80000000+n]
def metrics(r,actors):
 at=u(r,0x8013bd28);rt=u(r,0x8013bd34);pt=u(r,0x8013bd38);d=u(r,0x8013bd3c)
 out={'actors':{},'action_resource_byte':u(r,d+0xac,1),'money':u(r,d+0x16,3),'money_aggregate':u(r,d+0x104),'experience_aggregate':u(r,d+0x100),'current_participants':[u(r,0x8013bffc+i,1)for i in range(2)],'selected_actions':[u(r,0x8013c0ac+i,1)for i in range(2)],'result_records':[[u(r,a,2),u(r,a+2,2),u(r,a+4,2)]for a in [0x8013c110,0x8013c108]],'vm':{'operand':u(r,0x8013bf78),'depth':u(r,0x8013bf98),'opcode':u(r,0x8013bf7c)}}
 for actor in actors:
  row=at+16*actor;rawindex=u(r,row+2,1);raw=rt+30*rawindex;pilotindex=u(r,raw+0x10,1);pilot=pt+12*pilotindex
  out['actors'][str(actor)]={'ammo_resource_row_sha256':hashlib.sha256(block(r,d+0x10a+18*(actor&0x7f),18)).hexdigest(),'raw_index':rawindex,'pilot_index':pilotindex,'HP':u(r,raw+0x16,2),'EN':u(r,raw+0x18,2),'level':u(r,pilot+2,1),'EXP_debt_raw':u(r,pilot+4,2),'kills':u(r,pilot+6,2),'morale':u(r,pilot+9,1),'actor_row_sha256':hashlib.sha256(block(r,row,16)).hexdigest(),'raw_robot_row_sha256':hashlib.sha256(block(r,raw,30)).hexdigest(),'raw_pilot_row_sha256':hashlib.sha256(block(r,pilot,12)).hexdigest()}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('before',type=Path);p.add_argument('normal',type=Path);p.add_argument('skip',type=Path);a=p.parse_args()
 b=ram(a.before);actors=[u(b,0x8013bffc+i,1)for i in range(2)]
 values={k:metrics(ram(v),actors)for k,v in vars(a).items()}
 equal={k:values['normal'][k]==values['skip'][k]for k in ('actors','money','money_aggregate','experience_aggregate','action_resource_byte')}
 equal['immutable_results']=[x[:2] for x in values['normal']['result_records']]==[x[:2] for x in values['skip']['result_records']]
 print(json.dumps({'schema':'bounded-test-state-comparison-v1','state_sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest()for k,v in vars(a).items()},'metrics':values,'equal':equal,'limits':['Read only test-created states; not all campaign state','Presentation +4 and VM/frame need not match; same-phase equivalence must be judged separately','Physical audio and future RNG equivalence not established']},indent=2))
