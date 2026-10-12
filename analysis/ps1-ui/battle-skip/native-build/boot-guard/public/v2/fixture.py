# SPDX-License-Identifier: MIT
"""Self-authored tiny executable, auxiliary and ISO fixtures; no game input."""
import argparse, importlib.util, json, struct, sys
from pathlib import Path
from loader import *
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
PRIVATE=HERE.parents[1]/'private/v2'
TARGET=0x80010000

def fixtures(guard_mode='full'):
    t=Asm(TARGET);t.label('target_entry');t.li('t0',TARGET+0x300);t.li('t1',0x600df00d);t.sw('t1',0,'t0');t.label('target_done');t.jump('target_done')
    body=bytearray(t.finish().ljust(4096,b'\0'))
    patches=[]
    for i in range(11):
        address=TARGET+0x400+i*4;struct.pack_into('<I',body,address-TARGET,0x11220000+i)
        patches.append((address,0x33440000+i))
    target=exe(bytes(body),TARGET,TARGET)
    a=Asm(AUX);a.label('init_entry');a.li('t0',STATE);a.li('t1',16);a.label('zero')
    a.sw('zero',0,'t0');a.add('t0','t0',4);a.add('t1','t1',-1);a.b(5,'t1','zero','zero')
    a.li('t0',STATE)
    for o,v in [(0,0x53514b31),(12,1),(60,0x51cafe51)]:a.li('t1',v);a.sw('t1',o,'t0')
    a.jr('ra');aux=a.finish().ljust(4096,b'\0')
    c=make_contract(target,sha(target),aux,patches,AUX);g=generate(c,guard_mode=guard_mode)
    return dict(target=target,aux=aux,generated=g,target_rows=t.rows,aux_rows=a.rows,target_done=t.labels['target_done'])

def both(n,width): return n.to_bytes(width,'little')+n.to_bytes(width,'big')
def record(name,lba,size,dir=False):
    name=name if isinstance(name,bytes) else name.encode('ascii')
    n=33+len(name)+(1 if len(name)%2==0 else 0)
    b=bytearray(n);b[0]=n;b[2:10]=both(lba,4);b[10:18]=both(size,4);b[18:25]=bytes([126,10,12,0,0,0,0]);b[25]=2 if dir else 0;b[28:32]=both(1,2);b[32]=len(name);b[33:33+len(name)]=name
    return bytes(b)

def sector_encoder():
    p=ROOT/'opening-telop/native-disc-patch/patch_disc.py'
    need(sha(p.read_bytes())=='250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b','Approved self-authored sector encoder')
    spec=importlib.util.spec_from_file_location('fixed_sector_encoder',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def make_disc(files):
    # Fresh 128-sector self-authored fixture. Root at22, path tables18/19.
    count=128;payload=[bytearray(2048)for _ in range(count)];root=bytearray(record(b'\0',22,2048,True)+record(b'\1',22,2048,True));lba=24;extents={}
    for name,data in sorted(files.items()):
        root+=record(name+';1',lba,len(data));extents[name]=dict(lba=lba,size=len(data))
        sectors=max(1,(len(data)+2047)//2048)
        for i in range(sectors):payload[lba+i][:]=data[i*2048:(i+1)*2048].ljust(2048,b'\0')
        lba+=sectors
    need(lba<128 and len(root)<=2048,'Fixture bounded layout');payload[22][:]=root.ljust(2048,b'\0')
    p=payload[16];p[0:7]=b'\x01CD001\x01';p[8:40]=b'PLAYSTATION'.ljust(32);p[40:72]=b'SELF_AUTHORED_LOADER'.ljust(32);p[80:88]=both(count,4);p[120:124]=both(1,2);p[124:128]=both(1,2);p[128:132]=both(2048,2);p[132:140]=both(10,4);struct.pack_into('<I',p,140,18);struct.pack_into('>I',p,148,19);p[156:190]=record(b'\0',22,2048,True);p[881]=1
    payload[17][:7]=b'\xffCD001\x01';payload[18][:10]=b'\x01\0'+struct.pack('<IH',22,1)+b'\0\0';payload[19][:10]=b'\x01\0'+struct.pack('>IH',22,1)+b'\0\0'
    enc=sector_encoder();raw=[]
    for i,data in enumerate(payload):
        s=enc.SYNC+enc.address(i)+b'\x02'+bytes([0,0,8,0])*2+bytes(data)+bytes(280)
        raw.append(enc.regenerated(s))
    return b''.join(raw),extents

def case_files(f,name):
    files={'WRAP.EXE':f['generated']['exe'],'TARGET.EXE':f['target'],'SKIP.BIN':f['aux'],
        'SYSTEM.CNF':b'BOOT = cdrom:\\WRAP.EXE;1\r\nTCB = 4\r\nEVENT = 10\r\nSTACK = 801fff00\r\n'}
    if name=='missing_aux':del files['SKIP.BIN']
    elif name=='short_aux':files['SKIP.BIN']=f['aux'][:2048]
    elif name=='corrupt_aux':b=bytearray(f['aux']);b[333]^=0x40;files['SKIP.BIN']=bytes(b)
    elif name=='missing_target':del files['TARGET.EXE']
    elif name=='bad_header':b=bytearray(f['target']);b[0]^=1;files['TARGET.EXE']=bytes(b)
    elif name=='bad_range':b=bytearray(f['target']);struct.pack_into('<I',b,0x18,BASE);files['TARGET.EXE']=bytes(b)
    elif name=='short_header':files['TARGET.EXE']=f['target'][:1024]
    elif name=='short_target':files['TARGET.EXE']=f['target'][:4096]
    elif name=='corrupt_target':b=bytearray(f['target']);b[2048+333]^=0x40;files['TARGET.EXE']=bytes(b)
    elif name!='success':raise ValueError('Unknown fixture case')
    return files

CASES=['success','missing_aux','short_aux','corrupt_aux','missing_target','bad_header','bad_range','short_header','short_target','corrupt_target']

def build(out,name):
    need(not out.exists(),'Fresh fixture directory only');out.mkdir(parents=True)
    f=fixtures();files=case_files(f,name);disc,extents=make_disc(files)
    (out/'fixture.bin').write_bytes(disc);(out/'fixture.cue').write_text('FILE "fixture.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    g=f['generated'];manifest=dict(schema='self-authored-wrapper-fixture-v1',case=name,labels=g['labels'],contract=g['contract'],code_data_bytes=g['code_data_bytes'],stack_frame=g['frame'],stages=g['stages'],target_done=f['target_done'],files={k:dict(bytes=len(v),sha256=sha(v))for k,v in files.items()},disc_sha256=sha(disc),extents=extents)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    for k,v in files.items():(out/k).write_bytes(v)
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--case',choices=CASES,required=True);args=p.parse_args();m=build(args.out,args.case);print(json.dumps({k:m[k]for k in ['case','code_data_bytes','stack_frame','disc_sha256']},indent=2))
