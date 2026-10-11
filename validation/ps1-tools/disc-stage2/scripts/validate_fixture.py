#!/usr/bin/env python3
"""Repeat a bounded original-fixture disc round trip and emit inspectable metrics."""
import hashlib,json,os,re,subprocess,sys,wave,xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; F=ROOT/'fixture'; R=ROOT/'results'; L=ROOT/'logs'
MK=ROOT/'tools/mkpsxiso/mkpsxiso-2.30-Linux/bin/mkpsxiso'
DUMP=MK.with_name('dumpsxiso'); CHD=ROOT/'tools/mame/usr/bin/chdman'
ENV={**os.environ,'TZ':'UTC','LD_LIBRARY_PATH':str(ROOT/'tools/mame/usr/lib/x86_64-linux-gnu')}
def run(name,args):
    p=subprocess.run([str(x) for x in args],cwd=F,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (L/(name+'.log')).write_bytes(p.stdout)
    if p.returncode: raise RuntimeError(f'{name} returned {p.returncode}: {p.stdout.decode(errors="replace")}')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name):return (F/name).read_bytes()
def cue(name):
    return '\n'.join(s.strip() for s in (F/name).read_text().splitlines() if not s.startswith('FILE '))
def files_from_iso(iso):
    assert iso[16*2048:16*2048+7]==b'\x01CD001\x01'
    root=iso[16*2048+156:16*2048+190];out=[]
    def visit(rec,prefix=''):
        start=int.from_bytes(rec[2:6],'little');size=int.from_bytes(rec[10:14],'little')
        d=iso[start*2048:start*2048+size];i=0
        while i<len(d):
            n=d[i]
            if not n:i=((i//2048)+1)*2048;continue
            ent=d[i:i+n];i+=n;fn=ent[33:33+ent[32]]
            if fn in (b'\0',b'\1'):continue
            name=prefix+fn.decode('ascii').split(';')[0]
            lba=int.from_bytes(ent[2:6],'little');sz=int.from_bytes(ent[10:14],'little');directory=bool(ent[25]&2)
            out.append({'path':name,'lba':lba,'bytes':sz,'directory':directory,**({} if directory else {'sha256':sha(iso[lba*2048:lba*2048+sz])})})
            if directory:visit(ent,name+'/')
    visit(root);return out
subprocess.run([sys.executable,str(ROOT/'scripts/create_fixture.py')],check=True)
run('mkpsxiso-original',[MK,'-y','-lba',R/'original-lba.txt','fixture.xml'])
run('dumpsxiso-original',[DUMP,'-l','-x','extracted','-s','extracted.xml','original.cue'])
run('mkpsxiso-rebuilt',[MK,'-y','-o','rebuilt.bin','-c','rebuilt.cue','-lba',R/'rebuilt-lba.txt','extracted.xml'])
# Generated original has no license. Remove the inferred synthetic license only for this fixture.
# Never apply this step automatically to a user-provided disc.
t=ET.parse(F/'extracted.xml');tr=t.getroot().find('track');tr.remove(tr.find('license'));t.write(F/'extracted-no-license.xml',encoding='utf-8',xml_declaration=True)
run('mkpsxiso-rebuilt-no-license',[MK,'-y','-o','rebuilt-no-license.bin','-c','rebuilt-no-license.cue','extracted-no-license.xml'])
run('chd-create',[CHD,'createcd','-f','-i','original.cue','-o','original.chd'])
run('chd-info',[CHD,'info','-i','original.chd'])
run('chd-verify',[CHD,'verify','-i','original.chd'])
run('chd-extract',[CHD,'extractcd','-f','-i','original.chd','-o','chd-extracted.cue','-ob','chd-extracted.bin'])
a=read('original.bin');b=read('rebuilt.bin');c=read('rebuilt-no-license.bin');d=read('chd-extracted.bin')
diff=Counter(i//2352 for i,(x,y) in enumerate(zip(a,b)) if x!=y)
iso=lambda raw:b''.join(raw[i*2352+24:i*2352+24+2048] for i in range(50))
iso_a,iso_b=iso(a),iso(b);(F/'original-data.iso').write_bytes(iso_a);(F/'rebuilt-data.iso').write_bytes(iso_b)
file_metrics=[]
for src,dst in [('SYSTEM.CNF','SYSTEM.CNF'),('TEST.EXE','TEST.EXE'),('PAYLOAD.BIN','DATA/PAYLOAD.BIN'),('EMPTY.DAT','DATA/EMPTY.DAT')]:
    x=read('source/'+src);y=read('extracted/'+dst);file_metrics.append({'path':dst,'bytes':len(x),'source_sha256':sha(x),'extracted_sha256':sha(y),'equal':x==y})
with wave.open(str(F/'source/TONE.WAV'),'rb') as w:x=w.readframes(w.getnframes())
with wave.open(str(F/'extracted/TRACK-02.WAV'),'rb') as w:y=w.readframes(w.getnframes())
record={'fixture':'Original PS-X EXE + original deterministic payload + empty file + synthesized CDDA; no commercial game/BIOS/SDK/license data',
 'tools':{'mkpsxiso':'2.30','dumpsxiso':'2.30','chdman':'0.276 Debian 0.276+dfsg.1-1+deb13u1'},
 'image_bytes':len(a),'image_sectors_2352':len(a)//2352,'tracks':[{'track':1,'type':'MODE2/2352','index1_lba':0,'sectors':50},{'track':2,'type':'AUDIO','index0_lba':50,'index1_lba':200,'audio_sectors':75,'pregap_sectors':150}],
 'hashes':{n:sha(read(n)) for n in ['original.bin','rebuilt.bin','rebuilt-no-license.bin','chd-extracted.bin','original.chd','original-data.iso','rebuilt-data.iso']},
 'default_rebuild_byte_identical':a==b,'default_rebuild_different_bytes':sum(diff.values()),'default_rebuild_different_sectors':dict(diff),
 'default_rebuild_differences_only_edc_ecc_in_lba_0_to_11':all(i//2352<12 and i%2352>=2072 for i,(x,y) in enumerate(zip(a,b)) if x!=y),
 'no_license_fixture_rebuild_byte_identical':a==c,'chd_roundtrip_byte_identical':a==d,
 'cue_tracks_and_indices_equal':len({cue(n) for n in ['original.cue','rebuilt.cue','rebuilt-no-license.cue','chd-extracted.cue']})==1,
 'iso_2048_projection_equal':iso_a==iso_b,'source_and_extracted_files':file_metrics,'audio_pcm_equal':x==y,'audio_pcm_sha256':sha(x),
 'iso_files_original':files_from_iso(iso_a),'iso_files_rebuilt':files_from_iso(iso_b),
 'limitation':'No real-disc verification yet. The generated no-license fixture exposes an EDC/ECC normalization in the default extracted license path. Do not generalize the fixture-specific no-license workaround to commercial discs.'}
(R/'fixture-validation.json').write_text(json.dumps(record,indent=2)+'\n')
assert all(f['equal'] for f in file_metrics) and x==y and a==c and a==d and iso_a==iso_b
assert record['cue_tracks_and_indices_equal'] and record['iso_files_original']==record['iso_files_rebuilt']
assert record['default_rebuild_differences_only_edc_ecc_in_lba_0_to_11']
print(json.dumps(record,indent=2))
