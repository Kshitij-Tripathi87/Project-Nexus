"""Frozen public inputs. No checkout, hooks, imports or repository execution."""

import hashlib
import re
import subprocess

CASES = {
    "click": (
        "fb0a8e1a6283e5267478120a6cc0a01909fff3b0",
        "Test whether the string has the given text at the beginning.",
        {
            "src/click/_compat.py": (
                13,
                "2aae3b49f6ecd783cf2f7d7c55bdd4b45b2349bc608699c4216a7514e39f8432",
            ),
            "src/click/_termui_impl.py": (
                477,
                "90145b0d068e9a0f595e2c212aa162a185c7de24738bca854cf523f54c1a1687",
            ),
        },
    ),
    "packaging": (
        "2903858e691f5e135cd4b95c2f7667b942da90ae",
        "Test whether the string has the given text at the end.",
        {
            "src/packaging/_ranges.py": (
                754,
                "a59fd878d3513944b60b666f51104dfd9876a07efbc0b7f8005de487561d7f6c",
            ),
            "src/packaging/specifiers.py": (
                511,
                "171f5ea7184d7da36f3d8193d9de67df3ae22dc0825b328564f75679a362296d",
            ),
        },
    ),
}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def inputs(root, repo):
    commit, _, targets = CASES[repo]
    rows = {}
    for path, (line, pin) in targets.items():
        text = subprocess.check_output(
            [
                "git",
                "--no-replace-objects",
                "-C",
                str(root / repo),
                "cat-file",
                "blob",
                commit + ":" + path,
            ],
            timeout=5,
        ).decode()
        if sha(text) != pin:
            raise ValueError("reference drift")
        lines = text.split("\n")
        bad, count = re.subn(r"\.[a-z]+\(", ".matches(", lines[line - 1])
        if count != 1 or bad == lines[line - 1]:
            raise ValueError("seed drift")
        lines[line - 1] = bad
        rows[path] = (lines, bad)
    return rows
