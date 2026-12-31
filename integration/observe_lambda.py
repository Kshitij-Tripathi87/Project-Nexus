"""Read-only acquisition utility for a separately administered staging observer.

Use with its own IAM permissions for GetFunction, InvokeFunction, GetPolicy,
GetFunctionUrlConfig, ListEventSourceMappings, ListRolePolicies and
ListAttachedRolePolicies. Do not use a deployment identity for production.
"""

import argparse
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from integration.external_staging import CASES, verify

REGION = "ap-south-1"


def main():
    import boto3
    from botocore.exceptions import ClientError

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name")
    p.add_argument("version")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if not args.name.startswith("nexus-p14-staging-") or not args.version.isdecimal():
        p.error("Use a published P14 staging version")
    args.output.mkdir(mode=0o700)
    lam = boto3.client("lambda", region_name=REGION)
    iam = boto3.client("iam")
    ids = {"FunctionName": args.name, "Qualifier": args.version}
    response = lam.get_function(**ids)
    c = response["Configuration"]
    role = c["Role"].split("/")[-1]
    with urllib.request.urlopen(response["Code"]["Location"], timeout=20) as stream:
        raw = stream.read(100_001)
    (args.output / "p14-observed.zip").write_bytes(raw)

    def absent(method, **kwargs):
        try:
            method(**kwargs)
        except ClientError as error:
            if error.response["Error"]["Code"] == "ResourceNotFoundException":
                return True
            raise
        return False

    security = {
        "attached": iam.list_attached_role_policies(RoleName=role)["AttachedPolicies"],
        "inline": iam.list_role_policies(RoleName=role)["PolicyNames"],
        "version_policy_absent": absent(lam.get_policy, **ids),
        "function_url_absent": absent(
            lam.get_function_url_config, FunctionName=args.name
        ),
        "event_sources": lam.list_event_source_mappings(FunctionName=args.name)[
            "EventSourceMappings"
        ],
    }
    observations = []
    for event, _ in CASES:
        r = lam.invoke(
            **ids, InvocationType="RequestResponse", Payload=json.dumps(event).encode()
        )
        observations.append(
            {
                "event": event,
                "status": r["StatusCode"],
                "error": r.get("FunctionError"),
                "version": r.get("ExecutedVersion"),
                "payload": r["Payload"].read(4096).decode(),
                "request_id": r.get("ResponseMetadata", {}).get("RequestId"),
            }
        )
    config = {
        k: c.get(k)
        for k in (
            "FunctionArn",
            "Version",
            "CodeSha256",
            "State",
            "Runtime",
            "Handler",
            "Role",
            "LastModified",
            "MemorySize",
            "Timeout",
            "Environment",
            "VpcConfig",
            "Layers",
        )
    }
    (args.output / "p14-external.json").write_text(
        json.dumps(
            {
                "config": config,
                "security": security,
                "observations": observations,
                "observed": datetime.now(UTC).isoformat(),
            }
        )
    )
    print(json.dumps(verify(args.output)))


if __name__ == "__main__":
    main()
