# SPDX-License-Identifier: MIT
"""Bounded read-only ISO9660 boot identification, not game analysis or execution."""
import hashlib,json,re,struct,sys
from pathlib import Path

def inspect(path,output_dir):
 path=Path(path);out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
 f=path.open('rb');size=path.stat().st_size
 def rawsector(lba):
  if lba<0 or (lba+1)*2352>size:raise ValueError('LBA outside image')
  f.seek(lba*2352);s=f.read(2352)
  if s[:12]!=b'\x00'+b'\xff'*10+b'\x00':raise ValueError('Not a raw data sector')
  mode=s[15]
  if mode==2:
   if s[18]&0x20:raise ValueError('Form 2 sector not suitable for ISO9660 file read')
   return s[24:2072]
  if mode==1:return s[16:2064]
  raise ValueError('Unsupported sector mode')
 def extent(lba,n,maxbytes=16*1024*1024):
  if n<0 or n>maxbytes:raise ValueError('Read size exceeds bounded scope')
  return b''.join(rawsector(lba+i) for i in range((n+2047)//2048))[:n]
 pvd=rawsector(16)
 if pvd[:7]!=b'\x01CD001\x01':raise ValueError('No ISO9660 primary volume descriptor at LBA 16')
 def field(a,b):return pvd[a:b].rstrip(b' \0').decode('ascii','replace')
 def directory(rec,prefix='',depth=0):
  if depth>8:raise ValueError('Directory depth beyond scope')
  lba=int.from_bytes(rec[2:6],'little');n=int.from_bytes(rec[10:14],'little');data=extent(lba,n,2*1024*1024);i=0;out=[]
  while i<len(data):
   ln=data[i]
   if not ln:i=((i//2048)+1)*2048;continue
   e=data[i:i+ln];i+=ln
   if len(e)<34:raise ValueError('Invalid directory entry')
   nm=e[33:33+e[32]]
   if nm in (b'\x00',b'\x01'):continue
   name=prefix+nm.decode('ascii','replace').split(';')[0]
   row={'path':name,'lba':int.from_bytes(e[2:6],'little'),'bytes':int.from_bytes(e[10:14],'little'),'directory':bool(e[25]&2),'record_time_bytes':e[18:25].hex()}
   out.append(row)
   if row['directory']:out.extend(directory(e,name+'/',depth+1))
   if len(out)>20000:raise ValueError('Too many directory entries for bounded inspection')
  return out
 entries=directory(pvd[156:190]);byname={e['path'].upper():e for e in entries}
 cnf=byname.get('SYSTEM.CNF');result={'format':'2352-byte raw CD image with ISO9660 data track','image_bytes':size,'pvd':{'system_id':field(8,40),'volume_id':field(40,72),'volume_space_size_sectors':int.from_bytes(pvd[80:84],'little'),'volume_set_id':field(190,318),'publisher_id':field(318,446),'preparer_id':field(446,574),'application_id':field(574,702),'creation_time_raw':pvd[813:830].hex(),'creation_time_ascii':pvd[813:829].decode('ascii','replace')},'iso_entries':entries}
 if cnf:
  data=extent(cnf['lba'],cnf['bytes'],65536);text=data.decode('ascii','replace');(out/'SYSTEM.CNF').write_bytes(data)
  result['system_cnf']={**cnf,'sha256':hashlib.sha256(data).hexdigest(),'text':text}
  match=re.search(r'(?im)^\s*BOOT\s*=\s*cdrom:\\?([^\r\n;]+)',text)
  if match:
   boot=match.group(1).replace('\\','/').lstrip('/').strip().upper();rec=byname.get(boot)
   result['boot_path']=boot
   serial=re.fullmatch(r'([A-Z]{4})_([0-9]{3})\.([0-9]{2})',boot)
   result['product_code_from_boot_name']=serial.group(1)+'-'+serial.group(2)+serial.group(3) if serial else None
   if rec:
    exe=extent(rec['lba'],rec['bytes']);(out/'boot.exe').write_bytes(exe)
    h={'magic':exe[:8].decode('ascii','replace'),'pc':hex(struct.unpack_from('<I',exe,0x10)[0]),'gp':hex(struct.unpack_from('<I',exe,0x14)[0]),'load_address':hex(struct.unpack_from('<I',exe,0x18)[0]),'payload_bytes':struct.unpack_from('<I',exe,0x1c)[0],'stack_address':hex(struct.unpack_from('<I',exe,0x30)[0]),'stack_offset':hex(struct.unpack_from('<I',exe,0x34)[0])} if len(exe)>=2048 else {}
    result['boot_exe']={**rec,'sha256':hashlib.sha256(exe).hexdigest(),'header':h,'ps_x_exe_magic_valid':exe[:8]==b'PS-X EXE','declared_payload_fits_file':len(exe)>=2048 and struct.unpack_from('<I',exe,0x1c)[0]+2048<=len(exe)}
 result['revision_status']='No release/revision identification is asserted from the filename, serial or timestamps alone. Content hashes identify this supplied input.'
 result['scope']='Directory metadata, SYSTEM.CNF and boot EXE header/hash only; no game execution or broad reverse engineering.'
 f.close();return result

if __name__=='__main__':
 data=inspect(sys.argv[1],sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n');print(json.dumps({k:v for k,v in data.items() if k!='iso_entries'},indent=2,ensure_ascii=False))
