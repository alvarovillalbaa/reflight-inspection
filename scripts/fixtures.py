"""Authored T2 PGM/telemetry fixtures; no downloaded or real vehicle observations."""

import argparse
from datetime import datetime, timedelta, timezone
import random

from common import ROOT, checked, digest, encoded, write


def generate(split, campaigns, seed, check=False):
    cases, labels = [], []
    for group in range(campaigns):
        campaign = f"{split}-campaign-{group:03d}"
        rng = random.Random(seed + group)
        for visit in range(8):
            case_id = f"{split}-{group:03d}-{visit}"
            component = f"{split}-component-{group:03d}-{visit // 2}"
            at = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=seed % 300 + group, hours=visit)
            iso = at.isoformat()
            shifted = split == "test" and group % 2 == 1
            material = "composite-surrogate" if shifted and group % 4 == 3 else "aluminum-surrogate"
            background = rng.randint(170, 205)
            values = [max(0, min(255, background + rng.randint(-7, 7) + (i % 32) // 8)) for i in range(1024)]
            truth = []
            kind = visit
            lengths = [] if kind in (0, 5, 7) else [4] if kind == 1 else [8, 13] if kind == 4 else [rng.randint(8, 16)]
            for j, length in enumerate(lengths):
                x, y = rng.randint(2, 12), 5 + j * 15 + rng.randint(0, 4)
                contrast = rng.randint(65, 100) if kind in (1, 2, 4) else rng.randint(16, 36)
                if shifted:
                    contrast = int(contrast * 0.58)
                box = [x, y, x + length, y + 1]
                truth.append({"defect_id": f"{case_id}-d{j}", "type": "synthetic_visible_linear_indication", "box_px": box,
                              "size_m": length * 0.0005, "severity": "significant" if length >= 8 else "minor",
                              "ground_truth_method": "generator geometry, not NDE", "assessor_ref": "authored-fixture-generator-v1",
                              "uncertainty_m": 0.0, "disagreement": "none_synthetic"})
                if kind != 6:
                    for xx in range(x, x + length):
                        values[y * 32 + xx] = max(0, background - contrast + rng.randint(-4, 4))
            if kind == 5:
                x, y = rng.randint(2, 20), rng.randint(2, 20)
                for yy in range(y, y + 4):
                    for xx in range(x, x + 4):
                        values[yy * 32 + xx] = background - rng.randint(35, 70)
            if kind == 7 and rng.random() < 0.5:
                for xx in range(5, 21):
                    values[24 * 32 + xx] = background - 65  # harmless painted line
            raw = ("P2\n32 32\n255\n" + "\n".join(" ".join(map(str, values[y * 32:(y + 1) * 32])) for y in range(32)) + "\n").encode()
            path = f"data/images/{case_id}.pgm"
            if check:
                if (ROOT / path).read_bytes() != raw:
                    raise ValueError("fixture image changed")
            else:
                (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
                (ROOT / path).write_bytes(raw)
            significant = any(d["severity"] == "significant" for d in truth)
            vibration = rng.uniform(4.2, 8.8) if significant else rng.uniform(1.5, 4.5)
            temperature = rng.uniform(320, 345) if significant else rng.uniform(305, 328)
            if kind == 7:
                temperature = rng.uniform(340, 351)  # nondefect thermal nuisance
            telemetry = {"component_id": component, "configuration": "cover-v1", "units": {"temperature": "K", "vibration": "m/s2"},
                         "samples": [{"timestamp": (at - timedelta(seconds=s)).isoformat(), "temperature": round(temperature + rng.uniform(-1, 1), 8),
                                      "vibration": round(vibration + rng.uniform(-0.1, 0.1), 8)} for s in (20, 10, 0)],
                         "fidelity": "authored correlation; no validated link between surface indication and telemetry"}
            telemetry_path = f"data/telemetry/{case_id}.json"
            if group % 5 == 0 and kind == 2:
                telemetry["samples"] = [{**s, "timestamp": (at - timedelta(seconds=90 + i)).isoformat()} for i, s in enumerate(telemetry["samples"])]
            checked(telemetry_path, telemetry, check)
            missing_scale = (group + visit) % 11 == 0
            incomplete = kind == 6
            image = {"path": path, "sha256": digest(raw), "component_id": component, "configuration": "wrong-v0" if group % 9 == 0 and kind == 0 else "cover-v1",
                     "camera": "camera-B" if shifted else "camera-A", "lighting": "oblique" if shifted else "diffuse",
                     "timestamp": iso, "scale_m_per_pixel": None if missing_scale else 0.0005,
                     "calibration_ref": None if missing_scale else "synthetic-grid-v1", "pose": "normal_surface",
                     "coverage": "partial" if incomplete else "declared_surface_complete", "quality_flags": ["occluded"] if incomplete else []}
            case = {"schema_version": "ae07-case-v1", "case_id": case_id, "split": split, "campaign_id": campaign,
                    "lineage_id": component, "augmentation_parent": component, "inspection_time": iso,
                    "asset": {"asset_id": f"{split}-uas-{group:03d}", "component_id": component, "configuration": "cover-v1",
                              "material": material, "applicability": "civil electric UAS motor-cover surrogate; visible surface only",
                              "service_history": [], "replacement_events": []}, "image": image,
                    "telemetry": {"path": telemetry_path, "sha256": digest(encoded(telemetry))},
                    "ground_truth_status": "uncertain" if group % 7 == 0 and kind == 5 else "resolved",
                    "procedure_ref": "urn:ae07:research-checklist:v1"}
            cases.append(case)
            labels.append({"case_id": case_id, "component_id": component, "defects": truth, "significant": significant,
                           "stratum": "negative" if not truth else "minor" if not significant else "occluded" if incomplete else "faint" if kind == 3 else "visible",
                           "evidence_class": "synthetic_fixture"})
    checked(f"data/{split}-cases.json", cases, check)
    checked(f"data/{split}-labels.json", labels, check)
    return len(cases)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("split"); p.add_argument("--campaigns", type=int, required=True); p.add_argument("--seed", type=int, required=True); p.add_argument("--check", action="store_true")
    a = p.parse_args()
    print(generate(a.split, a.campaigns, a.seed, a.check))
