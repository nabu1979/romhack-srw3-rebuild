"""Bounded byte-candidate construction, NOT recovered guest tape semantics.

New private-authored recovery v1; no new license grant. This module authenticates
sources and applies a finite explicit byte-edit list. It cannot establish that
an edit preserves VM/task/audio/result semantics. No production tape plan,
historical hash override, runtime header emitter, or automatic admission exists.
"""
from dataclasses import dataclass
from hashlib import sha256
import re

SCHEMA = "srw-semantic-byte-candidate-recovery-v1"
ADDRESSES = (0x801606DA, 0x801636DA)
CAPACITIES = (280, 322)
_SHA = re.compile(r"[0-9a-f]{64}\Z")
# Whole-image identities and palette extents are explicitly recorded in the
# pinned palette-delay-review.md and palette-v1/prepare_runtime.py. Main hashes
# are corroborated by the current read-only original-image reconstruction.
ASSET_SPECS = {
    154: (2474, "8a011d725dac5a47be74b9f4803f0b0ec6c68a89a9415a4107c400e6cbeec2c3",
          0x43B, 0x459, "893f33c9d08a91ef445107ca5be1b578a4f8ca88ccd9aebb3ef0c151f05a4b25"),
    57: (3127, "0988d18067611ebb6cd6147091b558dac285511e8c8c3158a837ae6be511d546",
         0x914, 0x940, "48bf3b463ff1180414407f905f4a8e6bfe03ef4f08bff0c4ac3acc1b685ecfde"),
}


def require(value, message):
    if not value:
        raise ValueError(message)


@dataclass(frozen=True)
class Source:
    content: bytes
    expected_sha256: str
    expected_size: int
    span_offset: int
    expected_span_sha256: str


@dataclass(frozen=True)
class Edit:
    offset: int
    expected: bytes
    replacement: bytes


@dataclass(frozen=True)
class SpanPlan:
    address: int
    capacity: int
    edits: tuple


@dataclass(frozen=True)
class Candidate:
    originals: tuple
    replacements: tuple
    source_sha256: tuple
    candidate_sha256: tuple
    changed_offsets: tuple
    schema: str = SCHEMA

    @property
    def runtime_qualified(self):
        # Deliberately cannot be set true by a plan, manifest, or caller string.
        return False


def compile_candidate(sources: tuple, plans: tuple) -> Candidate:
    """Authenticate BOTH complete sources before making any candidate edits.

    Digests must come from independent, reviewed source evidence; recomputing a
    hash from an arbitrary caller file supplies no semantic provenance. Edits
    must be ordered, disjoint, length-preserving, byte-exact, and in the two
    fixed capacities. Unmentioned bytes, including all tails, stay unchanged.
    This function returns data only and performs no filesystem or guest writes.
    """
    require(type(sources) is tuple and type(plans) is tuple, "immutable input tuples")
    require(len(sources) == len(plans) == 2, "exactly two spans required")
    originals, source_hashes = [], []
    for i, (source, plan) in enumerate(zip(sources, plans)):
        require(type(source) is Source and type(plan) is SpanPlan, "typed source and plan")
        require(type(source.content) is bytes, "immutable source bytes")
        require(type(source.expected_size) is int and source.expected_size > 0,
                "positive source size")
        require(type(source.span_offset) is int and source.span_offset >= 0,
                "nonnegative span offset")
        require(type(source.expected_sha256) is str and _SHA.fullmatch(source.expected_sha256),
                "exact lowercase source SHA-256 required")
        require(type(source.expected_span_sha256) is str and _SHA.fullmatch(source.expected_span_sha256),
                "exact lowercase span SHA-256 required")
        require(type(plan.address) is int and type(plan.capacity) is int and
                (plan.address, plan.capacity) == (ADDRESSES[i], CAPACITIES[i]),
                "fixed source-backed span shape")
        require(type(plan.edits) is tuple and len(plan.edits) <= CAPACITIES[i],
                "finite immutable edit list")
        digest = sha256(source.content).hexdigest()
        require(len(source.content) == source.expected_size and digest == source.expected_sha256,
                "whole source identity mismatch")
        require(source.span_offset <= len(source.content) - plan.capacity, "span outside source")
        original = source.content[source.span_offset:source.span_offset + plan.capacity]
        require(sha256(original).hexdigest() == source.expected_span_sha256, "span identity mismatch")
        originals.append(original)
        source_hashes.append(digest)
    # Validate the complete edit plan before constructing either replacement.
    for original, plan in zip(originals, plans):
        end = 0
        for edit in plan.edits:
            require(type(edit) is Edit and type(edit.offset) is int, "typed exact edit")
            require(type(edit.expected) is bytes and type(edit.replacement) is bytes,
                    "immutable edit bytes")
            require(0 < len(edit.expected) == len(edit.replacement), "nonempty size-preserving edit")
            require(edit.offset >= end and edit.offset <= plan.capacity - len(edit.expected),
                    "overlap, unordered, or out-of-bounds edit")
            end = edit.offset + len(edit.expected)
            require(original[edit.offset:end] == edit.expected, "edit source mismatch")
            require(edit.expected != edit.replacement, "no-op edit is not a mutation")
    replacements, changed = [], []
    for original, plan in zip(originals, plans):
        out = bytearray(original)
        for edit in plan.edits:
            out[edit.offset:edit.offset + len(edit.expected)] = edit.replacement
        replacements.append(bytes(out))
        changed.append(tuple(i for i, (a, b) in enumerate(zip(original, out)) if a != b))
    return Candidate(tuple(originals), tuple(replacements), tuple(source_hashes),
                     tuple(sha256(b).hexdigest() for b in replacements), tuple(changed))


