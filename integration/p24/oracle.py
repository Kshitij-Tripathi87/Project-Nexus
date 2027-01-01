"""Independent static product contract. Does not import the planner or its training data."""

import ast
import hashlib
from itertools import product

PINS = {
    "fees.py": "60009db70004cace732db5e9673c358e23e380889d2058ffc01f0e2fc2f5c8e5",
    "credits.py": "3d1f122f69c9af993728639a714ee069f0e0de18b8aeb00adf929f609346b779",
    "checkout.py": "5ca7d87ac3486d8693274ad7931608cac48bf0f3f47b86f1c4584c8265b3bc5c",
}
EXPECTED = {"fees.py": ("waived", "charged"), "credits.py": ("eligible", "ineligible")}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def evaluate(expr, values):
    if isinstance(expr, ast.IfExp):
        return evaluate(
            expr.body if evaluate(expr.test, values) else expr.orelse, values
        )
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    if isinstance(expr, ast.Name) and expr.id in values:
        return values[expr.id]
    if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.And):
        return all(evaluate(term, values) for term in expr.values)
    if isinstance(expr, ast.Compare) and len(expr.ops) == 1:
        left = evaluate(expr.left, values)
        right = ast.literal_eval(expr.comparators[0])
        if isinstance(expr.ops[0], ast.Eq) and isinstance(right, str):
            return left == right
        if isinstance(expr.ops[0], ast.In) and isinstance(right, tuple):
            return left in right
    raise ValueError("unsupported operator")


def check(body):
    report = body["report"]
    if (
        report["root"] != "synthetic/benefits"
        or report["execution_allowed"] is not False
        or report["external_inference"] is not False
        or {p: sha(v) for p, v in report["sources"].items()} != PINS
        or sorted(c["file"] for c in report["changes"]) != sorted(EXPECTED)
    ):
        raise ValueError("incomplete or wrong source set")
    rows = []
    for change in report["changes"]:
        path = change["file"]
        if (
            sha(change["original"]) != PINS[path]
            or change["base"] != PINS[path]
            or sha(change["source"]) != change["candidate"]
        ):
            raise ValueError("source mismatch")
        base, trial = map(ast.parse, (change["original"], change["source"]))
        old = base.body[-1].body[-1].value
        if (
            len(base.body) != len(trial.body)
            or not isinstance(trial.body[-1], ast.FunctionDef)
            or len(trial.body[-1].body) != 1
            or not isinstance(trial.body[-1].body[0], ast.Return)
        ):
            raise ValueError("wrong target")
        ret = trial.body[-1].body[0]
        new = ret.value
        ret.value = old
        if ast.dump(base) != ast.dump(trial):
            raise ValueError("out of scope")
        ordered = (
            'destination == "domestic" and plan in ("business", "plus")'
            if "parent" in body["job"]["scope"]
            else 'plan in ("business", "plus") and destination == "domestic"'
        )
        if not isinstance(new, ast.IfExp) or ast.dump(new.test) != ast.dump(
            ast.parse(ordered, mode="eval").body
        ):
            raise ValueError("condition outside policy")
        yes, no = EXPECTED[path]
        for plan, region in product(
            ("free", "business", "plus", "trial", "unknown"),
            ("domestic", "foreign", "remote", "unknown"),
        ):
            values = {"plan": plan, "destination": region}
            before, after = evaluate(old, values), evaluate(new, values)
            expected = (
                yes if plan in ("business", "plus") and region == "domestic" else no
            )
            if after != expected or (after != before) != (
                (plan, region) == ("plus", "domestic")
            ):
                raise ValueError("incorrect behavior")
            rows.append([path, plan, region, before, after])
    return rows
