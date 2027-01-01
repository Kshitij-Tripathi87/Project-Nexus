"""Read-only Gate B observations. A zero exit covers preflight only."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import stat
from pathlib import Path


ROLES = {"firecracker", "jailer", "kernel", "rootfs"}


def digest(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("expected 64 lowercase SHA-256 hex characters")
    return value


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate JSON field {name}")
        result[name] = value
    return result


def measure(item, executable):
    path = Path(item["path"])
    expected = digest(item["sha256"])
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("expected an absolute canonical path with no links")
    for directory in path.parents:
        entry = directory.stat()
        if entry.st_uid or entry.st_mode & 0o022:
            raise ValueError(f"artifact directory lacks root-controlled ownership: {directory}")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size == 0:
            raise ValueError("expected a nonempty regular artifact")
        if before.st_uid != 0 or before.st_mode & 0o022:
            raise ValueError("artifact must be root-owned and protected against other writers")
        if executable and not os.access(path, os.X_OK):
            raise ValueError("tool is not executable by caller")
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
        after = os.fstat(stream.fileno())
        if (before.st_ctime_ns, before.st_size) != (after.st_ctime_ns, after.st_size):
            raise ValueError("artifact changed during measurement")
        if actual != expected:
            raise ValueError(f"artifact digest mismatch, observed {actual}")
        return {"path": str(path), "bytes": before.st_size, "sha256": actual}


def pins(manifest, trusted):
    if manifest is None or trusted is None:
        raise ValueError("release manifest and its separately approved digest required")
    data = manifest.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest(trusted):
        raise ValueError("release manifest differs from approved digest")
    obj = json.loads(data, object_pairs_hook=unique)
    if (obj["schema"] != "workflo.gate-b.inputs.v1" or obj["architecture"] != platform.machine()
            or obj["release"] != "v1.18.0" or set(obj["artifacts"]) != ROLES):
        raise ValueError("incorrect schema, architecture, pinned release or artifact roles")
    measured = {}
    for role in sorted(ROLES):
        measured[role] = measure(obj["artifacts"][role], role in {"firecracker", "jailer"})
    if len({(Path(v["path"]).stat().st_dev, Path(v["path"]).stat().st_ino) for v in measured.values()}) != 4:
        raise ValueError("artifact roles must refer to distinct files")
    return measured


def kvm():
    import fcntl

    fd = os.open("/dev/kvm", os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        if not stat.S_ISCHR(os.fstat(fd).st_mode):
            raise ValueError("expected KVM character device")
        version = fcntl.ioctl(fd, 0xAE00, 0)
        if version != 12:
            raise ValueError(f"unexpected KVM API version {version}")
        return {"api_version": version}
    finally:
        os.close(fd)


def cgroups():
    controllers = Path("/sys/fs/cgroup/cgroup.controllers").read_text().split()
    missing = {"cpu", "memory", "pids"} - set(controllers)
    if missing:
        raise ValueError("missing controllers: " + ", ".join(sorted(missing)))
    return {"controllers": controllers}


def check_host():
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("Workflo G5 targets an owner-authorized Linux x86_64 host")
    return platform.release()


def nft():
    path = shutil.which("nft")
    if path is None:
        raise ValueError("nft unavailable on PATH")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--approved-sha256")
    args = parser.parse_args()
    results = {}
    for name, operation in [("platform", check_host), ("kvm", kvm), ("cgroup_v2", cgroups),
                            ("nft_path", nft), ("release_inputs", lambda: pins(args.manifest, args.approved_sha256))]:
        try:
            results[name] = {"observed": operation(), "status": "OK"}
        except (OSError, ValueError, KeyError, TypeError, ImportError, AttributeError, RuntimeError) as exc:
            results[name] = {"status": "BLOCKED", "reason": str(exc)}
    ok = all(c["status"] == "OK" for c in results.values())
    print(json.dumps({"preflight": "READY_FOR_REVIEW" if ok else "BLOCKED", "boot": "NOT_RUN",
                      "gate_b": "UNQUALIFIED", "checks": results}, indent=2))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
