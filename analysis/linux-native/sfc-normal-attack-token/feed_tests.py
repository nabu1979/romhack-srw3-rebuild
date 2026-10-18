#!/usr/bin/env python3
# Private authored test helper; no new license grant.
# Feed an existing source resource through a pipe. No extraction/file write.
import importlib.util, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('attack_source',root/'public/sfc-normal-attack-selection-plan/verify_sources.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
where,asset=m.read_map_effect(root/'private/decoded/SRW3_UI_20261013.bin')
if where!=(232428,53889):raise SystemExit('resource identity')
raise SystemExit(subprocess.run(sys.argv[1:],input=asset).returncode)
