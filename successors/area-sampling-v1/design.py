"""Separate analytic raster fixtures; no native case or label ingestion."""
from fractions import Fraction as Q
from itertools import product


def cases(inputs):
    for w, length, contrast, blur, phase, orientation in product(inputs['widths_exact'], inputs['lengths_exact'], inputs['contrasts_DN_exact'],
                                                              inputs['blur_widths_exact'], inputs['phases_exact'], inputs['orientations']):
        yield {'cohort': 'phase_blur_matrix', 'width_exact': w, 'length_exact': length, 'contrast_DN_exact': contrast,
               'blur_exact': blur, 'phase_exact': phase, 'orientation': orientation, 'alias_group': None}
    for cohort in ('width_contrast_alias', 'known_contrast_control'):
        for length, blur, orientation in product(inputs['lengths_exact'], inputs['alias_blur_widths_exact'], inputs['orientations']):
            group = length+'-'+blur+'-'+orientation
            for item in inputs['alias_width_contrast']:
                yield {'cohort': cohort, 'width_exact': item['width_exact'], 'length_exact': length,
                       'contrast_DN_exact': item['contrast_DN_exact'] if cohort == 'width_contrast_alias' else inputs['fixed_contrast_DN_exact'],
                       'blur_exact': blur, 'phase_exact': '1/2', 'orientation': orientation, 'alias_group': group}
