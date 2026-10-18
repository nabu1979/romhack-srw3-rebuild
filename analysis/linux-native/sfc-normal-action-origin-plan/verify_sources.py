#!/usr/bin/env python3
"""Read-only assertions for the bounded UI script edges described in README."""
import hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
b=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
BASE=0x8000f800
checks=0
def check(x):
 global checks
 if not x:raise RuntimeError('source contract changed')
 checks+=1
check(hashlib.sha256(b).hexdigest()=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319')
def u(a,n=1):return int.from_bytes(b[a-BASE:a-BASE+n],'little')
def target(a):return a+int.from_bytes(b[a-BASE:a-BASE+2],'little',signed=True)
for a,v in [(0x8011dc08+0x88*4,0x8008ff00),(0x80122718,0x8008ff44),(0x80122718+8*4,0x80093100)]:check(u(a,4)==v)
for a,v in [(0x800111b3,0x800111eb),(0x800111f5,0x8001119c),(0x800111f7,0x800111f9),(0x80011205,0x8001122d),(0x800111b5,0x8001136a),(0x80011209,0x80011282)]:check(target(a)==v)
for a,v in [(0x800111f1,0x80011a8c),(0x80011a96,0x800119c0),(0x80011abb,0x80011aca),(0x80011372,0x80011ba5),(0x8001128a,0x80011ba5)]:check(u(a)==5 and target(a+1)==v)
for a,sub in [(0x80011a8e,0),(0x80011a91,1),(0x80011aa2,2),(0x80011aa5,3),(0x800111f9,10),(0x80011233,8),(0x80011235,10)]:check(u(a)==0x88 and u(a+1)==sub)
check(u(0x800111fb)==0x11);check(u(0x80011237)==0x10)
check(u(0x800111b0)==0x12 and u(0x80011204)==0x12)
print(f'PASS {checks} static source assertions; no game executed')
