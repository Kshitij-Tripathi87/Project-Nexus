import asyncio
import json
from uuid import UUID

from fastapi import Query, Request
from fastapi.responses import StreamingResponse


def install(
    api, prefix, identity, lab, load, config, result, principal, bearer, problem
):
    @api.get(prefix + "/missions/{mid}/code-search")
    async def code_search(
        req: Request,
        mid: UUID,
        q: str = Query(min_length=1, max_length=200),
        g=identity,
    ):
        mission = await load(mid, g)
        if not q.strip():
            raise problem(422, "EMPTY_SEARCH")
        return result(req, await asyncio.to_thread(lab.find, config, mission, q))

    @api.get(prefix + "/missions/{mid}/agent-stream")
    async def stream(
        req: Request,
        mid: UUID,
        after: int = Query(default=0, ge=0, le=2**53 - 1),
        credential=bearer,
        g=identity,
    ):
        await load(mid, g)

        async def updates():
            cursor = after
            for tick in range(45):
                if await req.is_disconnected():
                    return
                try:
                    if principal(req, credential) != g:
                        return
                    mission = await load(mid, g)
                except problem:
                    return
                events = await asyncio.to_thread(lab.events, config, mission, cursor)
                for event in events:
                    cursor = event["id"]
                    yield f"id: {cursor}\ndata: {json.dumps(event)}\n\n"
                if tick % 10 == 0:
                    yield ": connected\n\n"
                await asyncio.sleep(0.2)

        return StreamingResponse(
            updates(),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no"},
        )
