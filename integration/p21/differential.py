"""QA-owned behavioral contract. Runs only after P19 checks both pinned packages."""

import io
import tempfile
import zipfile
from pathlib import Path

from integration.tier_stage import BASE, FIX, serve, sha


def observe(package, pin):
    with tempfile.TemporaryDirectory() as tmp:
        entry = Path(tmp) / "tier.py"
        with zipfile.ZipFile(io.BytesIO(package)) as z:
            code = z.read("tier.py")
        if sha(code) != pin:
            raise ValueError("untrusted service")
        entry.write_bytes(code)
        values = {}
        with serve(entry, pin) as client:
            for plan in ("free", "enterprise", "pro"):
                for state in ("trial", "active", "cancelled"):
                    key = plan + "/" + state
                    response = client.get("/route/" + key).raise_for_status().json()
                    if set(response) != {"support_tier"}:
                        raise ValueError("response shape")
                    values[key] = response["support_tier"]
            for key in ("unknown/active", "free/unknown"):
                values[key] = client.get("/route/" + key).status_code
        return values


def compare(before, after):
    original = observe(before, BASE)
    proposed = observe(after, FIX)
    differences = [k for k in proposed if proposed[k] != original[k]]
    if differences != ["pro/active"] or original["pro/active"] != "standard":
        raise ValueError("unexpected behavioral change")
    return {"before": original, "after": proposed}
