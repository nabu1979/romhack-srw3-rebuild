# SPDX-License-Identifier: MIT
"""Pure, caller-supplied scalar model of the bounded SFC reset RNG setup.

No ROM data, SRAM reader, CPU execution, game integration, or seed defaults.
This model describes the reviewed hardware-reset path only.
"""
from dataclasses import dataclass


def _word(value, label):
    if type(value) is not int or not 0 <= value <= 0xFFFF:
        raise ValueError(f"{label} must be an explicit unsigned 16-bit integer")
    return value


def _tables(tables):
    if not isinstance(tables, (tuple, list)) or len(tables) != 3:
        raise ValueError("three explicit tables are required")
    result = []
    for ti, table in enumerate(tables):
        if not isinstance(table, (tuple, list)) or len(table) != 64:
            raise ValueError("each table must contain exactly 64 words")
        result.append(tuple(_word(v, f"table {ti} word {i}")
                            for i, v in enumerate(table)))
    return tuple(result)


def adc16(left, right, carry):
    """Binary ADC, preserving its carry-out for the next ADC."""
    _word(left, "left")
    _word(right, "right")
    if type(carry) is not int or carry not in (0, 1):
        raise ValueError("carry must be explicitly 0 or 1")
    total = left + right + carry
    return total & 0xFFFF, int(total > 0xFFFF)


def prepare_words(*, seed_word, tables, entry_carry):
    """Return 64 words; only row zero uses the caller's entry carry.

    The reset caller supplies carry=1. Other hypothetical callers are not
    established. The same seed word is reloaded on every row; it is not the
    previous row's result. Each row's three ADC operations chain carry.
    """
    _word(seed_word, "seed_word")
    source = _tables(tables)
    if type(entry_carry) is not int or entry_carry not in (0, 1):
        raise ValueError("entry_carry must be explicitly 0 or 1")
    words = []
    for row in range(64):
        value, carry = seed_word, (entry_carry if row == 0 else 0)
        for table in source:
            value, carry = adc16(value, table[row], carry)
        words.append(value)
    return tuple(words)


@dataclass(frozen=True)
class ResetSeedResult:
    words_before_warmup: tuple
    ring_after_warmup: tuple
    byte_pointer: int
    seed_word_after_warmup: int
    warmup_draws: int


def initialize_reset(*, seed_word, tables):
    """Model reset-path setup, given the actual external seed and three tables.

    Precondition supplied by the reviewed reset path: decimal=0, 16-bit data
    and indices, zero direct page and zero high byte of the pointer word.
    The result contains values only; it never persists the output seed.
    """
    prepared = prepare_words(seed_word=seed_word, tables=tables, entry_carry=1)
    pointer = (prepared[-1] & 0x7E) // 2
    ring = list(prepared)
    last = 0
    for _ in range(256):
        last = ring[(pointer - 55) % 64] ^ ring[(pointer - 24) % 64]
        ring[pointer] = last
        pointer = (pointer + 1) % 64
    return ResetSeedResult(prepared, tuple(ring), pointer * 2, last, 256)
