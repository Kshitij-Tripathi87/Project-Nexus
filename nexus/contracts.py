"""Generate the combined API and mutually exclusive deployment contracts."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

from pydantic import TypeAdapter

from nexus.api import build_api
from nexus.federation import Managed
from nexus.managed import COOKIE, managed_api
from nexus.runtime import Deployment


def contracts():
    api = build_api(
        None,
        SimpleNamespace(
            scope=SimpleNamespace(tenant=None), binding_id=None, policy=None
        ),
        (),
        None,
        {},
    ).openapi()
    managed = managed_api(
        None, SimpleNamespace(realms=[]), {}, None, None, console=False
    ).openapi()
    api["info"]["description"] = (
        "Select either managed sessions or legacy bearer grants at startup. "
        "Only managed deployments serve /identity and /scim. Internal events require legacy mode. "
        "Managed mutations outside SCIM require the exact configured Origin."
    )
    schemas = api["components"]["schemas"]
    for name, schema in managed["components"]["schemas"].items():
        if schemas.setdefault(name, schema) != schema:
            raise ValueError(name)
    api["components"]["securitySchemes"].update(
        {
            "NexusSession": {"type": "apiKey", "in": "cookie", "name": COOKIE},
            "NexusCSRF": {"type": "apiKey", "in": "header", "name": "X-Nexus-CSRF"},
            "DirectoryBearer": {"type": "http", "scheme": "bearer"},
            "GitHubSignature": {
                "type": "apiKey",
                "in": "header",
                "name": "X-Hub-Signature-256",
            },
        }
    )
    api["paths"].update(managed["paths"])
    for path, routes in api["paths"].items():
        for method, operation in routes.items():
            security = {"NexusSession": [], "NexusCSRF": []}
            if path.startswith("/nexus/"):
                operation["security"].append(security)
            elif path.startswith("/hooks/"):
                operation["security"] = [{"GitHubSignature": []}]
            elif path.startswith("/scim/"):
                operation["security"] = [{"DirectoryBearer": []}]
            elif path.startswith("/identity/") and not path.startswith(
                ("/identity/providers", "/identity/login/", "/identity/callback/")
            ):
                if method == "get":
                    del security["NexusCSRF"]
                operation["security"] = [security]
    return {
        "openapi.json": api,
        "deployment.schema.json": TypeAdapter(Deployment | Managed).json_schema(),
    }


if __name__ == "__main__":
    for file, model in contracts().items():
        path = Path(__file__).with_name(file)
        if "--check" in sys.argv:
            if json.loads(path.read_text(encoding="utf8")) != model:
                raise SystemExit(f"Regenerate {file} with python -m nexus.contracts")
        else:
            path.write_text(
                json.dumps(model, indent=2, sort_keys=file != "openapi.json") + "\n",
                encoding="utf8",
                newline="\n",
            )
