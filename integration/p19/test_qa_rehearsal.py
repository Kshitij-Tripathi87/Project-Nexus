"""Real pinned application executions and negative receipt checks."""

import pytest
from cryptography.exceptions import InvalidSignature

from integration.p19.qa_rehearsal import rehearse, run_case, verify


def test_independent_replay(tmp_path, capsys):
    out = tmp_path / "proof"
    rehearse(out)
    key = capsys.readouterr().out.strip()
    result = verify(out, key)
    assert result["execution_allowed"] is False
    assert result["production_qualified"] is False
    assert result == verify(out, key, True)
    with pytest.raises(InvalidSignature):
        verify(out, "00" * 32)
    for name in (
        "after.zip",
        "before.zip",
        "before.xml",
        "after.xml",
        "receipt.json",
        "test_tier.py",
    ):
        path = out / name
        body = path.read_bytes()
        path.write_bytes(body + b" ")
        with pytest.raises((ValueError, InvalidSignature)):
            verify(out, key)
        path.write_bytes(body)
    with pytest.raises(ValueError, match="unapproved"):
        run_case(
            (out / "before.zip").read_bytes(),
            (out / "test_tier.py").read_bytes(),
            False,
        )
