#!/usr/bin/env python3
"""Reuse the frozen v1 normal-control harness, changing only the binary pin."""
from pathlib import Path
import hashlib
OLD=Path(__file__).resolve().parent.parent/'visual-skip-component-sampling-v1/run_trial.py'
raw=OLD.read_bytes()
if hashlib.sha256(raw).hexdigest()!='5666a8958d45e0f4fd8d25edbcff74b684e4928132b4d316455cd38b707a8782':raise ValueError('v1 harness pin')
s=raw.decode();before='f37b80513b7a2a629f0b6b6db351c09464ed5a159ef876695cda98d68d4528d5';after='127c13471e46612728e8343e1b387949a56947843b4dece3afc85fd5be1179c0'
if s.count(before)!=1:raise ValueError('binary identity anchor')
new=s.replace(before,after)
if new.replace(after,before)!=s:raise ValueError('exact harness reversal')
exec(compile(new,str(OLD),'exec'),{'__name__':'__main__','__file__':str(OLD)})
