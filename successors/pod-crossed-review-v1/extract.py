"""Check or capture the exact Appendix B numeric tables from the public PDF."""

import argparse
import csv
from decimal import Decimal
from hashlib import md5, sha256
from io import StringIO
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
TABLE = HERE / "source/signals.csv"
FIELDS = ("index", "specimen_code", "reported_flaw_size",
          *(f"inspector_{i}" for i in range(1, 11)))


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pdf_bytes():
    source = json.loads((HERE / "source.json").read_bytes())
    pdf = HERE / source["retained_path"]
    data = pdf.read_bytes()
    require(len(data) == source["bytes"] and sha256(data).hexdigest() == source["sha256"]
            and md5(data, usedforsecurity=False).hexdigest() == source["http_etag_md5"], "exact NASA report identity")
    return pdf, source["pdf_pages_1_based"]


def parse(raw):
    page1, page2, remainder = raw.split("\f")
    require(not remainder.strip(), "exactly two appendix pages")
    rows = []
    for page, marker, lo, hi, is_flawed in ((page1, "Table B.3", 1, 40, True),
                                           (page2, "Table B.4", 41, 80, False)):
        require(marker in page, "the exact published table")
        block = []
        for line in page.splitlines():
            visible = line.split()
            if len(visible) < 2 or not visible[0].isdigit() or not re.fullmatch(r"[A-Z]{2}", visible[1]):
                continue
            size = visible[2] if is_flawed else ""
            numbers = visible[3:] if is_flawed else visible[2:]
            require(len(numbers) == 10 and all(Decimal(x).is_finite() and Decimal(x) >= 0 for x in numbers)
                    and (not size or Decimal(size) > 0), "printed numeric row and ten distinct columns")
            block.append((visible[0], visible[1], size, *numbers))
        require([int(r[0]) for r in block] == list(range(lo, hi + 1)), "complete printed indices")
        rows.extend(block)
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--capture", action="store_true")
    action.add_argument("--check", action="store_true")
    options = cli.parse_args()
    pdf, (first, last) = pdf_bytes()
    stem = ["pdftotext", "-f", str(first), "-l", str(last)]
    layout, raw = (parse(subprocess.check_output([*stem, fmt, str(pdf), "-"], text=True))
                   for fmt in ("-layout", "-raw"))
    require(layout == raw, "matching numeric content in independently ordered PDF extraction modes")
    out = StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    writer.writerows(layout)
    result = out.getvalue().encode()
    if options.capture:
        with TABLE.open("xb") as stream:
            stream.write(result)
    else:
        require(TABLE.read_bytes() == result, "exact regeneration of retained numeric tables")
    print(json.dumps({"rows": len(layout), "signals": len(layout) * 10, "sha256": sha256(result).hexdigest()}))


if __name__ == "__main__":
    main()
