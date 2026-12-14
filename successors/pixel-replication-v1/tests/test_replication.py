"""Authored T2 counterexamples and invariants, with no source test-image scoring."""

from fractions import Fraction as F
import inspect
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import common
import kernel
import audit
from reflight_inspection.triage import image_features


def image(points, width=8, height=8, background=255):
    values = [background] * (width * height)
    for x, y, value in points: values[y * width + x] = value
    return width, height, values


class ReplicationControls(unittest.TestCase):
    def test_constant_replication_adds_no_distinct_samples(self):
        raster = image([(2, 2, 0), (3, 2, 17)])
        for factor in (1, 2, 4, 8):
            new = kernel.replicate(raster, factor)
            for value in set(raster[2]): self.assertEqual(new[2].count(value), raster[2].count(value) * factor ** 2)

    def test_inverse_index_reference_agrees_with_block_construction(self):
        raster = image([(1, 1, 40), (6, 4, 100)])
        for factor in (1, 2, 4, 8): self.assertEqual(kernel.replicate(raster, factor), audit.indexed_replication(raster, factor))

    def test_transformed_pgm_roundtrip_within_native_reader(self):
        raster = kernel.replicate(image([(1, 1, 0)]), 8)
        self.assertEqual(common.read_pgm(common.serialize_pgm(raster)), raster)

    def test_unregistered_boolean_and_fractional_factors_refused(self):
        for factor in (True, 0, 3, 1.0, F(1)):
            with self.assertRaises(ValueError): kernel.replicate(image([]), factor)

    def test_native_image_domain_is_not_silently_expanded(self):
        with self.assertRaises(ValueError): kernel.replicate(image([], width=256), 2)

    def test_native_score_changes_for_the_same_reference_extent(self):
        raster = image([(2, 2, 0), (3, 2, 0), (4, 2, 0)], background=160)
        before = image_features(raster)
        after = image_features(kernel.replicate(raster, 2))
        self.assertGreater(after['score'], before['score'])
        self.assertEqual(F(after['regions'][0]['box_px'][2] - after['regions'][0]['box_px'][0], 2), 3)

    def test_length_normalization_leaves_the_subthree_area_counterexample(self):
        raster = image([(2, 2, 0), (3, 2, 0)])
        self.assertEqual(image_features(raster)['score'], 0)
        groups = kernel.components(kernel.replicate(raster, 2))
        length_only = kernel.scaled_features(groups, F(1, 2), False)
        self.assertGreater(length_only['score'], 0.3145833333)
        self.assertEqual(kernel.scaled_features(groups, F(1, 2), True)['score'], 0)

    def test_length_and_area_normalization_preserves_mixed_components(self):
        raster = image([(1, 1, 0), (5, 1, 40), (5, 2, 40), (5, 3, 40), (2, 6, 100), (3, 6, 100)])
        base = image_features(raster)
        for factor in (1, 2, 4, 8):
            result = kernel.scaled_features(kernel.components(kernel.replicate(raster, factor)), F(1, factor), True)
            self.assertEqual(result['score'], base['score'])
            self.assertEqual([{'score': r['score'], 'box_px': [x // factor for x in r['box_px']]} for r in result['regions']], base['regions'])

    def test_diagonal_contact_does_not_create_four_neighbor_connectivity(self):
        raster = image([(2, 2, 0), (3, 3, 0), (4, 4, 0)])
        for factor in (1, 2, 4, 8): self.assertEqual(len(kernel.components(kernel.replicate(raster, factor))), 3)

    def test_union_find_reconstructs_independent_boxes_and_contrasts(self):
        raster = image([(1, 2, 0), (2, 2, 16), (2, 3, 32), (6, 6, 50)])
        for factor in (1, 2, 4, 8):
            pixels = kernel.replicate(raster, factor)
            primary = sorted((g['box'], g['count'], g['contrast']) for g in kernel.components(pixels))
            reference = sorted((g['box'], g['count'], float(g['contrast_exact'])) for g in audit.union_groups(pixels))
            self.assertEqual(primary, reference)

    def test_median_and_twenty_four_dn_boundary(self):
        raster = image([(1, 1, 76), (2, 1, 76), (3, 1, 76), (6, 6, 77)], background=100)
        self.assertEqual(len(kernel.components(raster)), 1)
        self.assertEqual(kernel.components(raster)[0]['count'], 3)

    def test_exact_score_check_keeps_near_threshold_unresolved(self):
        groups = [{'box': [0, 0, 3, 1], 'count': 3, 'contrast_exact': F(80)}]
        result, controls, resolved = audit.reference_features(groups, 1, 'legacy_pixels', float(F(1, 6)), F(11, 10 ** 11), F(11, 10 ** 11))
        self.assertEqual(controls, 1); self.assertFalse(resolved)
        self.assertAlmostEqual(result['score'], float(F(1, 6)), places=9)

    def test_metric_admission_does_not_invent_calibration(self):
        case = {'asset': {'configuration': 'a'}, 'image': {'scale_m_per_pixel': None}}
        self.assertEqual(common.metric_reason(case, 0.0005), 'missing_scale')
        case['image'].update(scale_m_per_pixel=0.0005, calibration_ref='authored', configuration='b')
        self.assertEqual(common.metric_reason(case, 0.0005), 'image_configuration_mismatch')
        case['image']['configuration'] = 'a'; self.assertIsNone(common.metric_reason(case, 0.0005))

    def test_strict_json_and_bound_path_tampering_refused(self):
        with tempfile.TemporaryDirectory(prefix='ae07-pixel-unit-') as directory:
            root = Path(directory); target = root / 'tiny.json'; target.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError): common.load(target)
            with self.assertRaises(ValueError): common.check_bindings(root, {'../escape.json': '0' * 64})
            target.write_text('{}')
            with self.assertRaises(ValueError): common.check_bindings(root, {'tiny.json': '0' * 64})

    def test_zero_or_negative_metric_pitch_refused(self):
        for pitch in (0, -1):
            with self.assertRaises(ValueError): kernel.scaled_features([], pitch, True)

    def test_independent_audit_imports_no_primary_image_kernel(self):
        import ast
        tree = ast.parse((HERE / 'audit.py').read_text())
        imports = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        self.assertNotIn('kernel', imports); self.assertNotIn('study', imports)
        self.assertEqual(list(inspect.signature(kernel.replicate).parameters), ['pixels', 'factor'])


if __name__ == '__main__': unittest.main()
