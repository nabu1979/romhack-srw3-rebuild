"""Host-only control-flow predicate and conditional episode checks."""
import unittest
import verify_order as v

class OrderTests(unittest.TestCase):
    def test_counter_gate_all_words_against_branch_steps(self):
        for value in range(65536):
            if value & 0x0300:
                expected = False
            else:
                masked = value & 0x0C00
                if masked == 0:
                    expected = True
                elif masked != 0x0C00:
                    expected = False
                else:
                    expected = True
            self.assertEqual(v.counter_prepare_enabled(value), expected)

    def test_counter_gate_rejects_invalid(self):
        for value in (-1, 65536, True, False, 0.0, '0', None):
            with self.assertRaises(ValueError): v.counter_prepare_enabled(value)

    def test_whole_handler_order_requires_reset(self):
        # Explicitly conditional: complete synchronous subcommands, a scalar
        # cost5 TSB in sub0, no intervening writer, flag permitting sub7.
        prepare = lambda _: 0 | 5
        surcharge = lambda cost: min(255, cost + 20)
        self.assertEqual(prepare(surcharge(0)), 5)
        self.assertEqual(surcharge(prepare(0)), 25)
        # Existing 21 is only a scalar operation-order diagnostic. It omits
        # the full preparation entry's preceding reset and is not a caller.
        self.assertEqual(surcharge(0) | 5, 21)
        self.assertNotEqual(prepare(surcharge(0)), surcharge(0) | 5)

if __name__ == '__main__': unittest.main()
