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
