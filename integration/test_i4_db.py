"""Exercise the preserved I4 storage and replay gate with signed test vectors."""

import json
import os
from datetime import datetime
from uuid import uuid4

import asyncpg
import pytest

from nexus.control import Conflict, Coordinator, Scope


@pytest.mark.asyncio
async def test_receipt_scope_and_qa():
    if not os.getenv("NEXUS_TEST_DSN"):
        pytest.skip("Use integration/run_pg.py --nexus")
    pytest.importorskip("workflo_schema")
    from integration.test_isolation import example, fixture, stamp

    scope = Scope(*(uuid4() for _ in range(4)))
    binding = uuid4()
    async with asyncpg.create_pool(
        os.environ["NEXUS_TEST_DSN"], min_size=1, max_size=3
    ) as pool:
        c = Coordinator(pool, scope, uuid4(), (), bound=binding)
        async with c.transaction() as db:
            await db.execute(
                "INSERT INTO nexus.bindings VALUES($1,$2,$3,$4,$5,'{}','test',NULL)",
                scope.tenant,
                binding,
                scope.workspace,
                scope.project,
                scope.environment,
            )
            ids = [uuid4() for _ in range(4)]
            for mid in ids:
                await db.execute(
                    "INSERT INTO nexus.missions(tenant,id,binding,request_key,intent,version,state) VALUES($1,$2,$3,$4,'fixture',1,'observed')",
                    scope.tenant,
                    mid,
                    binding,
                    str(mid),
                )
        a, b, rejected, failed = ids
        pins, key, payload = example()
        now = datetime.fromisoformat(stamp(15))
        raw = json.dumps(fixture(key, payload)).encode()
        with pytest.raises(Conflict):
            await c.verify_isolation_receipt(rejected, b"{", pins, now)
        await c.verify_isolation_receipt(a, raw, pins, now)
        with pytest.raises(Conflict):
            await c.verify_isolation_receipt(b, raw, pins, now)
        with pytest.raises(Conflict):
            await c.advance_code_verified(a)
        payload["receipt_id"] = pins.receipt_id + "-failed"
        payload["outcome"]["qa_verdict"] = "fail"
        await c.verify_isolation_receipt(
            failed,
            json.dumps(fixture(key, payload)).encode(),
            pins.model_copy(update={"receipt_id": payload["receipt_id"]}),
            now,
        )
        for mid in ids:
            await c.record_qa_evidence(mid, "sha256:" + "a" * 64, "pass")
        assert await c.advance_code_verified(a)
        for mid in ids:
            with pytest.raises(Conflict):
                await c.advance_code_verified(mid)
