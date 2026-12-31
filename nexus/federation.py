"""Confidential OIDC code client. Only operator-pinned HTTPS endpoints are contacted."""

import base64
import hashlib
import json
import os
import secrets
import time
from typing import Annotated
from urllib.parse import urlencode, urlsplit
from uuid import UUID

import jwt
from pydantic import Field, model_validator

from nexus.api import Config, Strict

Name = Annotated[str, Field(min_length=1, max_length=96, pattern=r"^[^\x00-\x1f]+$")]
SecretName = Annotated[str, Field(pattern="^NEXUS_[A-Z0-9_]{1,80}$")]


def secure_url(value):
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or url.query
        or url.fragment
        or "\\" in value
        or any(c.isspace() for c in value)
    ):
        raise ValueError("Pinned HTTPS endpoint required")
    return value


class GitHubApp(Strict):
    app_id: int = Field(gt=0, strict=True)
    installation_id: int | None = Field(default=None, gt=0, strict=True)
    slug: str = Field(pattern="^[a-z0-9][a-z0-9-]{0,79}$")
    environment: Name
    interval: int = Field(default=300, ge=60, le=3600)


class ReviewSource(Strict):
    proposal: UUID
    customer: str = Field(pattern=r"^cus_[a-zA-Z0-9_-]{1,64}$")


class Site(Config):
    review_sources: list[ReviewSource] = Field(default_factory=list, max_length=5)
    github_app: GitHubApp | None = None

    @model_validator(mode="after")
    def pin(self):
        if self.review_sources and (
            not self.policy
            or any(
                len({getattr(x, key) for x in self.review_sources})
                != len(self.review_sources)
                for key in ("proposal", "customer")
            )
        ):
            raise ValueError(
                "Distinct shadow proposals and targets require a provisioned policy"
            )
        if self.github_app and (not self.github or self.github.token_env):
            raise ValueError("App requires pinned source without static token")
        return self

    workspace_name: Name
    project_name: Name
    environment_name: Name
    engine_prefix: SecretName
    grants: dict = Field(default_factory=dict, max_length=0)


class Realm(Strict):
    slug: str = Field(pattern="^[a-z0-9-]{1,48}$")
    tenant: UUID
    name: Name
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    client_id: Name
    secret_env: SecretName
    scim_hash: str = Field(pattern="^[a-f0-9]{64}$")
    owner_subject: str = Field(min_length=1, max_length=255)
    mfa_acr: Name
    sites: tuple[Site, ...] = ()

    @model_validator(mode="after")
    def check(self):
        for url in (
            self.issuer,
            self.authorization_endpoint,
            self.token_endpoint,
            self.jwks_uri,
        ):
            secure_url(url)
        if any(site.scope.tenant != self.tenant for site in self.sites):
            raise ValueError("Scope mismatch")
        return self


class Managed(Strict):
    origin: str
    realms: tuple[Realm, ...] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def distinct(self):
        if urlsplit(secure_url(self.origin)).path:
            raise ValueError("Expected HTTPS origin")
        for key in ("tenant", "slug", "scim_hash", "secret_env"):
            if len({getattr(r, key) for r in self.realms}) != len(self.realms):
                raise ValueError("Duplicate connection")
        if any(
            r.secret_env
            in {
                "NEXUS_SIGNING_HEX",
                "NEXUS_DSN",
                "NEXUS_CONFIG",
                "NEXUS_MANAGED_CONFIG",
            }
            or r.secret_env.endswith(("_WORKFLO_TOKEN", "_HANDRAIL_TOKEN"))
            for r in self.realms
        ):
            raise ValueError("Dedicated OIDC credential required")
        sites = [s for r in self.realms for s in r.sites]
        if len({s.binding_id for s in sites}) != len(sites):
            raise ValueError("Duplicate webhook route")
        if len({s.engine_prefix for s in sites}) != len(sites) or len(
            {(s.scope.tenant, s.scope.environment) for s in sites}
        ) != len(sites):
            raise ValueError("Duplicate engine or scope")
        return self


def hashed(value):
    return hashlib.sha256(value.encode()).hexdigest()


def challenge(value):
    return (
        base64.urlsafe_b64encode(hashlib.sha256(value.encode()).digest())
        .decode()
        .rstrip("=")
    )


def authorize(realm, redirect, state, nonce, verifier, step):
    params = {
        "response_type": "code",
        "scope": "openid",
        "client_id": realm.client_id,
        "redirect_uri": redirect,
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge(verifier),
        "code_challenge_method": "S256",
    }
    if step:
        params.update(prompt="login", max_age="0", acr_values=realm.mfa_acr)
    return realm.authorization_endpoint + "?" + urlencode(params)


async def receive(client, method, url, **kwargs):
    async with client.stream(
        method, url, follow_redirects=False, timeout=6, **kwargs
    ) as resp:
        if resp.status_code != 200:
            raise ValueError
        data = bytearray()
        async for part in resp.aiter_bytes():
            if len(data) + len(part) > 131072:
                raise ValueError
            data.extend(part)
    result = json.loads(data)
    if not isinstance(result, dict):
        raise TypeError
    return result


async def exchange(client, realm, redirect, code, attempt):
    response = await receive(
        client,
        "POST",
        realm.token_endpoint,
        auth=(realm.client_id, os.environ[realm.secret_env]),
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect,
            "code_verifier": attempt["verifier"],
        },
    )
    token = response["id_token"]
    if not isinstance(token, str) or len(token) > 16384:
        raise ValueError
    header = jwt.get_unverified_header(token)
    kid = header["kid"]
    if (
        not isinstance(kid, str)
        or not kid
        or header["alg"] != "RS256"
        or "crit" in header
    ):
        raise ValueError
    # Read a fresh set on each single-use callback. Never use token-supplied URLs.
    keys = (await receive(client, "GET", realm.jwks_uri))["keys"]
    if not isinstance(keys, list) or len(keys) > 32:
        raise ValueError
    (key,) = [
        k
        for k in keys
        if isinstance(k, dict)
        and k.get("kid") == kid
        and k.get("kty") == "RSA"
        and k.get("use", "sig") == "sig"
        and k.get("alg", "RS256") == "RS256"
    ]
    public = jwt.PyJWK.from_dict(key, algorithm="RS256").key
    if public.key_size < 2048:
        raise ValueError
    claims = jwt.decode(
        token,
        public,
        algorithms=["RS256"],
        audience=realm.client_id,
        issuer=realm.issuer,
        options={
            "strict_aud": True,
            "require": ["iss", "sub", "aud", "exp", "iat", "nonce"],
        },
    )
    if (
        not secrets.compare_digest(claims["nonce"], attempt["nonce"])
        or claims.get("azp", realm.client_id) != realm.client_id
        or not isinstance(claims["sub"], str)
        or not 1 <= len(claims["sub"]) <= 255
        or claims["sub"].strip() != claims["sub"]
        or "\x00" in claims["sub"]
        or type(claims["iat"]) is not int
        or type(claims["exp"]) is not int
        or not 0 <= time.time() - claims["iat"] < 300
    ):
        raise ValueError
    auth_time = claims.get("auth_time")
    strong = (
        claims.get("acr") == realm.mfa_acr
        and isinstance(claims.get("amr"), list)
        and "mfa" in claims["amr"]
        and type(auth_time) is int
        and auth_time <= claims["iat"]
        and 0 <= time.time() - auth_time < 300
    )
    return (
        claims["sub"],
        min(claims["exp"], int(time.time()) + 3600),
        auth_time + 300 if strong else None,
    )
