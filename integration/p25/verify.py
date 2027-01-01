"""Replay the signed reference evaluation offline at observation time."""

import argparse
import copy
from pathlib import Path

from cryptography.exceptions import InvalidSignature

from integration.p25.cases import CASES
from integration.p25.judge import check
from nexus.audit import parse
from nexus.canonical import digest
from nexus.engineering import signed


def verify(root, bundle, repo):
    author = bytes.fromhex(bundle["author"])
    qa = bytes.fromhex(bundle["qa"])
    if author == qa:
        raise ValueError("shared key")
    report = signed(bundle["proposal"], author)
    review = signed(bundle["review"], qa)
    if (
        review["purpose"] != "shadow.reference.v1"
        or review["outcome"] != "REFERENCE_MATCH"
        or review["proposal"] != digest(bundle["proposal"])
        or review["checks"]
        != check(report, root, report["mission"], repo, review["observed"])
    ):
        raise ValueError("invalid review")
    return report["mission"], author, qa


def negatives(root, bundle, repo):
    observed = bundle["review"]["body"]["observed"]
    for variant in (
        "partial",
        "live",
        "wrong-method",
        "drift",
        "expired",
        "wrong-mission",
        "external",
    ):
        body = copy.deepcopy(bundle["proposal"]["body"])
        path = next(iter(body["edits"]))
        mission = body["mission"]
        if variant == "partial":
            del body["edits"][path]
        elif variant == "live":
            body["execution_allowed"] = True
        elif variant == "wrong-method":
            edit = body["edits"][path]
            edit["line"] = edit["line"].replace(edit["method"], "strip")
            edit["method"] = "strip"
        elif variant == "drift":
            body["edits"][path]["candidate"] = "0" * 64
        elif variant == "expired":
            body["grant"]["expires"] = observed
        elif variant == "wrong-mission":
            mission = "other"
        else:
            body["external_inference"] = True
        try:
            check(body, root, mission, repo, observed)
        except ValueError:
            continue
        raise RuntimeError("accepted " + variant)
    for side in ("proposal", "review"):
        changed = copy.deepcopy(bundle)
        changed[side]["body"]["extra"] = True
        try:
            verify(root, changed, repo)
        except InvalidSignature:
            continue
        raise RuntimeError("accepted tampered " + side)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    identities = set()
    for repo in CASES:
        bundle = parse((args.directory / (repo + ".json")).read_text())
        identities.add(verify(args.root, bundle, repo))
        negatives(args.root, bundle, repo)
        print(repo, digest(bundle), "12 checks and 9 denials")
    if len(identities) != 1:
        raise ValueError("mixed sessions")
