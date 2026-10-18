# Normal attack selection: writers and MAP_EFF source contract

Private prototype research; no new license grant. Static original BOOT,
generated C and original disc reads only. No state/card payload, resource
extraction, game execution or new guest capture is included. `native_ready=false`.
This extends the frozen `sfc-normal-firstmenu-action-plan`; it does not relax
production battle rejection or convert a pending origin candidate to admission.

## Closed source facts

The first-menu attack call at 80011372 pushes 80011375 and enters 80011BA5.
Logical zero chooses 11BAC. The weapon helper call at 11BBE enters 11B31 and
pushes 11BC1. Successful weapon confirmation writes logical one and returns;
11BC1 then selects 11BCC. This is the first-menu route, not a restored fixture.

The original 89/01 handler at 80093A9C splits its parameter into source high
nibble and destination low nibble. High zero reads selected actor 8013C13C;
nonzero reads the map cell at the cursor plus signed scroll offsets. Destination
is 8013BFFC plus the low nibble. Thus 117C9's 89/01/00 sets the primary slot;
**11CD0**'s 89/01/11 sets the secondary slot from the target cursor. Derived
pilot/unit identifiers are also written. The later 82/03/01 and 82/03/02
legitimately copy the primary and secondary slots back to selected actor.
A host candidate must retain its root actor separately from this working actor.

The original 89/02 handler at 80093BC4 writes menu-derived halfword entry shifted
right by one into 8013C0AC plus its parameter. It is not a screen-row copy.
11B4B's 89/02/02 writes the provisional mount; 11BCC's 89/02/00 writes the
primary mount. FC/FD are separate special cases. Existing profile weapon/mount
qualification remains mandatory after tracking these writers.

The class-zero route is 11BD2 (85/03/03) to 11BFA, through 88/01/21 and the
119C0 cursor helper, then successful selection at 11C29. 88/02/00 and
88/03/02 precede 11C3C. Context zero at 11C4F (85/03/01) reaches 11CCD.
These branch results are a proposed restricted domain, not assumptions about
all weapons. The class dispatch table is 801223C8; flags must be qualified
before selecting this domain. 88 includes targeting/range helpers, so treating
all 88 commands as movement would reject the original attack path incorrectly.

11CD8's 81/03/01/03/00 queues effect ID 3 for the selected primary actor.
11CE1 calls 10B6C, pushing 11CE6. 10B6C resets logical zero; 10B76 executes
81/1B/00; 10B79 jumps, rather than calls, to 801C0000.

## Resource identity and original loader contract

Selector 22 in BOOT's filename table at 8011D138 points to
`\\THIRD\\MAP_EFF.BIN`. The ISO9660 path is `/THIRD/MAP_EFF.BIN;1`, extent
232428, length 53889, SHA-256
`77adaac8dac57fc89dd36d74dfbdb856a16b45acbc9f7dde3545402d281106b2`.
The verifier follows the ISO directory records, checks both-endian extent/length
fields, then hashes the in-memory resource. It never writes that resource out.
The file contains VM scripts, not merely an opaque map picture.

81/1B at 800A59E0 uses VRAM rectangle x=918, y=0, width=106, height=256:

- Mode 2 requests selector 22 through 8005865C with destination 801C0000 and
  scratch 801D0000. That function enqueues a request; its return alone does not
  prove an asset read completed successfully.
- Mode 1 calls original LoadImage at 80104D78, caching RAM contents into VRAM.
- Mode 0 calls original StoreImage at 80104DD8, restoring that VRAM rectangle
  into 801C0000. All return D002 (advance plus VM yield).
- Rectangle capacity is 54272 bytes, larger than the 53889-byte file. Do not hash
  an assumed zero padding tail or confuse capacity with authenticated length.

A future functional bridge must authenticate the actual script buffer when
entering the trampoline/resource route, check its bounds and exact call stack,
and recheck the expected command bytes as it progresses. A past successful
filename lookup, a file hash alone, or an arbitrary nonzero loader return cannot
qualify modified RAM. Full asset decoder correctness is a separate concern;
this plan does not require every unrelated renderer asset to be proved first.

