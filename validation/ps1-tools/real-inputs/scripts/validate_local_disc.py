# SPDX-License-Identifier: MIT
"""Verify four local split-ZIP parts and inspect one CHD without executing the game.

Requires Python 3 and an explicitly supplied chdman executable. No downloads,
account access, software installation or sharing is performed. The output work
directory contains private game copies; only its public/ summary is shareable.
"""
import argparse,hashlib,json,re,subprocess,zipfile,zlib
from pathlib import Path
from inspect_disc_boot import inspect

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--parts',nargs=4,type=Path,required=True,metavar=('PART1','PART2','PART3','PART4'))
 ap.add_argument('--chdman',type=Path,required=True)
 ap.add_argument('--output',type=Path,required=True,help='New or empty private working directory')
 ap.add_argument('--label',default='Supplied disc',help='Non-private label for the public summary')
 a=ap.parse_args();tool=a.chdman.resolve();work=a.output.resolve()
 if work.exists() and any(work.iterdir()):ap.error('--output must be new or empty; existing data is never overwritten')
 if not tool.is_file():ap.error('--chdman is not an existing executable file')
 if not all(p.is_file() for p in a.parts):ap.error('Every --parts input must be a local file')
 work.mkdir(parents=True,exist_ok=True);pub=work/'public';pub.mkdir()
 combined=work/'combined.zip';parts=[]
 with combined.open('wb') as target:
  for n,p in enumerate(a.parts,1):
   h=hashlib.sha256();count=0
   with p.open('rb') as f:
    for b in iter(lambda:f.read(1024*1024),b''):h.update(b);target.write(b);count+=len(b)
   parts.append({'part':n,'bytes':count,'sha256':h.hexdigest()})
 chd=work/'input.chd'
 with zipfile.ZipFile(combined) as z:
  members=z.infolist()
  if len(members)!=1 or not members[0].filename.lower().endswith('.chd'):raise ValueError('Expected exactly one CHD in this supplied ZIP')
  member=members[0];crc=0;count=0
  with z.open(member) as source,chd.open('wb') as target:
   for b in iter(lambda:source.read(1024*1024),b''):crc=zlib.crc32(b,crc);count+=len(b);target.write(b)
  assert crc==member.CRC and count==member.file_size
 combined.chmod(0o444);chd.chmod(0o444)
 def run(name,*args):
  proc=subprocess.run([str(tool),*args],cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
  text=proc.stdout.decode(errors='replace');(work/(name+'.log')).write_text(text)
  if proc.returncode:raise RuntimeError(f'{name} failed with exit {proc.returncode}; see the local log')
  return text
 info=run('chd-info','info','-v','-i','input.chd')
 verify=run('chd-verify','verify','-i','input.chd')
 assert 'Raw SHA1 verification successful!' in verify and 'Overall SHA1 verification successful!' in verify
 run('chd-extract','extractcd','-i','input.chd','-o','image.cue','-ob','image.bin')
 detail=inspect(work/'image.bin',work/'boot-files');(work/'local-inspection.json').write_text(json.dumps(detail,indent=2)+'\n')
 tracks=[]
 for line in info.splitlines():
  if line.strip().startswith('TRACK:'):
   fields=dict(re.findall(r'([A-Z0-9]+):([^ ]+)',line.strip().rstrip('.')))
   tracks.append({k.lower():(int(v) if v.isdigit() else v) for k,v in fields.items()})
 def number(key):
  return int(re.search(r'^'+re.escape(key)+r':\s*([0-9,]+)',info,re.M).group(1).replace(',',''))
 boot=detail['boot_exe'];cnf=detail['system_cnf']
 record={'input_label':a.label,'parts':parts,'combined_zip_bytes':combined.stat().st_size,'combined_zip_sha256':digest(combined),'zip_member_bytes':count,'zip_crc32':f'{crc:08x}','zip_crc_pass':True,
  'chd':{'bytes':chd.stat().st_size,'sha256':digest(chd),'format_version':number('File Version'),'logical_bytes':number('Logical size'),'hunk_bytes':number('Hunk Size'),'unit_bytes':number('Unit Size'),'total_units':number('Total Units'),'sha1':re.search(r'^SHA1:\s*([0-9a-f]{40})',info,re.M).group(1),'data_sha1':re.search(r'^Data SHA1:\s*([0-9a-f]{40})',info,re.M).group(1),'raw_sha1_verify_pass':True,'overall_sha1_verify_pass':True,'track_metadata':tracks},
  'raw_image':{'bytes':(work/'image.bin').stat().st_size,'sha256':digest(work/'image.bin')},
  'boot_identification':{'product_code':detail['product_code_from_boot_name'],'iso_volume_id':detail['pvd']['volume_id'],'iso_system_id':detail['pvd']['system_id'],'boot_target':detail['boot_path'],'system_cnf_bytes':cnf['bytes'],'system_cnf_lba':cnf['lba'],'system_cnf_sha256':cnf['sha256'],'boot_exe_bytes':boot['bytes'],'boot_exe_lba':boot['lba'],'boot_exe_sha256':boot['sha256'],'boot_header':boot['header'],'boot_magic_valid':boot['ps_x_exe_magic_valid'],'declared_payload_fits_file':boot['declared_payload_fits_file']},
  'limitations':['No game execution or compatibility assessment.','No release/revision assertion from filename or timestamps alone.','Internal CRC/hash success does not establish agreement with an external known-good dump.']}
 (pub/'summary.json').write_text(json.dumps(record,indent=2)+'\n')
 (pub/'chd-info.txt').write_text(info)
 (pub/'chd-verify.txt').write_text('Raw SHA1 verification successful!\nOverall SHA1 verification successful!\n')
 print(json.dumps({'zip_crc_pass':True,'chd_verify_pass':True,'product_code':record['boot_identification']['product_code']},indent=2))

if __name__=='__main__':main()
