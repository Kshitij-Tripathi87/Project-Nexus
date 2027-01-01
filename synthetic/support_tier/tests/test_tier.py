import pytest
from tier import route


def test_active_pro():
    assert route("pro", "active") == "priority"


def test_enterprise():
    assert route("enterprise", "active") == "priority"


@pytest.mark.parametrize(
    "plan,state",
    [
        ("free", "active"),
        ("pro", "trial"),
        ("pro", "cancelled"),
        ("enterprise", "cancelled"),
        ("enterprise", "trial"),
    ],
)
def test_standard(plan, state):
    assert route(plan, state) == "standard"


def test_bad_input():
    with pytest.raises(ValueError):
        route("unknown", "active")
