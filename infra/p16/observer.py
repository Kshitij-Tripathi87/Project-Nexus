"""Private Lambda. Only observes the pinned synthetic function."""

import base64
import hashlib
import json
import os
import re
import time
import uuid
import boto3
from botocore.exceptions import ClientError

PACKAGE = "8052cc2b9bbe6342ecbb30e7efd1f1ee3739cf9384b545b53df9125a32924989"
SOURCE = "sha256:791c2cecaa97853bbb19d5b7ba9d577598abbfccf0b571b946e1b06d343d810f"
CASES = [
    ("pro", "active", "priority"),
    ("enterprise", "active", "priority"),
    ("free", "active", "standard"),
    ("pro", "trial", "standard"),
    ("pro", "cancelled", "standard"),
    ("enterprise", "trial", "standard"),
    ("enterprise", "cancelled", "standard"),
    ("unknown", "active", None),
]


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def observe():
    client = boto3.client("lambda")
    arn = os.environ["TARGET"]
    c = client.get_function_configuration(FunctionName=arn)
    if (
        c["FunctionArn"] != arn
        or c["State"] != "Active"
        or c["Version"] != "1"
        or base64.b64decode(c["CodeSha256"]).hex() != PACKAGE
        or c["Handler"] != "lambda_entry.handler"
        or c["Runtime"] != "python3.12"
        or c.get("Layers")
        or c.get("VpcConfig")
        or c.get("Environment", {}).get("Variables")
    ):
        return "drift", None
    results = []
    cases = [
        (
            {"op": "health"},
            {
                "service": "support-tier",
                "status": "ok",
                "digest": SOURCE,
                "version": "1",
            },
        )
    ]
    for plan, state, tier in CASES:
        response = (
            {"support_tier": tier, "digest": SOURCE, "version": "1"}
            if tier
            else {"error": "invalid_subscription"}
        )
        cases.append(({"plan": plan, "state": state}, response))
    for event, expected in cases:
        r = client.invoke(FunctionName=arn, Payload=encode(event))
        actual = json.loads(r["Payload"].read(4096))
        if (
            r.get("FunctionError")
            or r["StatusCode"] != 200
            or r.get("ExecutedVersion") != "1"
            or actual != expected
        ):
            return "drift", None
        results.append([event, actual, r["ResponseMetadata"]["RequestId"]])
    return "matched", hashlib.sha256(encode(results)).hexdigest()


def handler(event, context):
    scope = event.get("subject", "heartbeat")
    if scope != "heartbeat" and not re.fullmatch("sha256:[a-f0-9]{64}", scope):
        raise ValueError("Invalid subject")
    db = boto3.client("dynamodb")
    table = os.environ["TABLE"]
    key = {"scope": {"S": "stage"}}
    old = db.get_item(TableName=table, Key=key, ConsistentRead=True).get("Item", {})
    seq = int(old.get("seq", {"N": "0"})["N"])
    now = int(time.time())
    try:
        state, report = observe()
    except Exception:
        state, report = "unavailable", None
    gen = old.get("generation", {}).get("S")
    if (
        not gen
        or state != "matched"
        or old["state"]["S"] != "matched"
        or now - int(old["stamp"]["N"]) >= 180
    ):
        gen = uuid.uuid4().hex
    body = dict(
        subject=scope,
        purpose="nexus.stage.kms.v1",
        observed=now,
        generation=gen,
        result=state,
        report=report,
        sequence=seq + 1,
        package=PACKAGE,
        target=os.environ["TARGET"],
        key=os.environ["KEY"],
    )
    sig = boto3.client("kms").sign(
        KeyId=body["key"],
        SigningAlgorithm="ECDSA_SHA_256",
        MessageType="RAW",
        Message=encode(body),
    )
    receipt = {**body, "signature": sig["Signature"].hex()}
    item = {
        **key,
        "seq": {"N": str(seq + 1)},
        "generation": {"S": gen},
        "stamp": {"N": str(now)},
        "state": {"S": state},
        "receipt": {"S": encode(receipt).decode()},
    }
    try:
        db.put_item(
            TableName=table,
            Item=item,
            ConditionExpression="attribute_not_exists(#seq) OR #seq=:old",
            ExpressionAttributeNames={"#seq": "seq"},
            ExpressionAttributeValues={":old": {"N": str(seq)}},
        )
    except ClientError:
        raise
    return receipt
