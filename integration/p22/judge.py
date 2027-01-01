"""Independent finite-domain oracle. No eval, imports from the indexed repo or execution."""

import ast
import hashlib
import itertools
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nexus.audit import parse
from nexus.canonical import digest, encode
from nexus.engineering import signed

FILES = {
    "fees.py": "60009db70004cace732db5e9673c358e23e380889d2058ffc01f0e2fc2f5c8e5",
    "checkout.py": "ec4fdbe8c9d241a8eb0c8bf3bcaf530b01dca70787f7f185f3c91f05d40accb3",
    "labels.py": "423a83798a8caf31f8193f44d48470e2b259f46e4baa81b9c98606e6cb4a4557",
}


def rule(text):
    tree = ast.parse(text)
    template = ast.parse(
        '"""Published delivery fee policy."""\ndef shipping_fee(plan, destination):\n return None'
    )
    if (
        len(tree.body) != 2
        or not isinstance(tree.body[1], ast.FunctionDef)
        or len(tree.body[1].body) != 1
        or not isinstance(tree.body[1].body[0], ast.Return)
    ):
        raise ValueError("unexpected structure")
    ret = tree.body[1].body[0]
    expr = ret.value
    ret.value = ast.Constant(None)
    if ast.dump(tree) != ast.dump(template) or not isinstance(expr, ast.IfExp):
        raise ValueError("function shape changed")
    if (
        not isinstance(expr.test, ast.BoolOp)
        or not isinstance(expr.test.op, ast.And)
        or len(expr.test.values) != 2
    ):
        raise ValueError("unexpected condition")
    conditions = {}
    for term in expr.test.values:
        if (
            not isinstance(term, ast.Compare)
            or not isinstance(term.left, ast.Name)
            or len(term.ops) != 1
        ):
            raise ValueError("invalid predicate")
        value = ast.literal_eval(term.comparators[0])
        if isinstance(term.ops[0], ast.Eq) and type(value) is str:
            value = (value,)
        elif not (
            isinstance(term.ops[0], ast.In)
            and type(value) is tuple
            and all(type(x) is str for x in value)
        ):
            raise ValueError("invalid operator")
        conditions[term.left.id] = value
    if set(conditions) != {"plan", "destination"}:
        raise ValueError("predicate scope")
    if not set(conditions["plan"]) <= {"free", "business", "trial", "plus"} or not set(
        conditions["destination"]
    ) <= {"domestic", "foreign", "remote"}:
        raise ValueError("unrecognized predicate value")
    return lambda plan, region: ast.literal_eval(
        expr.body
        if plan in conditions["plan"] and region in conditions["destination"]
        else expr.orelse
    )


def check(body):
    if body["report"].get("root") == "synthetic/benefits":
        from integration.p24.oracle import check as verify_benefits

        return verify_benefits(body)
    report = body["report"]
    if (
        report["files"] != FILES
        or report["root"] != "synthetic/dispatch"
        or report["execution_allowed"] is not False
        or report["external_inference"] is not False
    ):
        raise ValueError("scope")
    (change,) = report["changes"]
    original, source = change["original"], change["source"]
    if (
        change["file"] != "fees.py"
        or hashlib.sha256(original.encode()).hexdigest() != FILES["fees.py"]
        or hashlib.sha256(source.encode()).hexdigest() != change["candidate"]
    ):
        raise ValueError("source drift")
    before, after = rule(original), rule(source)
    rows = []
    for plan, region in itertools.product(
        ("free", "plus", "business", "trial"), ("domestic", "foreign", "remote")
    ):
        expected = (
            "waived"
            if region == "domestic" and plan in {"plus", "business"}
            else "charged"
        )
        old, new = before(plan, region), after(plan, region)
        if new != expected or (old != new) != ((plan, region) == ("plus", "domestic")):
            raise ValueError("regression")
        rows.append([plan, region, old, new])
    return rows


if __name__ == "__main__":
    doc = parse(sys.stdin.read())
    body = signed(doc, bytes.fromhex(sys.argv[1]))
    key = Ed25519PrivateKey.from_private_bytes(Path(sys.argv[2]).read_bytes())
    review = {"purpose": "static-qa.v1", "proposal": digest(doc), "rows": check(body)}
    print(
        encode({"body": review, "signature": key.sign(encode(review).encode()).hex()})
    )
