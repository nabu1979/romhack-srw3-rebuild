#!/usr/bin/env python3
"""Write explicitly synthetic trial RNG inputs; never production seed material."""
import argparse, hashlib, json, struct
from pathlib import Path

def fixture(name):
    words=[0]*64
    if name=='ordinary_hits': words[10]=words[12]=100
    elif name=='both_miss': words[9]=words[10]=99
    elif name!='both_critical': raise ValueError(name)
    return words

def expected(words):
    ring=words.copy();pointer=0;out=[]
    def draw():
        nonlocal pointer
        v=ring[((pointer-0x6e)&0x7e)//2]^ring[((pointer-0x30)&0x7e)//2]
        ring[pointer//2]=v;pointer=(pointer+2)&0x7e
        return v
    # Scalar expectations are named fixed-profile data, not extracted game code.
    for hit,threshold,core,hp in [(99,3,325,900),(86,1,357,800)]:
        h=draw();hit_ok=h%100<hit;c=draw() if hit_ok else None
        critical=hit_ok and c%256<threshold
        damage=core*(2 if critical else 1) if hit_ok else 0
        out.append(dict(hit_word=h,critical_word=c,hit=hit_ok,critical=critical,
                        damage=damage,result_hp=hp-damage,pointer_after=pointer))
    return out

def main():
    ap=argparse.ArgumentParser();ap.add_argument('output',type=Path);args=ap.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    records=[]
    for name in ['ordinary_hits','both_critical','both_miss']:
        words=fixture(name)
        wire=struct.pack('<8sHHIII8s64H',b'SRW3RNG\0',1,32,160,1,0,b'\0'*8,*words)
        assert len(wire)==160
        path=args.output/(name+'.rng');path.write_bytes(wire)
        records.append(dict(name=name,file=path.name,sha256=hashlib.sha256(wire).hexdigest(),expected=expected(words)))
    manifest=dict(schema_version=1,kind='explicit_synthetic_fixed_exchange_rng_fixture',
                  production_seed=False,game_run=False,source_game_bytes_included=False,fixtures=records)
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
