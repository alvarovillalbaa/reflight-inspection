"""Fit and verify a frozen workload-only order for the existing vote rules."""

import argparse
from fractions import Fraction as Q

from panel import sequential
from run import HERE, bind, digest, encoded, load, require


FILES = ("order-protocol.json", "audit_order.py", "tests/test_order.py")


def optimum(masks, width, k):
    full = (1 << width) - 1
    unresolved = []
    for subset in range(full + 1):
        n_read = subset.bit_count()
        active = 0
        for positive in masks:
            yes = (subset & positive).bit_count()
            active += yes < k and n_read - yes <= width - k
        unresolved.append(active)

    cost, choice = [0] * (full + 1), [0] * full
    for visited in range(full - 1, -1, -1):
        best, inspector = min((cost[visited | (1 << i)], i) for i in range(width) if not visited & (1 << i))
        cost[visited] = unresolved[visited] + best
        choice[visited] = inspector
    visited, order = 0, []
    while visited != full:
        i = choice[visited]
        order.append(i)
        visited |= 1 << i

    # Independent forward accumulation over prefixes ends at the same
    # optimum. Partial masks never need the sequence that reached them.
    forward = [None] * (full + 1)
    forward[0] = 0
    for visited, partial in enumerate(forward):
        after = partial + unresolved[visited]
        for i in range(width):
            bit = 1 << i
            if not visited & bit and (forward[visited | bit] is None or after < forward[visited | bit]):
                forward[visited | bit] = after
    require(forward[-1] == cost[0], "backwards and forwards exact workload optimum")
    actual = sum(sequential([bool(mask & (1 << i)) for i in order], k)[1] for mask in masks)
    require(actual == cost[0], "attaining order reproduces the exact minimum")
    return order, actual


def scores(sites):
    out = {}
    for label, selection in (("all", sites), ("flawed", [r for r in sites if r["flawed"]]),
                             ("unflawed", [r for r in sites if not r["flawed"]]),
                             ("smallest_quartile", [r for r in sites if r["smallest_quartile"]])):
        learned = Q(sum(row["fitted_order_reads"] for row in selection), len(selection))
        printed = Q(sum(row["reads_in_printed_order"] for row in selection), len(selection))
        shuffled = sum(Q(row["expected_reads_random_order"]) for row in selection) / len(selection)
        out[label] = {"sites": len(selection), "fitted_mean_reads": learned, "printed_mean_reads": printed,
                      "random_mean_reads": shuffled, "gain_vs_random": shuffled - learned,
                      "gain_vs_printed": printed - learned}
    return out


def diagnose(plan, prior, roster, folds, pin):
    output = {}
    fitted = checked = 0
    for budget, inherited in prior["budgets"].items():
        output[budget] = {}
        for key, arm in inherited["vote_rules"].items():
            k = int(key)
            cards, heldout = {}, []
            for fold in range(4):
                threshold = Q(arm["calibration"][str(fold)]["threshold"])
                votes = {row.index: [x > threshold for x in row.signals] for row in roster}
                masks = [sum(flag << i for i, flag in enumerate(votes[row.index]))
                         for row in roster if folds[row.code] != fold]
                require(len(masks) == 60, "complete held-out workload fold")
                order, minimum = optimum(masks, 10, k)
                fitted += 1
                cards[str(fold)] = {"training_sites": len(masks), "exact_training_total_reads": minimum,
                                    "inspector_order": [i + 1 for i in order]}
                for original in arm["sites"]:
                    if original["fold"] != fold:
                        continue
                    label, reads = sequential([votes[original["index"]][i] for i in order], k)
                    require(label == original["referred"], "reordering preserves original decision")
                    heldout.append(original | {"fitted_order_reads": reads})
                    checked += 1
            output[budget][key] = {"folds": cards, "summary": scores(heldout),
                                   "test_reads": {r["index"]: r["fitted_order_reads"] for r in heldout}}
    require((fitted, checked) == (120, 2400), "complete order comparisons for all fixed vote rules")
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "prior_study_sha256": plan["parent_study_sha256"], "exact_training_orders": fitted,
            "identical_heldout_decisions": checked, "budgets": output}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    options = cli.parse_args()
    protocol = load(HERE / "order-protocol.json")
    result_file = HERE / "results/study.json"
    parent, _, _ = bind(load(HERE / "protocol.json"))
    require(digest(result_file) == protocol["parent_study_sha256"]
            and digest(HERE / "freeze.json") == protocol["parent_freeze_sha256"], "unchanged site quorum comparison")
    freeze = HERE / "order-freeze.json"
    payload = {"version": protocol["version"], "before_first_order_optimization": True,
               "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if options.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(freeze))
        return
    pin = options.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == payload, "external pin and unchanged order diagnostic")

    def retain(name, data):
        path = HERE / "results" / name
        blob = encoded(data)
        if options.action == "capture":
            with path.open("xb") as stream:
                stream.write(blob)
        else:
            require(path.read_bytes() == blob, f"exact replay of {name}")

    retain("order-first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    roster = parent.decode()
    result = diagnose(protocol, load(result_file), roster, parent.folds(roster), pin)
    retain("order.json", result)
    print(digest(HERE / "results/order.json"))


if __name__ == "__main__":
    main()