## Finite effect-ID-3 call-stack route

Resource addresses below are offsets from 801C0000. For a narrow initial domain,
require the effect queue empty before the enqueue, then exactly one ordinary
record `(argument=0, actor=root, effect=3)` afterward. This is an implementation
restriction; other effect queues are legal game behavior but not qualified here.
The queue count is 8013C0E6. The queue head is 80156A68; records are eight bytes.
800A5C20 appends at head + count*8 after incrementing the count.

Logical zero enters offset 5, then 85/13/00 sees the nonzero count. The resource
backs up graphics, initializes effect dispatch and reaches 81/05 at offset 2B.
That command copies the next record into the head and selects its actor. Its
attached-unit handling can replace that actor, so the finite domain must exclude
that metadata case or prove it explicitly; observing a record's actor is not
enough. The call at 2D pushes 30 and enters viewport helper 334, returning to 30.

**81/01 at offset 30 is a special dispatcher with inline branch-table fields.**
It decrements the queue count and pushes its own script return address. When the
count becomes zero it pushes offset 2CE; otherwise it pushes 24. The new/repeated
ID-3 branch fields at 3E and 40 both target 3BB. Those inline fields are data,
not an ordinary stream of opcodes. At 3BB a call32 pushes 3C0 and enters 141A.

The ID-3 main-VM body has two 7C/00 commands, 76/00 at 142A, 69/00 at 1436,
a short wait and return at 143B. 76/00 enqueues a renderer task whose script
starts at 143C in this resource. The enqueue helper 8005F2B4 uses 32 renderer
records rooted at 80153350, not the actor metadata table. 69/00 checks bit zero
of 80153554 through 8005C550 and clears it through 8005C4E8 when satisfied.
A zero result means the wait has not advanced; do not label enqueue completion
or a single visit to 69/00 as task completion.

Returns then pop 3C0 and the special dispatcher continuation 2CE. Logical zero
selects exit 304, then 317, through the exact graphics cleanup and return at 333.
That final return must pop 11CE6. The preexisting 11375 remains below it.
The route later selects the target through 82/03/02. It does not establish that
the target branch is the particular enemy-response branch reaching 11DCB.

## Minimum remaining contracts before admission

1. Implement the already authenticated first-menu finite candidate recognizer
   with exact paired VM frames, full call/return stack, serial/generation binding,
   bounded actor/map reads, invalidation and failure tests. Its initial endpoint
   is `attack_selection_pending` at 11BA5, not an executable battle capability.
2. Close the exact 119C0 cursor/input/scroll helper edges and mount confirmation
   loops. Validate each handler's raw result and operand mutation; pinning the
   enclosing script alone does not prove these semantics.
3. Finish target validation and response-menu branches from 11D1C to the existing
   11DCB confirmation contract. Root actor, target, mount and role/status guards
   must agree; a legal selection is not automatically a supported encounter.
4. Finish the finite renderer-task script beginning at resource offset 143C and
   its reachable interpreter operations enough to establish no actor/campaign
   mutation or main-VM callback within this route. The enqueue/wait relationship
   is now known, but the entire child script is not proved here. Also validate
   the 81/05 attached-unit exclusion and queue/temporary-root nonaliasing.
5. Preserve the independent geometry/context-builder conditions from the first
   plan. Endpoint equality alone does not prove absence of transient mutation.
   Never accept an unknown callback, queue continuation, stack prefix, script
   buffer or legal unsupported menu path as an authenticated path.

Cancellation, movement, another actor selection, ordinary card begin/apply,
source mismatch and unknown routes invalidate the host candidate. They consume
no SFC RNG. Failure after an original handler has run cannot undo guest effects.
The original source and resource remain unchanged; production Host's existing
battle/restore rejection stays in place until a separately reviewed target
qualifies the full chain.

## Validation

Run `python3 -B verify_sources.py` and `python3 -B test_sources.py` from this
directory. Tests authenticate original sources, reject a changed in-memory
resource and BOOT, and compare ISO little/big-endian fields. `validation.json`
records the actual check count. Tests never execute guest instructions.
