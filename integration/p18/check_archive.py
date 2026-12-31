"""Exercise the historical reports, without running any repository or guest code."""

import argparse
from pathlib import Path

from integration.lambda_package import package_candidate
from integration.tier_stage import BASE, FIX, GREEN, RED, pinned
from nexus.isolation import read
from nexus.tier_reports import check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    root = parser.parse_args().archive
    before = read(root / "p14-before.xml")
    after = read(root / "p14-after.xml")
    check(before, original=True)
    check(after, original=False)
    artifact = read(root / "p14-observed.zip")
    if artifact != package_candidate(
        pinned(GREEN, "tier.py", FIX)
    ) or artifact == package_candidate(pinned(RED, "tier.py", BASE)):
        raise ValueError("Unexpected package")
    print("Historical package matched. Original bytes rejected as candidate.")
    for label, raw, red in [
        ("reversed reports", after, True),
        ("wrong assertion", before.replace(b"standard", b"other"), True),
        (
            "duplicate control",
            after.replace(b"test_enterprise", b"test_active_pro"),
            False,
        ),
        (
            "skipped control",
            after.replace(b" />", b"><skipped /></testcase>", 1),
            False,
        ),
        ("incorrect totals", after.replace(b'tests="8"', b'tests="7"'), False),
    ]:
        try:
            check(raw, original=red)
        except ValueError:
            print("Rejected:", label)
        else:
            raise RuntimeError(label)
    print(
        "Historical evidence only. Hardware and independently generated change remain unproven."
    )


if __name__ == "__main__":
    main()
