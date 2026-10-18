#!/usr/bin/env python3
"""Unmodified ordinary controls and fixed host events on the private delta."""
from pathlib import Path
import hashlib,types
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SOURCE=ROOT/'public/visual-skip-semantic-voice-v1/run_trial.py'
SOURCE_SHA='18a5dda1be0160d3a5e40721f94d160e9ce1f554d94f167d1f670e259e333f68'
BINARY_SHA='2b8673c8bdd7f164c2564fa00339f419d898019272a01a6f80ad6211618bf9a3'
if __name__=='__main__':
 if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('frozen ordinary trial identity')
 m=types.ModuleType('_palette_existing_trial');m.__file__=str(SOURCE)
 exec(compile(SOURCE.read_bytes(),str(SOURCE),'exec'),m.__dict__)
 m.BINARY_SHA=BINARY_SHA;m.main()
