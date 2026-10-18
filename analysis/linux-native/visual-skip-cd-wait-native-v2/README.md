# CD retry v2: preserve the existing sample deadline

This is a one-TU correction to the unproductive v1 admission gate. The ordinary
runtime's debug_server_set_cpu installs the existing cycle sampler. The v1 API
rejected any installed hook/period and therefore admitted no CD prefix in the
native trial. No sampler output was queried to find this: fixed refusal counts
isolated the guard, and the source established the unconditional installation.

The correction does not enable, disable or invoke the sampler. An active
sampler must have an initialized future next-sample point no more than one
period ahead. The exclusive prefix budget includes that point and the original
helper's target+period overflow limit. Due, uninitialized, rewound or unsafe
arithmetic states return to original processing. Disabled sampling stays off.
The next original service processes the sample in its existing order.

Every v1 device/Timer1/GPU/IRQ/observer/source/ownership guard remains. No shared
header, CPU layout, native shard or adapter changes. The synchronous fresh
snapshot recomputes the sample limit; no callback or thread switch occurs before
commit. Therefore no extra public ticket field or new observation API is needed.

O0/O2/NDEBUG/UBSan/ASan pure tests compile the full original canonical clock and
timer code. They compare original-loop vs compressed-prefix device state and
first subsequent sample callback cycle/weight/next schedule, require zero
prefix callbacks and unchanged next-sample state, and cover exact deadlines,
due/uninitialized/rewind/stale schedules and uint64 overflow. The callback is a
synthetic test fixture and records no guest state. Independent review found no
source-level blocker. ASan leak detection is disabled under the ptrace supervisor.

prepare.py requires the frozen native-v1 prepared source and writes one new
private psx_cycles.c. build_o2.py replaces that object over frozen native-v1a,
reuses461 objects and links462. Existing source/object/header/binary and old
kernel snapshot hashes are verified. Native trial evidence, including whether
any prefix applies and whether time improves, is separate from pure tests.

## Attribution correction

Earlier refusal documentation called the installer debug_server_init. Its exact
owner is debug_server_set_cpu at debug_server.c:16349–16355. The callback and
period are installed in guest_cycle_profile.c:68–75. This corrects the function
name; the source-proven admission conflict is unchanged. Frozen prior artifacts
are retained without edits.

## Native fixed-battle evidence

The new one-TU O2 binary applies 34,107 CD prefixes during one synthetic Square
run. It reaches begin1 / normal_end1 / cancel0, retains the original SFC
publications325/357 and one original commit, holds then resumes the existing
present queue, and exits0. The ordinary run has no scope and no CD applications
and reaches the same fixed results and next prompt. Each mode's full before and
completion images match its corresponding prior combined run byte for byte.
Normal and Square completion images differ only in the animated map region;
the displayed result/stat region matches.

Observed active elapsed is6.531544s versus prior combined6.537253s. These are
single host-polling observations at different moments, without child CPU timing.
Actual prefix application is proven; a wall-time improvement is not. Counts are
not CPU proportions. Audio used SDL dummy and has not been listened to. The
existing quit command reports busy/frozen while the process subsequently exits0.
See native-validation.json for exact evidence and limitations.
