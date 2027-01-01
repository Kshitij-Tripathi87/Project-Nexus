"""Run against recorded inference, without model or service doubles."""

import sys
from copy import deepcopy
from pathlib import Path

from cryptography.exceptions import InvalidSignature

from integration.p26.judge import check
from nexus.audit import parse
from nexus.engineering import signed


def challenge(root, folder):
    count = 0
    for path in folder.glob("*/*.json"):
        bundle = parse(path.read_text())
        doc = bundle["proposal"]
        body = signed(doc, bytes.fromhex(bundle["author"]))
        verdict = signed(bundle["review"], bytes.fromhex(bundle["qa"]))
        for attack in (
            "scope",
            "expired",
            "execute",
            "file",
            "signature",
            "duplicate",
            "snapshot",
        ):
            changed = deepcopy(body)
            edits = changed["proposal"]["edits"]
            if attack == "scope":
                changed["scope"] = "another"
            elif attack == "expired":
                changed["expires"] = verdict["observed"]
            elif attack == "execute":
                changed["execution_allowed"] = True
            elif attack == "file":
                edits[0]["path"] = "unexpected.py"
            elif attack == "duplicate":
                edits.append(edits[0])
            elif attack == "snapshot":
                changed["snapshot"] = "wrong"
            else:
                changed["iteration"] = 42
            try:
                if attack == "signature":
                    signed({**doc, "body": changed}, bytes.fromhex(bundle["author"]))
                else:
                    check(
                        root,
                        body["repo"],
                        body["scope"],
                        changed,
                        at=verdict["observed"],
                    )
            except (ValueError, InvalidSignature):
                count += 1
                continue
            raise AssertionError(attack)
        if verdict["outcome"] == "MATCH":
            partial = deepcopy(body)
            partial["proposal"]["edits"].pop()
            if (
                check(
                    root, body["repo"], body["scope"], partial, at=verdict["observed"]
                )["outcome"]
                != "REVISE"
            ):
                raise AssertionError("partial edit accepted")
            count += 1
    if not count:
        raise ValueError("empty input")
    print(count, "negative evaluations passed")


if __name__ == "__main__":
    challenge(Path(sys.argv[1]), Path(sys.argv[2]))
