# Publication preparation

This copy preserves measured values and failure results. Local workspace, Ghidra,
and JDK absolute prefixes in logs/command records are replaced by
`${VALIDATION_ROOT}`, `${WORKSPACE_ROOT}`, `${GHIDRA_HOME}`, and `${JAVA_HOME}`. Drive file IDs are omitted.
No game/BIOS/tool binaries, authentication data, or private download URLs are included.
The public OpenBIOS filename/version/hash remain to identify the tool used.
Carriage-return progress lines are normalized to LF in the publication copy.

`run_probe.py` and `run_headless.py` now require GHIDRA_HOME and JAVA_HOME instead
of defaulting to the original machine's paths. These portability edits do not
alter test input or assertion semantics. Historical run records describe the
original measurements, not a new run on the publishing machine. The generated
GDB command file is omitted; run_gdb_probe.py regenerates it for the current path.

Full original logs remain in the private working directory. This package's
SHA256SUMS applies to this publication copy, not to the original evidence archive.
