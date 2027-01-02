"""Deterministic two-file package for a synthetic AWS staging Lambda."""

import io
import zipfile
from pathlib import Path

from integration.tier_stage import FIX, GREEN, pinned


def package():
    return package_candidate(pinned(GREEN, "tier.py", FIX))


def package_candidate(source: bytes):
    payload = io.BytesIO()
    files = {
        "tier.py": source,
        "lambda_entry.py": (
            Path(__file__).resolve().parents[1]
            / "synthetic/support_tier/lambda_entry.py"
        ).read_bytes(),
    }
    with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_STORED) as z:
        for name, raw in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3  # Unix metadata, matching the published staging artifact.
            info.external_attr = 0o644 << 16
            z.writestr(info, raw)
    return payload.getvalue()


if __name__ == "__main__":
    import sys

    Path(sys.argv[1]).write_bytes(package())
