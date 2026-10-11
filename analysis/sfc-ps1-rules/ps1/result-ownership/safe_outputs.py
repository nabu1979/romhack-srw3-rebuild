# SPDX-License-Identifier: MIT
"""Reject output aliases before touching source or generated input artifacts."""
from pathlib import Path


def same_file_or_path(a, b):
    a, b = Path(a), Path(b)
    if a.resolve() == b.resolve():
        return True
    return a.exists() and b.exists() and a.samefile(b)


def reject_output_aliases(inputs, outputs):
    inputs, outputs = list(map(Path, inputs)), list(map(Path, outputs))
    for destination in outputs:
        for source in inputs:
            if same_file_or_path(source, destination):
                raise ValueError('Refusing output that aliases an input')
    for index, destination in enumerate(outputs):
        for other in outputs[:index]:
            if same_file_or_path(destination, other):
                raise ValueError('Refusing output files that alias each other')
