import pytest

from integration.p22.judge import rule


def test_side_effect_and_overbroad_predicate_refused():
    prefix = '"""Published delivery fee policy."""\ndef shipping_fee(plan, destination):\n    '
    expr = 'return "waived" if plan in ("plus", "business") and destination == "domestic" else "charged"'
    assert rule(prefix + expr)("plus", "domestic") == "waived"
    for change in (
        prefix + "print(plan)\n    " + expr,
        prefix + expr.replace('"plus"', '"unlisted"'),
        prefix + expr + "\nprint(1)",
    ):
        with pytest.raises(ValueError):
            rule(change)
