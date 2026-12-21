from decimal import Decimal

import pytest
from backend.policy.conditions import evaluate_applicability, evaluate_condition
from backend.policy.operators import evaluate_operator
from backend.policy.schemas import Truth as T


@pytest.mark.parametrize("op,value,bound,truth", [
    ("eq", 0, 0, T.TRUE), ("ne", "a", "b", T.TRUE), ("ne", 0, 0, T.FALSE),
    ("lt", 1, 1, T.FALSE), ("lt", -1, 0, T.TRUE), ("lte", 1, 1, T.TRUE),
    ("gt", 2, 1, T.TRUE), ("gt", 1, 1, T.FALSE), ("gte", 1, 1, T.TRUE),
    ("between", 1, [1, 3], T.TRUE), ("between", 3, [1, 3], T.TRUE),
    ("between", 0, [1, 3], T.FALSE), ("between", 1, [3, 1], T.UNKNOWN),
    ("in", "cat", ["cat", "dog"], T.TRUE), ("in", "dog", ["cat"], T.FALSE),
    ("in", 1, [True, 1], T.UNKNOWN), ("in", 1, [], T.UNKNOWN),
    ("exists", 0, True, T.TRUE), ("exists", False, True, T.TRUE),
    ("exists", None, False, T.UNKNOWN), ("exists", " ", True, T.UNKNOWN),
    ("exists", 2, False, T.FALSE), ("eq", False, 0, T.UNKNOWN),
    ("eq", True, True, T.TRUE), ("ne", None, "a", T.UNKNOWN),
    ("lt", float("nan"), 1, T.UNKNOWN), ("gte", float("inf"), 1, T.UNKNOWN),
    ("eq", 1, float("inf"), T.UNKNOWN), ("eq", "", "", T.UNKNOWN),
    ("lte", Decimal("0.1000000000000000001"), Decimal("0.1"), T.FALSE),
    ("unsupported", 1, 1, T.UNKNOWN),
])
def test_comparison(op, value, bound, truth):
    assert evaluate_operator(op, value, bound).truth == truth


def test_types():
    assert evaluate_operator("gt", "2024-02-29", "2024-02-28", data_type="date").truth == T.TRUE
    assert evaluate_operator("lte", "2023-02-29", "2024-02-28", data_type="date").truth == T.UNKNOWN
    assert evaluate_operator("eq", 1.2, 1.2, data_type="integer").truth == T.UNKNOWN
    assert evaluate_operator("eq", 1, 1, unit="percent", actual_unit="INR").truth == T.UNKNOWN
    assert evaluate_operator("eq", "yes", True, data_type="boolean").truth == T.UNKNOWN


def leaf(name):
    return dict(field=name, operator="eq", value=True)


@pytest.mark.parametrize("left,right,both,either", [
    (True, True, T.TRUE, T.TRUE), (True, False, T.FALSE, T.TRUE),
    (True, None, T.UNKNOWN, T.TRUE), (False, None, T.FALSE, T.UNKNOWN),
    (False, False, T.FALSE, T.FALSE), (None, None, T.UNKNOWN, T.UNKNOWN)])
def test_logic(left, right, both, either):
    facts = {"x": left, "y": right}
    for group, truth in [("all", both), ("any", either)]:
        for pair in (["x", "y"], ["y", "x"]):
            result = evaluate_condition({group: [leaf(k) for k in pair]}, facts)
            assert result.truth == truth
            if truth == T.UNKNOWN:
                assert result.missing_fields


def test_nested_and_depth_limit():
    expr = {"any": [leaf("a"), {"all": [leaf("b"), leaf("c")]}]}
    assert evaluate_condition(expr, {"b": True, "c": True}).truth == T.TRUE
    for _ in range(20):
        expr = {"all": [expr]}
    assert "depth_limit" in evaluate_condition(expr, {}).reasons
    for bad in ({}, {"all": []}, {"all": [leaf("a")], "any": []}, {"field": "a", "operator": "bad"}):
        assert evaluate_condition(bad, {}).truth == T.UNKNOWN


def test_applicability():
    req = {"applicable_when": leaf("x"), "condition": leaf("y")}
    assert evaluate_applicability(req, {}).missing_fields == ["x"]
    assert evaluate_applicability(req, {"x": False}).truth == T.FALSE
    assert evaluate_applicability(req, {"x": True}, {"x"}).conflicting_fields == ["x"]
    assert evaluate_applicability(req, {"x": True, "y": False}).truth == T.TRUE
