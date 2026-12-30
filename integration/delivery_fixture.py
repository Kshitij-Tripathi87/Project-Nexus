"""Opt-in public read or deterministic GitHub transport. Disposable signing keys only."""

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nexus.delivery import GitHubSource

SHA = "b7d03b14b5482f4b7b4fd31d8f36464d60d323dbbffa88485f1a2920ec329b33"
RUN = 52707839468


class Fixture:
    def __init__(self, monkeypatch, live=False):
        self.builder = Ed25519PrivateKey.generate()
        self.observer = Ed25519PrivateKey.generate()
        self.source = GitHubSource(
            repository="Kshitij-Tripathi87/Project-Nexus"
            if live
            else "example/subscription-service",
            repository_id=1512881290,
            workflow_id=471124616,
            builder=None
            if live
            else self.builder.public_key().public_bytes_raw().hex(),
            observer=None
            if live
            else self.observer.public_key().public_bytes_raw().hex(),
        )
        self.requests = []
        self.conclusion = "success"
        if not live:
            monkeypatch.setattr(
                "nexus.delivery.client",
                lambda: httpx.AsyncClient(
                    base_url="https://api.github.com",
                    transport=httpx.MockTransport(self.reply),
                ),
            )

    def reply(self, req):
        self.requests.append(req.method)
        assert req.method == "GET" and req.url.host == "api.github.com"
        repo = {"id": self.source.repository_id, "full_name": self.source.repository}
        root = "/repos/" + repo["full_name"]
        if req.url.path == root + "/actions/runs/" + str(RUN):
            return httpx.Response(
                200,
                json={
                    "id": RUN,
                    "head_sha": SHA,
                    "run_attempt": 1,
                    "workflow_id": self.source.workflow_id,
                    "repository": repo,
                    "head_repository": repo,
                    "status": "completed",
                    "conclusion": self.conclusion,
                },
            )
        if req.url.path == root + "/commits/" + SHA:
            return httpx.Response(200, json={"sha": SHA})
        if req.url.path == root + "/pulls/7":
            return httpx.Response(
                200,
                json={
                    "number": 7,
                    "head": {"sha": SHA, "repo": repo},
                    "base": {"repo": repo},
                },
            )
        return httpx.Response(404)


class AppFixture(Fixture):
    def __init__(self, monkeypatch):
        import secrets

        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        from nexus.federation import GitHubApp

        super().__init__(monkeypatch)
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.secret = secrets.token_hex(32)
        self.app = GitHubApp(
            app_id=201,
            slug="nexus-observer",
            installation_id=87541,
            environment="staging",
        )
        self.revision = SHA
        self.permission = "read"
        self.suspended = None
        monkeypatch.setenv(
            "NEXUS_RED_APP_PEM",
            self.key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ).decode(),
        )
        monkeypatch.setenv("NEXUS_RED_HOOK_SECRET", self.secret)

    def hook(self):
        import hmac
        import json
        from uuid import uuid4

        data = json.dumps(
            {
                "installation": {"id": 87541},
                "repository": {"id": 1512881290, "full_name": self.source.repository},
                "action": "completed",
            }
        ).encode()
        return data, {
            "X-Hub-Signature-256": "sha256="
            + hmac.digest(self.secret.encode(), data, "sha256").hex(),
            "X-GitHub-Delivery": str(uuid4()),
            "X-GitHub-Event": "workflow_run",
            "Content-Type": "application/json",
        }

    def reply(self, req):
        import json

        import jwt

        from nexus.integrations import PERMISSIONS

        path = req.url.path
        root = "/repos/" + self.source.repository
        assert req.url.host == "api.github.com"
        if path in (root + "/installation", "/app/installations/87541/access_tokens"):
            jwt.decode(
                req.headers["Authorization"].split()[1],
                self.key.public_key(),
                algorithms=["RS256"],
                issuer="201",
            )
            if path.endswith("/installation"):
                assert req.method == "GET"
                return httpx.Response(
                    200,
                    json={
                        "id": 87541,
                        "app_id": 201,
                        "app_slug": "nexus-observer",
                        "suspended_at": self.suspended,
                    },
                )
            assert req.method == "POST" and json.loads(req.content) == {
                "repository_ids": [1512881290],
                "permissions": PERMISSIONS,
            }
            assert set(PERMISSIONS.values()) == {"read"}
            return httpx.Response(
                201,
                json={
                    "repositories": [{"id": 1512881290}],
                    "permissions": {**PERMISSIONS, "actions": self.permission},
                    "token": "fixture-token",
                },
            )
        assert (
            req.headers["Authorization"] == "Bearer fixture-token"
            and req.method == "GET"
        )
        if path == root + "/deployments":
            assert req.url.params["environment"] == "staging"
            return httpx.Response(
                200, json=[{"environment": "staging", "id": 42, "sha": self.revision}]
            )
        if path == root + "/deployments/42/statuses":
            return httpx.Response(200, json=[{"state": "success"}])
        return super().reply(req)
