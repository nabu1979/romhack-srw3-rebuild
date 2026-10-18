#!/usr/bin/env python3
"""Same two-endpoint host timing harness, only the isolated binary pin changes."""
from pathlib import Path
import hashlib,importlib.util
OLD=Path(__file__).resolve().parent.parent/'visual-skip-host-timing-v1/run_trial.py'
if hashlib.sha256(OLD.read_bytes()).hexdigest()!='7af11ab69b83d0c1ad18ef9f35727fb417bf4e2bb72c2e6cc14f829686120d53':raise ValueError('host timing harness identity')
s=importlib.util.spec_from_file_location('host_trial',OLD);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.BINARY_SHA='a3cda537b7ccd06b977bc9c5b2e991426185c80befdefd271d464f470658330f'
m.main()
