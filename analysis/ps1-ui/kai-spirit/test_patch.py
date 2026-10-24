# SPDX-License-Identifier: MIT
"""Run the bounded one-byte check with a separately owned original UI BOOT."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import patch as kai

def main():
    a = argparse.ArgumentParser()
    a.add_argument('ui_boot', type=Path)
    args = a.parse_args()
    original = args.ui_boot.read_bytes()
    path = Path(__file__).resolve().parent.parent/'opening-telop/chd-six-update/patch.py'
    spec = importlib.util.spec_from_file_location('prologue_six', path)
    pro = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pro)
    before = pro.patch_boot(original)
    after = kai.patch_boot(before)
    assert after[kai.OFFSET] == 30 and after[kai.OFFSET+1] == 1
    assert [i for i,(x,y) in enumerate(zip(before,after)) if x != y] == [kai.OFFSET]
    for wrong in (original, after, before[:100], before[:kai.OFFSET+1]+b'\x02'+before[kai.OFFSET+2:]):
        try:
            kai.patch_boot(wrong)
        except ValueError:
            pass
        else:
            raise AssertionError('Wrong input accepted')
    assert args.ui_boot.read_bytes() == original
    print('PASS: one ID byte, same level/other bytes; four wrong inputs rejected; input unchanged')

if __name__ == '__main__':
    main()
