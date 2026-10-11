#!/usr/bin/env python3
"""Generate an original two-track PS1-formatted test disc; no game, SDK or BIOS data."""
import os, shutil, struct, wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'fixture'
S=D/'source'
S.mkdir(parents=True,exist_ok=True)
shutil.copyfile(ROOT.parent/'fixtures/cpu-delay.exe',S/'TEST.EXE')
(S/'SYSTEM.CNF').write_bytes(b'BOOT = cdrom:\\TEST.EXE;1\r\nTCB = 4\r\nEVENT = 10\r\nSTACK = 801FFFF0\r\n')
(S/'PAYLOAD.BIN').write_bytes(bytes((i*73+19)&255 for i in range(8193)))
(S/'EMPTY.DAT').write_bytes(b'')
with wave.open(str(S/'TONE.WAV'),'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
    w.writeframes(b''.join(struct.pack('<hh', (1200 if (i//50)%2 else -1200), (600 if (i//75)%2 else -600)) for i in range(44100)))
for p in S.iterdir(): os.utime(p,(946684800,946684800))
(D/'fixture.xml').write_text('''<?xml version="1.0" encoding="UTF-8"?>
<iso_project image_name="original.bin" cue_sheet="original.cue">
 <track type="data">
  <identifiers system="PLAYSTATION" application="PLAYSTATION" volume="ORIGINAL_TEST" volume_set="ORIGINAL_TEST" publisher="SELF_AUTHORED" data_preparer="PS1_VALIDATION" creation_date="2000010100000000+00"/>
  <default_attributes gmt_offs="0" xa_attrib="255" xa_perm="1365" xa_gid="0" xa_uid="0"/>
  <directory_tree>
   <file name="SYSTEM.CNF" source="source/SYSTEM.CNF" type="data" date="20000101000000"/>
   <file name="TEST.EXE" source="source/TEST.EXE" type="data" date="20000101000000"/>
   <dir name="DATA" date="20000101000000">
    <file name="PAYLOAD.BIN" source="source/PAYLOAD.BIN" type="data" date="20000101000000"/>
    <file name="EMPTY.DAT" source="source/EMPTY.DAT" type="data" date="20000101000000"/>
   </dir>
   <dummy sectors="16"/>
  </directory_tree>
 </track>
 <track type="audio" source="source/TONE.WAV"><pregap duration="00:02:00"/></track>
</iso_project>
''')
print(D/'fixture.xml')
