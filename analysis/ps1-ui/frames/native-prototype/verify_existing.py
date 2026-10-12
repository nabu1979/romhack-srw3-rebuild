#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only reconstruction with final builder plus actual-data fail controls."""
import argparse,copy,json
from pathlib import Path
import build_native as b
import analyze_native as a

def verify():
 recipe=b.ROOT/'frames/repack-assessment/public/relocation_recipe.json';b.need(b.digest(recipe)==b.RECIPE_SHA,'Recipe identity');r=json.loads(recipe.read_text())
 old=(b.ROOT/'private/inputs/ps1-extracted/boot.exe').read_bytes();pool=(b.ROOT/'frames/repack-assessment/private/candidate-normal/asset_pool_candidate.bin').read_bytes();expected=(b.PRIVATE/'build-01/boot.exe').read_bytes()
 new,allowed,count=b.apply_recipe(old,pool,r);b.need(new==expected,'Final builder output differs');checks=[]
 def rejected(name,call):
  try:call()
  except (ValueError,KeyError):checks.append(name);return
  raise ValueError('Negative control did not fail: '+name)
 altered=bytearray(old);altered[0]^=1;rejected('input_hash_one_byte',lambda:b.apply_recipe(altered,pool,r))
 altered=bytearray(pool);altered[0]^=1;rejected('pool_hash_one_byte',lambda:b.apply_recipe(old,altered,r))
 altered=copy.deepcopy(r);altered['map_table']['all_71_old_new_resolutions'][0]['expected_old_word']='0x1';rejected('table_old_word',lambda:b.apply_recipe(old,pool,altered))
 altered=copy.deepcopy(r);altered['font_code_word_updates'][0]['new_word']=altered['font_code_word_updates'][0]['expected_old_word'];rejected('signed_lui_carry_omitted',lambda:b.apply_recipe(old,pool,altered))
 altered=bytearray(new);altered[0]^=1;rejected('output_outside_owner_one_byte',lambda:b.check_owned(old,altered,allowed))
 native=b.PRIVATE/'native-01';base=b.ROOT/'frames/runtime-prototype/private/baseline-02';stem='capture-008880';screen=(native/(stem+'.pixels')).read_bytes();baseline=(base/(stem+'.pixels')).read_bytes();palette=(base/(stem+'.palette')).read_bytes();active={0:True,1:True}
 atlas=(native/'candidate_atlas.bin').read_bytes();tilemap=(native/'candidate_map.bin').read_bytes();border=a.border_pixels(atlas,tilemap);x,y,c=border[-1];bad=bytearray(screen);bad[((y+152)*320+x)*2]^=1;rejected('last_lower_border_pixel',lambda:a.check_border(bad,border,152))
 bad=bytearray(screen);bad[(164*320+8)*2]^=1;rejected('face_pixel',lambda:a.check_face_outside(baseline,bad,active))
 bad=bytearray(screen);bad[0]^=1;rejected('outside_pixel',lambda:a.check_face_outside(baseline,bad,active))
 bad=bytearray(screen);bad[(20*320+64)*2:(20*320+64)*2+2]=palette[0x1200+3*32+2:0x1200+3*32+4]
 # Guarantee a disagreement at a visible original font-color pixel without bundling its value.
 import struct
 colors={v&32767 for v in struct.unpack_from('<16H',palette,0x1200+3*32)[1:] if v&32767};found=False
 for yy in range(16,64):
  for xx in range(56,312):
   i=(yy*320+xx)*2
   if struct.unpack_from('<H',baseline,i)[0]&32767 in colors:
    bad=bytearray(screen);bad[i]^=1;found=True;break
  if found:break
 b.need(found,'Font-color negative-control location');rejected('font_color_pixel',lambda:a.check_text_colors(baseline,bad,palette,active))
 return {'reconstructed_exe_sha256':b.sha(new),'reconstructed_exe_bytes':len(new),'changed_bytes':count,'matches_already_executed_native_exe':True,'actual_data_negative_controls_rejected':checks,'emulator_launches':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();r=verify()
 with args.output.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
 print('PASS: final-source reconstruction and actual-data fail controls')
