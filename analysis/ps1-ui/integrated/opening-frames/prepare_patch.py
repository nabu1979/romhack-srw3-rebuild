#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Create private new-byte-only patch and a pinned standard-library applier; no extra image."""
import argparse,hashlib,json,re
from pathlib import Path
from build_integrated import ROOT,HERE,PRIVATE,need,sha,digest,load

def prepare():
 out=PRIVATE/'distribution-patch';need(not out.exists(),'Fresh patch directory');m=json.loads((PRIVATE/'build-01/build.json').read_text());source=ROOT/'private/inputs/disc/srw3.bin';target=PRIVATE/'build-01/srw3.bin';need(digest(source)==m['input_sha256']['original_disc'] and digest(target)==m['disc_verification']['output_sha256'],'Images identity')
 oldhelper=ROOT/'opening-telop/native-disc-patch/distribution-patch/apply_patch.py';helper=load(oldhelper,'old_distribution_reader');spans=[]
 with source.open('rb') as f,target.open('rb') as g:
  for lba in m['disc_verification']['changed_sectors']:
   f.seek(lba*2352);g.seek(lba*2352);old=f.read(2352);new=g.read(2352);start=None
   for i in range(2353):
    different=i<2352 and old[i]!=new[i]
    if different and start is None:start=i
    if not different and start is not None:spans.append({'offset':lba*2352+start,'new_hex':new[start:i].hex()});start=None
 count=sum(len(x['new_hex'])//2 for x in spans)
 doc={'schema':'srw3-integrated-opening-frames-byte-patch-v1','source':{'sha256':helper.SOURCE_HASH,'size':helper.IMAGE_SIZE},'target':{'sha256':m['disc_verification']['output_sha256'],'size':helper.IMAGE_SIZE},'cue':helper.CUE_SPEC,'spans':spans};blob=(json.dumps(doc,indent=2,sort_keys=True)+'\n').encode();out.mkdir();(out/'integrated-byte-patch.json').write_bytes(blob)
 s=oldhelper.read_text().replace('native-telop','integrated-opening-frames').replace(helper.TARGET_HASH,doc['target']['sha256']).replace(helper.PATCH_HASH,sha(blob));s=re.sub(r'^CHANGED_LBAS = .*$', 'CHANGED_LBAS = frozenset('+repr(tuple(m['disc_verification']['changed_sectors']))+')',s,flags=re.M);s=re.sub(r'^SPAN_COUNT, NEW_BYTE_COUNT = .*$',f'SPAN_COUNT, NEW_BYTE_COUNT = {len(spans)}, {count}',s,flags=re.M)
 start=s.index('def allowed_raw_offset(');end=s.index('\n\ndef validate_document',start)
 owned=repr(m['owned_exe_spans']);s=s[:start]+'''def allowed_raw_offset(offset):
    lba, local = divmod(offset, RAW)
    if lba not in CHANGED_LBAS or local < 24:
        return False
    if local >= 2072:
        return True
    if lba == 232099:
        return (lba - 232093) * DATA + local - 24 in (12918, 12920, 12922, 12924, 12926, 12928)
    file_offset = (lba - 230042) * DATA + local - 24
    return any(lo <= file_offset < hi for lo, hi in '''+owned+''')
'''+s[end:]
 need(doc['schema'] in s,'Schema transformed');(HERE/'apply_patch.py').write_text(s);a=load(HERE/'apply_patch.py','integrated_patch_applier');_,decoded=a.validate_patch_blob(blob)
 # Replay the exact decoded patch algorithm to a hash sink, no second media file.
 h=hashlib.sha256();cursor=0
 with source.open('rb') as f:
  for off,b in decoded:
   while cursor<off:
    old=f.read(min(1048576,off-cursor));need(old,'Source truncated');h.update(old);cursor+=len(old)
   old=f.read(len(b));need(all(x!=y for x,y in zip(old,b)) and len(old)==len(b),'Minimal changed-only bytes');h.update(b);cursor+=len(b)
  for old in iter(lambda:f.read(1048576),b''):h.update(old)
 need(h.hexdigest()==doc['target']['sha256'],'Hash-sink full replay');need(digest(source)==doc['source']['sha256'] and digest(target)==doc['target']['sha256'],'Image inputs unchanged')
 result={'schema':doc['schema'],'source_sha256':doc['source']['sha256'],'target_sha256':doc['target']['sha256'],'patch_sha256':sha(blob),'patch_bytes':len(blob),'span_count':len(spans),'new_byte_count':count,'changed_sector_count':len(m['disc_verification']['changed_sectors']),'source_only_new_bytes':True,'full_replay_hash_sink_exact':True,'extra_media_file_generated':False,'original_helper_sha256':digest(oldhelper),'applier_sha256':digest(HERE/'apply_patch.py')};(out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':print(json.dumps(prepare(),indent=2))
