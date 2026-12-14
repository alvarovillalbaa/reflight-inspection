"""Exact hinge-integral box PSF and pixel area sampling, not image editing."""
from fractions import Fraction as Q
from functools import lru_cache
import hashlib
import records
from reflight_inspection.evidence import read_pgm
from reflight_inspection.triage import image_features


@lru_cache(maxsize=2048)
def axis_weights(left, right, blur, size):
    left, right, blur = map(Q, (left, right, blur))
    if not left < right or blur < 0 or type(size) is not int or size < 8 or left-blur/2 < 0 or right+blur/2 > size:
        raise ValueError('supported positive interval,nonnegative blur and contained footprint')
    def primitive(x):
        def sq(y):
            return max(Q(0), y)**2
        return (sq(x-left+blur/2)-sq(x-left-blur/2)-sq(x-right+blur/2)+sq(x-right-blur/2))/(2*blur)
    if blur == 0:
        values = tuple(max(Q(0), min(Q(i+1), right)-max(Q(i), left)) for i in range(size))
    else:
        values = tuple(primitive(Q(i+1))-primitive(Q(i)) for i in range(size))
    if min(values) < 0 or max(values) > 1 or sum(values) != right-left:
        raise ValueError('axis positivity and exact area conservation')
    return values


def pgm(size, pixels):
    return ('P2\n'+str(size)+' '+str(size)+'\n255\n'+' '.join(map(str, pixels))+'\n').encode()


def render(definition, inputs):
    size = inputs['size_pixels']; center = Q(inputs['center_exact']); background = Q(inputs['background_DN_exact'])
    width, length, contrast, blur, phase = (Q(definition[k]) for k in ('width_exact', 'length_exact', 'contrast_DN_exact', 'blur_exact', 'phase_exact'))
    if contrast <= 0 or contrast > background or background > 255 or definition['orientation'] not in ('V', 'H'):
        raise ValueError('bounded linear gray contrast and axis orientation')
    cross = axis_weights(center+phase-width/2, center+phase+width/2, blur, size)
    along = axis_weights(center-length/2, center+length/2, blur, size)
    wx, wy = (cross, along) if definition['orientation'] == 'V' else (along, cross)
    ideal = [background-contrast*x*y for y in wy for x in wx]
    pixels = [(value.numerator*2+value.denominator)//(2*value.denominator) for value in ideal]
    if min(pixels) < 0 or max(pixels) > 255 or sum(background-v for v in ideal) != width*length*contrast:
        raise ValueError('gray domain and exact integrated-contrast conservation')
    error = max(abs(Q(p)-v) for p, v in zip(pixels, ideal))
    if error > Q(1, 2):
        raise ValueError('nearest-half-up DN quantization')
    neutral = pixels if definition['orientation'] == 'V' else [pixels[x*size+y] for y in range(size) for x in range(size)]
    return ideal, pixels, wx, wy, neutral, error


def evaluate(definition, inputs, threshold):
    ideal, pixels, wx, wy, neutral, error = render(definition, inputs); size = inputs['size_pixels']; raw = pgm(size, pixels)
    if read_pgm(raw) != (size, size, pixels):
        raise ValueError('native P2 reader parity')
    features = image_features((size, size, pixels))  # pixels only;no geometry or labels passed to native inference
    return {'pgm_sha256': hashlib.sha256(raw).hexdigest(), 'ideal_pixel_values_sha256': records.digest(list(map(str, ideal))),
            'axis_integrals_sha256': records.digest([list(map(str, wx)), list(map(str, wy))]),
            'orientation_neutral_pgm_sha256': hashlib.sha256(pgm(size, neutral)).hexdigest(),
            'ideal_integrated_contrast_DN_area_exact': str(sum(Q(inputs['background_DN_exact'])-v for v in ideal)),
            'quantized_integrated_contrast_DN_area': sum(int(inputs['background_DN_exact'])-p for p in pixels),
            'maximum_pixel_quantization_error_DN_exact': str(error), 'diagnostic_features': features,
            'native_visual_threshold_diagnostic': features['score'] >= threshold}
