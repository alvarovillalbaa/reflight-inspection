"""Campaign/specimen/lineage, exact and conservative pixel-near-duplicate audit."""

import argparse
import itertools

from common import ROOT, read
from reflight_inspection.evidence import read_pgm, resolve


def audit(splits):
    seen = {key: {} for key in ("case_id", "campaign_id", "component_id", "lineage_id", "augmentation_parent", "image_sha256")}
    images = []
    for split in splits:
        for case in read(f"data/{split}-cases.json"):
            values = {**case, "component_id": case["asset"]["component_id"], "image_sha256": case["image"]["sha256"]}
            if case["split"] != split:
                raise ValueError("split identity mismatch")
            for key, mapping in seen.items():
                value = values[key]
                if value in mapping and (mapping[value] != split or key == "case_id"):
                    raise ValueError("cross-split lineage or duplicate case: " + key)
                mapping[value] = split
            width, height, pixels = read_pgm(resolve(ROOT, case["image"]["path"]).read_bytes())
            mean = sum(pixels) / len(pixels)
            images.append((split, width, height, [p - mean for p in pixels]))
    comparisons = 0
    for a, b in itertools.combinations(images, 2):
        if a[0] == b[0] or a[1:3] != b[1:3]:
            continue
        comparisons += 1
        # Brightness-invariant MAE <= 1 DN is quarantined. This is not a
        # universal crop/rotation detector; the manifest must bind descendants.
        if sum(abs(x - y) for x, y in zip(a[3], b[3])) / len(a[3]) <= 1:
            raise ValueError("cross-split near-duplicate")
    return {"splits": list(splits), "cases": len(images), "cross_split_pixel_pairs": comparisons,
            "near_duplicate_rule": "same dimensions; mean-centered pixel MAE <= 1 DN rejected",
            "lineage_policy": "unlisted crops/rotations forbidden; every descendant inherits specimen/campaign split", "status": "PASS"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("splits", nargs="+"); a = p.parse_args()
    print(audit(a.splits))
