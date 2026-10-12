# SPDX-License-Identifier: MIT
"""Read-only bounded BOOT +1 sector / SYSTEM.CNF relocation audit. No media output."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OWN = HERE.parent
PRIVATE = OWN / 'private/media-audit'
PINS = {
 'original_disc': ('private/inputs/disc/srw3.bin', 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7'),
 'original_exe': ('private/inputs/ps1-extracted/boot.exe', 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'),
 'native_disc': ('episode-title/native-map-overlay/private/build-01/srw3.bin', 'b22afca1d2488c4bcb5d76084729f1ef28b1904b04a3233da4b723488ad61c6a'),
 'native_exe': ('episode-title/native-map-overlay/private/build-01/boot.exe', '02c0839a5ba8fdc6ff7526a8300d379c70161d5b35efd6258418b5fcf46c321d'),
 'cue': ('episode-title/native-map-overlay/private/build-01/srw3.cue', '461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0'),
 'sector_encoder': ('opening-telop/native-disc-patch/patch_disc.py', '250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b'),
 'independent_encoder': ('opening-telop/native-disc-patch/test_patch_disc.py', 'fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42'),
 'existing_trace': ('episode-title/load-boundary-capture/private/load-01/events.jsonl', 'f16bddacafa08c3746e3d59aa95d216bac4f459bca8b5af0cc13438e5fa1f891'),
}
SOURCE_BLOBS = {
 'openbios-main-main.c': 'b44fb54994d505945d7ae7a1b44b064de442107c',
 'openbios-cdrom-filesystem.c': 'd3a990db1ff2ac4be82289c087c54e1b0d4a6a6b',
 'openbios-cdrom-helpers.c': '53343c9102ed036f8b5e366f6dbfa0f11483528c',
 'openbios-cdrom-cdrom.c': '6ce570ade6548806f7b6c0f88c2781d3c30bdf61',
 'openbios-kernel-psxexe.c': '9de1a8630ef33b2d16f4d2ff949a8b1330342d44',
 'redux-cdrom.cc': '4dac7e10e910cc7014e6591d1e51a6cf3541ab76',
}

def need(ok, reason):
 if not ok: raise ValueError(reason)

def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def load(path,name):
 sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m

def positions(data, needle):
 out=[];p=0
 while (p:=data.find(needle,p))>=0: out.append(p);p+=1
 return out

def audit():
 paths={k:ROOT/p for k,(p,h) in PINS.items()}
 for p in paths.values():need(p.is_file() and p.resolve()==p,'Regular unaliased input')
 before={k:digest(p) for k,p in paths.items()}
 need(before=={k:h for k,(p,h) in PINS.items()},'Pinned input identities')
 source={name:(PRIVATE/name).read_bytes() for name in SOURCE_BLOBS}
 need({k:blob(b) for k,b in source.items()}==SOURCE_BLOBS,'Pinned exact source blobs')
 p=load(paths['sector_encoder'],'patch_disc');ref=load(paths['independent_encoder'],'media_reference')
 old=paths['original_exe'].read_bytes();native=paths['native_exe'].read_bytes()
 inventory=[];sectors={};tails=[]
 with paths['original_disc'].open('rb')as original,paths['native_disc'].open('rb')as accepted:
  entries=p.iso_entries(original,set());other=p.iso_entries(accepted,set())
  need(entries==other and len(entries)==25,'Original/native allocation identical')
  boot=entries['SLPS_025.30'];cnf=entries['SYSTEM.CNF']
  need((boot['lba'],boot['size'],cnf['lba'],cnf['size'])==(230042,1230848,230643,61),'Exact file extents')
  need(p.payload(original,230042,1230848)==old,'Original embedded EXE')
  need(p.payload(accepted,230042,1230848)==native,'Accepted embedded EXE')
  system=p.payload(original,230643,61)
  need(system==p.payload(accepted,230643,61)==(ROOT/'private/inputs/ps1-extracted/SYSTEM.CNF').read_bytes(),'Same 61-byte SYSTEM.CNF')
  need(b'STACK=801fff00\r\n' in system,'Actual BIOS stack setting')
  root=p.payload(original,22,2048);offset=0;records={}
  while root[offset]:
   r=p.record(root[offset:offset+root[offset]]);records[r['id'].decode('latin1')]=offset;offset+=root[offset]
  need(records['SLPS_025.30;1']==1104 and records['SYSTEM.CNF;1']==1164 and len(records)<40,'BIOS root record bounds')
  pvd=p.payload(original,16,2048)
  path_lbas=[int.from_bytes(pvd[a:a+4],endian)for a,endian in [(140,'little'),(144,'little'),(148,'big'),(152,'big')]]
  need(path_lbas==[18,19,20,21],'Path table ownership')
  for name,r in entries.items():
   end=r['lba']+(r['size']+2047)//2048
   need(end<=232455 or r['lba']>=232605,'Tail has no ISO allocation')
   inventory.append({'name':name,'lba':r['lba'],'end_exclusive':end,'bytes':r['size'],'directory':r['directory']})
  for lba in [22,230042,230640,230641,230642,230643,230644,232454,*range(232455,232605)]:
   s=p.read_sector(original,lba);n=p.read_sector(accepted,lba)
   need(s==n,'Audit-sector original/native equality')
   need(s[:12]==p.SYNC and s[12:15]==p.address(lba) and s[15]==2 and s[16:20]==s[20:24] and not s[18]&32,'Mode2/Form1 geometry')
   parity_ok=s==p.regenerated(s)
   if lba>=232455:
    need(not any(s[16:2072]),'Tail subheaders and user data are zero')
    tails.append({'lba':lba,'edc_ecc_valid':parity_ok})
   else:p.validate_sector(s,lba)
   if lba in [22,230042,230640,230641,230642,230643,232455,232604]:
    if lba!=232604:need(s==ref.reference_sector(lba,s[24:2072],s[18]),'Independent polynomial/matrix reference')
    sectors[str(lba)]={'raw_sha256':sha(s),'payload_sha256':sha(s[24:2072]),'submode':s[18],'edc_ecc_valid':parity_ok}
  need([x['lba']for x in tails if not x['edc_ecc_valid']]==[232604],'Tail parity exception pinned')
  need(sectors['230640']['submode']==sectors['230641']['submode']==8 and sectors['230642']['submode']==137,'Old BOOT terminal flag')
  need(sectors['230643']['submode']==137 and sectors['232455']['submode']==0,'Selected extent flags')
  need(entries['Z_SMAP.BIN']['lba']==230644,'Next file after expanded BOOT is unmodified')
 # Bounded static scan. Absence of these representations is not an all-path proof.
 direct={}
 for role,b in [('original',old),('accepted',native)]:
  hits=[]
  for lba in [230643,*range(232455,232605)]:
   for encoding,needle in [('LE32',struct.pack('<I',lba)),('BE32',struct.pack('>I',lba)),('MSF_BCD',p.address(lba))]:
    for off in positions(b,needle):hits.append({'lba':lba,'encoding':encoding,'offset':off})
  constructions=[]
  words=struct.unpack('<'+'I'*((len(b)-2048)//4),b[2048:])
  for i,w in enumerate(words):
   if w>>26!=15:continue
   reg=w>>16&31
   for j in range(i+1,min(i+17,len(words))):
    q=words[j];op=q>>26
    if op in (8,9,13) and (q>>21&31)==reg:
     imm=q&65535;v=((w&65535)<<16)+(imm if op==13 or imm<32768 else imm-65536)
     if v==230643 or 232455<=v<232605:constructions.append({'lui_address':0x80010000+4*i,'consumer_address':0x80010000+4*j,'value':v})
  direct[role]={'packed_references':hits,'nearby_lui_immediate_candidates':constructions,'SYSTEM_CNF_string_occurrences':len(positions(b,b'SYSTEM.CNF'))}
  need(not any(h['lba'] in (230643,232455) or h['offset']%4==0 for h in hits) and not constructions and not direct[role]['SYSTEM_CNF_string_occurrences'],'No recognized fixed reference to displaced/selected extent; other hits are unaligned')
  direct[role]['other_tail_unaligned_hits_are_not_owner_proof']=True
 # Preserve the known SDK ISO name->record->LBA path, plus both original read APIs.
 spans=[]
 for lo,hi in [(0x800ffbdc,0x800ffe78),(0x80100200,0x8010049c),(0x8010049c,0x80100640),(0x80100c10,0x80100eb0)]:
  a=lo-0x8000f800;b=hi-0x8000f800
  need(old[a:b]==native[a:b],'SDK direct/ISO read span unchanged')
  spans.append({'begin':lo,'end_exclusive':hi,'sha256':sha(old[a:b])})
 events=[json.loads(l)for l in paths['existing_trace'].read_text().splitlines()]
 commits=[e['state']['sync_sector_cursor']for e in events if e['kind']=='sector_committed']
 need(len(commits)==213 and all(l!=230643 and not 232455<=l<232605 for l in commits),'Prior bounded title-window reads do not access relocated areas')
 boots=[e for e in events if e['kind']=='native_exe_verified'];need(len(boots)==1 and boots[0]['sp']==0x801fff00,'Observed original-entry SP confirms CNF')
 # Only declared ISO fields may change in the root sector.
 fields=[('BOOT size',1114,8,p.number(1230848,4) if hasattr(p,'number') else (1230848).to_bytes(4,'little')+(1230848).to_bytes(4,'big'),(1232896).to_bytes(4,'little')+(1232896).to_bytes(4,'big')),
         ('SYSTEM LBA',1166,8,(230643).to_bytes(4,'little')+(230643).to_bytes(4,'big'),(232455).to_bytes(4,'little')+(232455).to_bytes(4,'big'))]
 root_diffs=[]
 for label,off,size,was,new in fields:
  need(root[off:off+size]==was,'Pinned both-endian root field')
  root_diffs.extend(24+off+i for i,(a,b)in enumerate(zip(was,new))if a!=b)
 need({k:digest(v)for k,v in paths.items()}==before,'Protected source identities unchanged')
 return {'schema':'srw3-native-index-cache-media-audit-v1',
  'verdict':'STRUCTURALLY_SUPPORTED_FOR_BOUNDED_NATIVE_TRIAL; general direct-LBA owner exclusion and runtime success are not proven',
  'bounded_relocation_supported':True,'support_scope':'Private first-scene native experiment with unexpected-sector owner watch; not all-scene or real-hardware approval',
  'input_sha256':before,'selected_system_cnf_lba':232455,'system_cnf_bytes':61,'system_cnf_sha256':sha(system),
  'inventory':inventory,'root_record_count':len(records),'root_record_data_offsets':{'BOOT':1104,'SYSTEM.CNF':1164},
  'path_table_lbas':path_lbas,'root_lba':22,'pvd_volume_sectors':246255,'data_track_end_exclusive':232605,'audio_index01':232755,
  'selected_sector_and_boundaries':sectors,'tail':{'range':[232455,232605],'zero_payload_sectors':150,'zero_subheaders_sectors':150,'valid_form1_edc_ecc_sectors':149,'invalid_existing_edc_ecc_lbas':[232604],'invalid_last_sector_must_remain_unchanged':True},
  'layout':{'BOOT_lba_unchanged':230042,'old_file_bytes':1230848,'new_file_bytes':1232896,'old_file_sectors':601,'new_file_sectors':602,'new_end_exclusive':230644,'additional_payload_bytes':2048,'new_text_size':0x12c800,'new_entry_pc':0x8013c000},
  'confined_raw_diff_contract':{
   'root22_payload_offsets_exact':sorted(root_diffs),'root22_edc_ecc_range':[2072,2352],
   'old_last_boot230642':{'payload_must_be_identical':True,'submode_offsets':[18,22],'submode_before':137,'submode_after':8,'edc_ecc_range':[2072,2352]},
   'new_last_boot230643':{'subheader_unchanged':True,'submode':137,'new_carrier_payload_range':[24,2072],'edc_ecc_range':[2072,2352]},
   'new_SYSTEM232455':{'submode_offsets':[18,22],'submode_before':0,'submode_after':137,'copy_unchanged_SYSTEM_payload_range':[24,85],'zero_padding_range':[85,2072],'edc_ecc_range':[2072,2352]},
   'BOOT230042_header_fields':{'entry_word_raw_range':[40,44],'text_size_word_raw_range':[52,56],'edc_ecc_range':[2072,2352]},
   'other_BOOT_instruction_patches':'Require separate exact instruction/byte allowlist; this audit does not authorize arbitrary BOOT rewriting',
   'all_other_sector_bytes_identical_to_accepted_base':True,'all_sector_sync_and_address_mode_bytes_0_16_identical':True,
   'CUE_PVD_path_tables_directories_other_than_two_root_fields_other_file_lbas_unchanged':True},
  'direct_read_evidence':{'exe_scans':direct,'unchanged_sdk_spans':spans,'existing_title_window_sector_commits':213,'existing_title_window_tail_or_old_SYSTEM_reads':0,'scan_is_not_complete_control_flow_or_all_scene_proof':True},
  'pinned_source':{'redux_commit':'9272f4405b38affe1cf0a866691f43e628cb4a99','nugget_gitlink_commit':'7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30','git_blobs':SOURCE_BLOBS,
   'main_url':'https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/main/main.c',
   'filesystem_url':'https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/cdrom/filesystem.c',
   'cdrom_url':'https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/cdrom.cc#L196-L264',
   'SYSTEM_discovery':'Open by name in root; cached ISO LBA/size controls reads; no fixed SYSTEM LBA; unchanged one-sector root fits the bounded parser',
   'sector_addressing':'cdromBlockReading converts arbitrary LBA+150 to BCD MSF before retries; 232455 is representable',
   'read_termination':'BIOS reads explicit sector counts; pinned Redux data path does not terminate on EOR/EOF. Move terminal flags to preserve existing XA file convention anyway.',
   'BOOT_loading':'loadExe reads 2048-byte header, then text_size bytes from file offset2048 and flushes instruction cache',
   'incoming_stack':'main overrides EXE stack with CNF STACK=801FFF00; old trace confirms801FFF00; bootstrap must preserve incoming SP rather than assume801FFFF0'},
  'remaining_runtime_gates':['Read moved SYSTEM via natural boot and verify unchanged61 bytes','Observe actual602-sector BOOT image and appended carrier/copy/FlushCache/startup','Abort any unexpected read/use of selected tail sector after BIOS SYSTEM read, or old SYSTEM read after it is new BOOT tail','Byte-audit built media against confined contract; independently validate all changed raw sectors'],
  'validation':{'protected_sources_unchanged':True,'media_outputs':0,'emulator_launches':0,'installed_tools':0,'new_game_ram_writes':0,'retail_bios_or_hardware_compatibility_proven':False,'all_scene_direct_LBA_owners_excluded':False}}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 out=a.output.absolute();need(out.resolve()==out and not os.path.lexists(out),'Fresh unaliased output')
 need(out==HERE/'media-evidence.json' or out.is_relative_to(PRIVATE),'Owned output only')
 result=audit()
 with out.open('x')as f:json.dump(result,f,indent=2,ensure_ascii=False);f.write('\n')
 print('PASS: bounded read-only media audit; runtime and complete owner proof remain separate')
