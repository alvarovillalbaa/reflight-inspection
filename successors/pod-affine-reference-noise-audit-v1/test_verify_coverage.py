import json
import unittest

from verify_coverage import require_coverage, unique_fields


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "affected_channel_budgets": [1, 2],
            "gain_halfwidth_ppm": [100],
            "fixed_reference_signal_units": [0, 200],
        }
        self.recorded = {
            "checkpoints": {
                f"{budget}/100": {"fixed": {"0": {}, "200": {}}, "optimum": {}}
                for budget in (1, 2)
            }
        }

    def test_exact_protocol_coverage(self):
        self.assertEqual(require_coverage(self.plan, self.recorded), (2, 2))

    def test_incomplete_or_unregistered_checkpoints(self):
        removed = self.recorded["checkpoints"].pop("1/100")
        with self.assertRaisesRegex(ValueError, "registered checkpoints"):
            require_coverage(self.plan, self.recorded)
        self.recorded["checkpoints"]["3/100"] = removed
        with self.assertRaisesRegex(ValueError, "registered checkpoints"):
            require_coverage(self.plan, self.recorded)

    def test_missing_fixed_reference_or_optimum(self):
        checkpoint = self.recorded["checkpoints"]["1/100"]
        removed = checkpoint["fixed"].pop("0")
        with self.assertRaisesRegex(ValueError, "fixed reference"):
            require_coverage(self.plan, self.recorded)
        checkpoint["fixed"]["0"] = removed
        del checkpoint["optimum"]
        with self.assertRaisesRegex(ValueError, "optimum"):
            require_coverage(self.plan, self.recorded)

    def test_duplicate_fields_fail_during_decode(self):
        with self.assertRaisesRegex(ValueError, "duplicate reference-noise result field"):
            json.loads('{"fixed": {}, "fixed": {}}', object_pairs_hook=unique_fields)


if __name__ == "__main__":
    unittest.main()
