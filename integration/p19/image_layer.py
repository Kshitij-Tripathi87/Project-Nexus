"""Build an offline, reproducible source overlay for the private Linux image."""

import argparse
import hashlib
import io
import subprocess
import tarfile
from pathlib import Path

WORKFLO = "148d4d81f40e8711de43f36abb4c251cef90897d"
PREFLIGHT = "d1980413db716153df9614332c497ede837fecab7d97d2e70155e32db0c74ae5"
ROOT = Path(__file__).resolve().parents[2]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def layer(repo, output):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(repo), *args]
        )

    probe = (ROOT / "integration/p17/host_preflight.py").read_bytes()
    if sha(probe) != PREFLIGHT:
        raise ValueError("preflight drift")
    files = {
        "opt/nexus/integration/p17/host_preflight.py": probe,
        "opt/workflo/revision": (WORKFLO + "\n").encode(),
        "usr/lib/tmpfiles.d/workflo.conf": b"d /var/lib/workflo/admission 0700 root root -\nd /var/lib/workflo/scratch 0755 root root -\nd /srv/jailer 0755 root root -\nd /etc/workflo/shadow 0700 root root -\n",
    }
    for package in (
        "worker/src/workflo_worker_host",
        "packages/workflo-schema/src/workflo_schema",
    ):
        rows = git("ls-tree", "-r", WORKFLO, "--", package).decode().splitlines()
        if not rows:
            raise ValueError("missing worker sources")
        for row in rows:
            meta, name = row.split("\t")
            if not meta.startswith("100644 blob ") or not name.endswith(
                (".py", "py.typed")
            ):
                raise ValueError("unexpected layer entry")
            files["opt/workflo/python/" + name.split("/src/")[1]] = git(
                "show", WORKFLO + ":" + name
            )
    files["opt/workflo/SHA256SUMS"] = "".join(
        f"{sha(data)}  {name}\n" for name, data in sorted(files.items())
    ).encode()
    with tarfile.open(output, "x", format=tarfile.USTAR_FORMAT) as tar:
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.mode = 0o644
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    print(sha(output.read_bytes()), len(files), "files")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workflo", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    layer(args.workflo, args.output)
