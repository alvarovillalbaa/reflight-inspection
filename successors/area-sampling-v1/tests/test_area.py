"""Exposed T2 integration, sampling, score and noninjectivity controls."""
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import records
import kernel
import audit


class AreaControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = records.load(records.HERE/'inputs.json')

    def definition(self, **changes):
        return {'cohort': 'exposed_control', 'width_exact': '3/5', 'length_exact': '5', 'contrast_DN_exact': '119',
                'blur_exact': '2/3', 'phase_exact': '1/7', 'orientation': 'V', 'alias_group': None, **changes}

    def test_sharp_interval_overlap(self):
        weights = kernel.axis_weights(Q(3, 2), Q(5, 2), Q(0), 8)
        self.assertEqual(weights[1:3], (Q(1, 2), Q(1, 2))); self.assertEqual(sum(weights), 1)

    def test_single_pixel_subwidth(self):
        weights = kernel.axis_weights(Q(17, 4), Q(19, 4), Q(0), 8)
        self.assertEqual(weights[4], Q(1, 2)); self.assertEqual(sum(weights), Q(1, 2))

    def test_independent_axis_integration(self):
        for blur in (Q(0), Q(1, 4), Q(2, 3), Q(2)):
            self.assertEqual(kernel.axis_weights(Q(7, 2), Q(25, 4), blur, 16), audit.weights(Q(7, 2), Q(25, 4), blur, 16))

    def test_blur_conserves_length(self):
        self.assertEqual(sum(kernel.axis_weights(Q(3), Q(6), Q(2), 16)), Q(3))

    def test_nonnegative_blur_weights(self):
        values = kernel.axis_weights(Q(7, 2), Q(25, 4), Q(2, 3), 16)
        self.assertTrue(all(0 <= v <= 1 for v in values))

    def test_invalid_geometry(self):
        for a, b, blur in ((Q(3), Q(2), Q(0)), (Q(2), Q(3), Q(-1))):
            with self.assertRaises(ValueError):
                kernel.axis_weights(a, b, blur, 8)

    def test_footprint_not_silently_clipped(self):
        with self.assertRaises(ValueError):
            kernel.axis_weights(Q(0), Q(1), Q(1), 8)

    def test_ideal_integrated_contrast(self):
        d = self.definition(); ideal, *_ = kernel.render(d, self.inputs)
        self.assertEqual(sum(240-v for v in ideal), Q(3, 5)*5*119)

    def test_pixel_quantization_bound(self):
        *_, error = kernel.render(self.definition(), self.inputs); self.assertLessEqual(error, Q(1, 2))

    def test_pixel_half_ties_up(self):
        ideal, pixels, *_ = kernel.render(self.definition(width_exact='1/128', contrast_DN_exact='64', blur_exact='0', phase_exact='1/2'), self.inputs)
        self.assertTrue(any(v == Q(479, 2) for v in ideal))
        self.assertTrue(all(p == 240 for p, v in zip(pixels, ideal) if v == Q(479, 2)))

    def test_native_P2_and_independent_features(self):
        d = self.definition(); result = kernel.evaluate(d, self.inputs, .3)
        expected, _, _ = audit.evaluate(d, self.inputs, .3, Counter()); self.assertEqual(result, expected)

    def test_subpixel_mask_phase(self):
        first = kernel.evaluate(self.definition(width_exact='1/2', length_exact='17', contrast_DN_exact='64', blur_exact='0', phase_exact='0'), self.inputs, .3)
        second = kernel.evaluate(self.definition(width_exact='1/2', length_exact='17', contrast_DN_exact='64', blur_exact='0', phase_exact='1/2'), self.inputs, .3)
        self.assertFalse(first['native_visual_threshold_diagnostic']); self.assertTrue(second['native_visual_threshold_diagnostic'])

    def test_alias_ideal_samples(self):
        images = [kernel.render(self.definition(width_exact=w, contrast_DN_exact=c, phase_exact='1/2', blur_exact='1/2'), self.inputs)[0]
                  for w, c in (('1/8', '240'), ('1/4', '120'), ('1/2', '60'))]
        self.assertEqual(images[0], images[1]); self.assertEqual(images[1], images[2])

    def test_alias_quantized_bytes(self):
        values = [kernel.evaluate(self.definition(width_exact=w, contrast_DN_exact=c, phase_exact='1/2', blur_exact='1/2'), self.inputs, .3)
                  for w, c in (('1/8', '240'), ('1/4', '120'), ('1/2', '60'))]
        self.assertEqual(len({v['pgm_sha256'] for v in values}), 1); self.assertEqual(values[0]['diagnostic_features'], values[2]['diagnostic_features'])

    def test_known_contrast_countercontrol(self):
        hashes = [kernel.evaluate(self.definition(width_exact=w, contrast_DN_exact='240', phase_exact='1/2', blur_exact='1/2'), self.inputs, .3)['pgm_sha256'] for w in ('1/8', '1/4', '1/2')]
        self.assertEqual(len(set(hashes)), 3)

    def test_transpose_raster(self):
        a = kernel.evaluate(self.definition(orientation='V'), self.inputs, .3); b = kernel.evaluate(self.definition(orientation='H'), self.inputs, .3)
        self.assertEqual(a['orientation_neutral_pgm_sha256'], b['orientation_neutral_pgm_sha256'])

    def test_transpose_score(self):
        a = kernel.evaluate(self.definition(orientation='V'), self.inputs, .3); b = kernel.evaluate(self.definition(orientation='H'), self.inputs, .3)
        self.assertEqual(a['diagnostic_features']['score'], b['diagnostic_features']['score'])

    def test_union_find_separate_components(self):
        pixels = [240]*64
        for i in (0, 1, 2, 63):
            pixels[i] = 100
        expected = audit.features(8, pixels, Counter())
        from reflight_inspection.triage import image_features
        self.assertEqual(expected, image_features((8, 8, pixels))); self.assertEqual(len(expected['regions']), 1)

    def test_nearest_even_integer_ties(self):
        self.assertEqual(audit.nearest_even(Q(3, 2)), 2); self.assertEqual(audit.nearest_even(Q(5, 2)), 2)

    def test_binary64_rational_conversion(self):
        for value in (Q(1, 3), Q(87, 19), Q(-1, 10), Q(0)):
            self.assertEqual(audit.binary64(value), Q(float(value)))

    def test_binary64_carry(self):
        value = 2-Q(1, 2**54); self.assertEqual(audit.binary64(value), Q(2))

    def test_binary_decimal_rounding(self):
        value = audit.binary64(Q(15, 100)); displayed = Q(audit.nearest_even(value*10), 10)
        self.assertEqual(float(audit.binary64(displayed)), round(.15, 1))

    def test_binary64_domain(self):
        with self.assertRaises(ValueError):
            audit.binary64(Q(2)**200)

    def test_contrast_domain(self):
        for contrast in ('0', '241'):
            with self.assertRaises(ValueError):
                kernel.render(self.definition(contrast_DN_exact=contrast), self.inputs)

    def test_orientation_domain(self):
        with self.assertRaises(ValueError):
            kernel.render(self.definition(orientation='diagonal'), self.inputs)

    def test_strict_records(self):
        with tempfile.TemporaryDirectory(prefix='ae07-area-') as temporary:
            p = Path(temporary)/'bad.json'
            for text in ('{"a":1,"a":2}', '{"a":NaN}'):
                p.write_text(text)
                with self.assertRaises(ValueError):
                    records.load(p)

    def test_exclusive_writes(self):
        with tempfile.TemporaryDirectory(prefix='ae07-area-') as temporary:
            p = Path(temporary)/'one.json'; records.write(p, {'x': '1/3'})
            with self.assertRaises(FileExistsError):
                records.write(p, {})


if __name__ == '__main__':
    unittest.main()
