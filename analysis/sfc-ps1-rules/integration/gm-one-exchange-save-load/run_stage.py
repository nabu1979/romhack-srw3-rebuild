#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reuse frozen Phase67 save/card runner after the authorized one exchange.
No extra actual combat is allowed by its unchanged read-only observer.
"""
import importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=HERE.parent/'phase67-gm-postbattle-save-load/run_slice.py'
spec=importlib.util.spec_from_file_location('phase67_stage',p);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
base.require(base.sha(p)=='35e60088d884176910805276d88ab87a39f526057ff31cc3ed31fa2b73b7d228','frozen runner changed')
base.require(base.sha(HERE/'observer.lua')=='3b15ce22a38582f0cf98a4c11527be27697c06109364a656d95fff8379d69d45','frozen no-combat observer changed')
base.HERE=HERE;base.SOURCE=HERE/'run-01';base.PINS=dict(base.PINS,snapshot='c7fa1279c361e941f97c51c7dd19cbae69ac43b28ee91ed3ef32f6a63bb20541')
if __name__=='__main__':base.main()
