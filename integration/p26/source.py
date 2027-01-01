"""Only pre-fix library blobs enter discovery and inference."""

import subprocess

CASES = {
    "packaging": (
        "7930b73d5815f475028a2600c47fb340ad72f40c",
        "packaging/",
        "InvalidRequirement tracebacks lose the ParserSyntaxError. Keep the caught exception as the explicit cause across parser wrappers.",
    ),
    "click": (
        "166b31261f55ba3126456bbc2ff9e16142115e56",
        "src/click/",
        "Group and command construction should use the default class when cls is None or omitted. Preserve explicit classes.",
    ),
}


def tree(root, repo, commit, prefix):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(root / repo), *args], timeout=10
        ).decode()

    paths = git("ls-tree", "-r", "--name-only", commit, "--", prefix).splitlines()
    return {
        p: git("cat-file", "blob", commit + ":" + p) for p in paths if p.endswith(".py")
    }
