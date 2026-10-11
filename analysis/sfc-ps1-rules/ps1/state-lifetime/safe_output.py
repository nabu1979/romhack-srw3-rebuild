# SPDX-License-Identifier: MIT
"""Atomic JSON output with explicit input-alias rejection, including symlinks/hardlinks."""
import json
import os
import tempfile
from pathlib import Path


def reject_input_alias(output, protected):
    output = Path(output)
    for item in protected:
        source = Path(item)
        if output.resolve() == source.resolve():
            raise ValueError('Output aliases a protected input')
        if output.exists() and source.exists() and os.path.samefile(output, source):
            raise ValueError('Output is a hardlink/alias of a protected input')


def write_json(output, value, protected):
    output = Path(output)
    reject_input_alias(output, protected)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent,
                                         prefix='.state-lifetime-', suffix='.tmp', delete=False) as f:
            temporary = Path(f.name)
            json.dump(value, f, indent=2, ensure_ascii=False)
            f.write('\n')
        reject_input_alias(output, protected)
        os.replace(temporary, output)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
