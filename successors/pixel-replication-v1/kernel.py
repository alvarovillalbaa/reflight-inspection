"""Image-plane scale controls; no labels, threshold fitting or packet authority."""

from fractions import Fraction as F
from statistics import median


def replicate(pixels, factor):
    if type(factor) is not int or factor not in (1, 2, 4, 8): raise ValueError('registered integer factor required')
    width, height, values = pixels
    if width * factor > 256 or height * factor > 256: raise ValueError('derived image outside native domain')
    result = []
    for y in range(height):
        row = [value for value in values[y * width:(y + 1) * width] for _ in range(factor)]
        for _ in range(factor): result.extend(row)
    return width * factor, height * factor, result


def components(pixels):
    width, height, values = pixels
    background = median(values)
    mask = {i for i, value in enumerate(values) if background - value >= 24}
    result = []
    while mask:
        start = min(mask); mask.remove(start); stack = [start]; points = [start]
        while stack:
            index = stack.pop(); x, y = index % width, index // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                j = ny * width + nx
                if 0 <= nx < width and 0 <= ny < height and j in mask:
                    mask.remove(j); stack.append(j); points.append(j)
        xs = [i % width for i in points]; ys = [i // width for i in points]
        result.append({'box': [min(xs), min(ys), max(xs) + 1, max(ys) + 1], 'count': len(points),
                       'contrast': sum(background - values[i] for i in points) / len(points)})
    return result


def scaled_features(groups, relative_pitch, normalize_area):
    relative_pitch = F(relative_pitch)
    if relative_pitch <= 0: raise ValueError('positive relative pitch required')
    regions = []
    for group in groups:
        area = group['count'] * relative_pitch ** 2 if normalize_area else group['count']
        if area < 3: continue
        box = group['box']; extent = max(box[2] - box[0], box[3] - box[1])
        # The native operation order is retained, including its ten-decimal display.
        score = min(1.0, float(extent * relative_pitch) / 18 * group['contrast'] / 80)
        regions.append({'box_px': box, 'score': round(score, 10)})
    regions.sort(key=lambda region: (-region['score'], region['box_px']))
    return {'score': max((r['score'] for r in regions), default=0.0), 'regions': regions}
