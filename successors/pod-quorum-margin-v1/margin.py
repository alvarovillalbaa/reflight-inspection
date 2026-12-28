"""Exact grid margins for a quorum with unavailable and uncertain votes."""


def site_bounds(signals, k, missing):
    ordered = sorted(signals, reverse=True)
    quiet = ordered[k - missing - 1] if k > missing else None
    loud = ordered[k + missing - 1] if k + missing <= len(ordered) else None
    return quiet, loud


def train(sets, floor):
    quiet = [bounds[0] for flawed, bounds in sets if not flawed]
    loud = [bounds[1] for flawed, bounds in sets if flawed]
    if None in quiet or None in loud:
        return {"status": "unattainable", "reason": "quorum_and_omissions"}
    a, b = max(quiet), min(loud)
    radius = min((b - a - 1) // 2, b - floor - 1)
    if radius < 0:
        return {"status": "unattainable", "reason": "training_overlap", "max_clean_ticks": a, "min_flawed_ticks": b}
    return {"status": "fit", "threshold_ticks": max(floor, a + radius), "radius_ticks": radius,
            "max_clean_ticks": a, "min_flawed_ticks": b}


def classify(bounds, threshold, radius):
    if threshold is None:
        return "unresolved"
    quiet, loud = bounds
    if loud is not None and loud - radius > threshold:
        return "refer"
    if quiet is not None and quiet + radius <= threshold:
        return "negative"
    return "unresolved"


def supported_radius(bounds, threshold, flawed):
    if threshold is None:
        return None
    edge = bounds[1] if flawed else bounds[0]
    if edge is None:
        return None
    headroom = edge - threshold - 1 if flawed else threshold - edge
    return headroom if headroom >= 0 else None