def require_runtime_tape(_candidate):
    """Always reject: semantic tape/finite-task source specification is missing."""
    raise ValueError("no recovered semantic tape plan; candidate cannot qualify runtime admission")


@dataclass(frozen=True)
class PaletteFragment:
    asset_id: int
    source_sha256: str
    original_body: bytes
    fragment: bytes
    original_passes: int
    fragment_passes: int
    retimed: bool

    @property
    def runtime_qualified(self):
        return False


def _palette_body(body: bytes, first: bool, four_pass: bool) -> bytes:
    """Pure local transform; whole-asset authentication belongs to its wrapper."""
    require(type(body) is bytes and type(first) is bool and type(four_pass) is bool,
            "immutable body and explicit boolean options")
    pairs, count = (2, 16) if first else (4, 8)
    loop_delay = 24 if first else 38
    f8 = loop_delay + 1
    require(len(body) == (30 if first else 44), "exact palette body extent")
    require(body[0] == 0xE0 and body[7:9] == b"\xec\x02", "original E0/opening delay")
    require(all(body[9+7*i] == 0xE1 for i in range(pairs)), "original finite E1 sequence")
    require(body[loop_delay-1:loop_delay+1] == b"\xec\x01", "original loop delay")
    require(body[f8] == 0xF8 and body[f8+1] == count and body[-1] == 0xFF,
            "original counted loop and retirement")
    require(f8 + 2 + int.from_bytes(body[f8+2:f8+4], "little", signed=True) == 9,
            "exact retained backward target")
    out = bytearray(body)
    if four_pass:
        out[8], out[loop_delay] = 3, 0xEC
    # This finite fragment is independently known. Its main-script placement,
    # enqueue operands, and surrounding publishers remain unrecovered.
    return bytes(out[:-1]) + b"\xf5\x9f\xff"


def palette_fragment(asset: bytes, asset_id: int, *, four_pass=False) -> PaletteFragment:
    """Recover only the evidenced palette copy, never a complete main tape.

    four_pass requires the separate live intro/task/signal31 contract before
    eventual use. Constructing the bytes does not establish those premises.
    """
    require(type(asset_id) is int and asset_id in ASSET_SPECS, "known original asset ID")
    require(type(asset) is bytes and type(four_pass) is bool, "immutable authenticated asset")
    size, digest, lo, hi, main_digest = ASSET_SPECS[asset_id]
    require(len(asset) == size and sha256(asset).hexdigest() == digest, "whole original asset identity")
    capacity = CAPACITIES[0 if asset_id == 154 else 1]
    require(sha256(asset[0x2E:0x2E+capacity]).hexdigest() == main_digest, "original main identity")
    body = asset[lo:hi]
    fragment = _palette_body(body, asset_id == 154, four_pass)
    passes = 19 if asset_id == 154 else 11
    return PaletteFragment(asset_id, digest, body, fragment, passes,
                           4 if four_pass else passes, four_pass)


if __name__ == "__main__":
    raise SystemExit("Host-only byte-candidate library. No runtime tape generator is recovered.")
