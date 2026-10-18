# SPDX-License-Identifier: MIT
"""Generate only synthetic test vectors; never reads ROM/SRAM or game files."""
from pathlib import Path
from seed_model import initialize_reset

lines = [
    '// SPDX-License-Identifier: MIT',
    '// Synthetic explicit-input golden cases from seed_model.py; no game data.',
    'struct Golden { unsigned seed; unsigned variant; unsigned pointer; unsigned final_seed; std::array<std::uint16_t,64> prepared; std::array<std::uint16_t,64> ring; };',
    'static const std::array<Golden,20> golden{{',
]
for variant in range(4):
    for seed in [0, 1, 32767, 32768, 65535]:
        tables = [[((t+1)*(i+1)*4097+variant*16381)&65535
                   for i in range(64)] for t in range(3)]
        r = initialize_reset(seed_word=seed, tables=tables)
        lines.append('{%d,%d,%d,%d,{{%s}},{{%s}}},' % (
            seed, variant, r.byte_pointer, r.seed_word_after_warmup,
            ','.join(map(str, r.words_before_warmup)),
            ','.join(map(str, r.ring_after_warmup))))
lines.append('}};')
Path(__file__).with_name('synthetic_reset_vectors.hpp').write_text('\n'.join(lines)+'\n')
