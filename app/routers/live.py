import asyncio
import json
from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from app.core.security import decode_token

router = APIRouter(prefix='/live', tags=['live'])

_clients: set[asyncio.Queue] = set()


def broadcast(event: dict):
    dead = set()
    for q in _clients:
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            dead.add(q)
    _clients.difference_update(dead)


@router.get('/stream')
async def stream(token: str = Query(...)):
    payload = decode_token(token)
    if not payload:
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail='Invalid token')

    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    _clients.add(queue)

    async def generator():
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=25)
                    yield f'data: {json.dumps(event)}\n\n'
                except asyncio.TimeoutError:
                    yield ': ping\n\n'
        except asyncio.CancelledError:
            pass
        finally:
            _clients.discard(queue)

    return StreamingResponse(
        generator(),
        media_type='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )
