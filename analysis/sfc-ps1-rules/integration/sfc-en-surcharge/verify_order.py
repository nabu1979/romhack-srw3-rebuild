"""Read-only finite SFC resource caller gates; no execution or game-wide scan."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json

EXPECTED_SHA = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
EXPECTED_SIZE = 1572864
DECODER_SHA256 = '587c4c2fa4310bbad04e0956ae88abc2b5465bacb74c77a656e7f508627594df'
# Each range has an independently established entry width. Control-flow joins
# are split so the linear decoder does not propagate status from the wrong arm.
SPANS = {
    'main_vm_short_dispatch': (0x2FC, 0x35C, True, True),
    'main_vm_long_dispatch': (0x35C, 0x396, True, True),
    'handler_continuation': (0x400, 0x40B, False, False),
    'resource_subcommand_dispatch': (0x150F1, 0x150FA, False, False),
    'normal_prepare': (0x1510C, 0x151B2, False, False),
    'surcharge': (0x1553C, 0x1557F, False, False),
}
GATES = {
    0x2FC: 'SEP #$30', 0x2FE: 'LDA $94', 0x300: 'BEQ $00831D',
    0x31A: 'JML [$0000]', 0x325: 'LDA ($92),Y', 0x327: 'STA $94',
    0x331: 'ASL A', 0x332: 'ASL A', 0x334: 'LDA $DE33,X',
    0x339: 'LDA $DE35,X', 0x345: 'LDA ($92),Y', 0x347: 'STA $0095,Y',
    0x34B: 'DEC $03', 0x34D: 'BNE $008345', 0x356: 'ADC $92',
    0x358: 'STA $92', 0x35E: 'LDA [$B5],Y', 0x37E: 'LDA [$B5],Y',
    0x380: 'STA $0095,Y', 0x38F: 'ADC $B5', 0x391: 'STA $B5',
    0x400: 'PHK', 0x401: 'PLB', 0x402: 'SEP #$30',
    0x404: 'STZ $94', 0x406: 'STZ $95', 0x408: 'JMP $82FC',
    0x150F1: 'SEP #$30', 0x150F3: 'LDA $96', 0x150F5: 'ASL A',
    0x150F6: 'TAX', 0x150F7: 'JMP ($D0FA,X)',
    0x1510C: 'REP #$30', 0x1510E: 'STZ $0E84', 0x15111: 'STZ $0E86',
    0x15114: 'STZ $0E90', 0x15120: 'STZ $0E98',
    0x15134: 'JSL $009C66', 0x1514E: 'LDA $0EDC',
    0x15151: 'AND #$00FF', 0x15154: 'TSB $0E98',
    0x15157: 'JSR $D666', 0x1515A: 'JSR $DA6C',
    0x1515D: 'LDA $0E84', 0x15160: 'BIT #$0300',
    0x15163: 'BNE $02D1AF', 0x15165: 'AND #$0C00',
    0x15168: 'BEQ $02D16F', 0x1516A: 'CMP #$0C00',
    0x1516D: 'BNE $02D1AF', 0x15180: 'JSL $009C66',
    0x1519A: 'LDA $0EDC', 0x1519D: 'AND #$00FF',
    0x151A0: 'TSB $0E99', 0x151A3: 'LDA $0EDA',
    0x151A6: 'AND #$00C0', 0x151A9: 'STA $0E86',
    0x151AC: 'JSR $DBE2', 0x151AF: 'JML [$83A5]',
    0x1553C: 'SEP #$30', 0x15541: 'AND #$20',
    0x15543: 'BEQ $02D552', 0x15549: 'ADC #$14',
    0x1554F: 'STA $0E99', 0x15555: 'AND #$8F',
    0x15557: 'BEQ $02D568', 0x15559: 'STZ $0E90',
    0x1555C: 'STZ $0E91', 0x1555F: 'STZ $0E86',
    0x15562: 'STZ $0E87', 0x15565: 'JML [$83A5]',
    0x1556B: 'AND #$20', 0x1556D: 'BEQ $02D57C',
    0x15573: 'ADC #$14', 0x15579: 'STA $0E98',
    0x1557C: 'JML [$83A5]',
}

def check(ok, message):
    if not ok: raise ValueError(message)

def digest(data): return hashlib.sha256(data).hexdigest()

def uint16(value):
    check(type(value) is int and 0 <= value <= 65535, 'uint16 required')
    return value

def counter_prepare_enabled(flags84_word):
    flags = uint16(flags84_word)
    return not (flags & 0x0300) and (flags & 0x0C00) in (0, 0x0C00)

def inspect(repo, rom):
    before = rom.read_bytes()
    check(len(before) == EXPECTED_SIZE and digest(before) == EXPECTED_SHA, 'Exact immutable SFC source required')
    path = repo / 'analysis/sfc-ps1-rules/sfc/disasm65816.py'
    check(digest(path.read_bytes()) == DECODER_SHA256, 'Pinned decoder source differs')
    spec = importlib.util.spec_from_file_location('finite65816', path)
    decoder = importlib.util.module_from_spec(spec); spec.loader.exec_module(decoder)
    decoded, spans = {}, {}
    for name, (a, z, m8, x8) in SPANS.items():
        for line in decoder.decode(before, a, z, m8=m8, x8=x8):
            decoded[int(line[:6], 16)] = line[28:].strip()
        spans[name] = {'file_start': hex(a), 'file_end_exclusive': hex(z),
                       'sha256': digest(before[a:z]), 'entry_m8': m8, 'entry_x8': x8}
    for a, wanted in GATES.items():
        check(decoded.get(a) == wanted, f'Instruction gate differs at {a:06x}: {decoded.get(a)}')
    # Specific caller metadata only, not enumeration of the command table.
    entry = 0x5E33 + 4 * 0x40
    check(int.from_bytes(before[entry:entry + 3], 'little') == 0x02D0F1, 'Command40 target differs')
    check(before[entry + 3] == 1, 'Command40 parameter count differs')
    check(int.from_bytes(before[0x3A5:0x3A8], 'little') == 0x008400, 'Continuation vector differs')
    targets = {}
    for index, expected in ((0, 0xD10C), (1, 0xD1B2), (7, 0xD53C)):
        at = 0x150FA + index * 2
        check(int.from_bytes(before[at:at + 2], 'little') == expected, 'Resource subcommand pointer differs')
        targets[str(index)] = hex(0x020000 | expected)
    for name, a, z in (('command40_entry', entry, entry + 4),
                       ('continuation_vector', 0x3A5, 0x3A8),
                       ('resource_subcommand_table', 0x150FA, 0x1510C)):
        spans[name] = {'file_start': hex(a), 'file_end_exclusive': hex(z), 'sha256': digest(before[a:z])}
    check(digest(rom.read_bytes()) == EXPECTED_SHA, 'Original changed during read-only inspection')
    return {
      'source': {'sha256': EXPECTED_SHA, 'bytes': EXPECTED_SIZE, 'unchanged': True},
      'decoder_source_sha256': DECODER_SHA256,
      'instruction_gate_count': len(GATES), 'code_and_metadata_spans': spans,
      'resource_vm_command': {'opcode': '0x40', 'parameter_count': 1, 'dispatch': '0x02d0f1', 'subhandlers': targets},
      'normal_prepare_order': ['clear both result flag words and cost pair', 'primary selected-weapon load and TSB',
                               'JSR 02D666', 'JSR 02DA6C', 'counter preparation gate',
                               'if enabled: counter selected-weapon load and TSB',
                               'if enabled: overwrite E86/E87 with EDA&00C0',
                               'if enabled: JSR 02DBE2', 'tail to shared script continuation'],
      'counter_prepare_condition': '(E84_word & 0x0300)==0 and (E84_word & 0x0c00) in {0,0x0c00}',
      'conditional_complete_entry_model': {
          'preconditions': ['Complete synchronous subcommands', 'Selected side base cost is 5',
                            'No intervening cost writer or VM reentry',
                            'The selected side surcharge bit20 and its applicable branch gate are satisfied'],
          'sub7_before_sub0': {'cost': 5, 'reason': 'Sub0 reset discards the prior surcharge before TSB'},
          'sub0_before_sub7': {'cost': 25, 'reason': 'Sub0 prepares base5, then sub7 adds20'},
          'scalar_surcharge_then_tsb': {'cost': 21,
              'reason': 'Different model: omits full sub0 reset and inserts surcharge between reset and TSB'},
          'natural_reachability_established': False,
          'side_owner_caveat': 'Weapon323 outgoing bit20 can trigger the target side surcharge; it alone does not prove a surcharge on the side paying its base5',
      },
      'surcharge_to_prepare_caller_order': None,
      'normal_battle_script_entry': None,
      'weapon323_total_natural_cost': None,
      'nonfindings': ['No 40/07 byte pair in documented bounded main-script corridor 006033..00707B; not exhaustive caller coverage',
                      'Six initial 40/00 matches in 006193..006AB5 align with apparent opcode08 payloads, not accepted callers'],
      'limits': ['No whole-ROM or all-opcode search', 'No CPU or game execution',
                 'Does not establish normal script reachability, order, or exactly-once behavior',
                 'Complete-entry conditional results5/25 and scalar diagnostic21 are distinct; none is a natural total',
                 'Original observations are not adopted specification or defect classification'],
    }

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    check(a.output.parent.resolve() == Path(__file__).resolve().parent, 'New output in module directory required')
    result = inspect(a.repo, a.rom)
    with a.output.open('x') as out: json.dump(result, out, indent=2); out.write('\n')
