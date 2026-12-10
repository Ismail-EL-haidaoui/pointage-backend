import json
import asyncio
from datetime import datetime, timezone
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.models.access_log import AccessLog
from app.models.alert import Alert
from app.models.enroll_session import EnrollSession
from app.mqtt.client import mqtt_client

_loop = None


def set_event_loop(loop):
    global _loop
    _loop = loop


def handle_message(topic: str, payload: bytes):
    asyncio.run_coroutine_threadsafe(_dispatch(topic, payload), _loop)


async def _dispatch(topic: str, payload: bytes):
    try:
        data = json.loads(payload.decode())
    except Exception:
        print(f"[MQTT] Invalid JSON on topic {topic}")
        return

    if topic.endswith("/identify"):
        await _handle_identify(data)
    elif topic.endswith("/enroll/status"):
        await _handle_enroll_status(data)
    elif topic.endswith("/gallery/state"):
        await _handle_gallery_state(data)
    elif topic.endswith("/status"):
        from app.routers.live import broadcast
        broadcast({
            "type": "pi_status",
            "status": data.get("status", "unknown"),
            "ts": datetime.now(timezone.utc).isoformat(),
        })
        print(f"[MQTT] Device status: {data}")


async def _handle_identify(data: dict):
    req_id = data.get("req_id")
    user_id = data.get("user_id")  # None if unknown
    score = data.get("score")

    async with AsyncSessionLocal() as db:
        decision = "unknown"
        name = "Unknown"
        category = "unknown"

        if user_id:
            user = await db.get(User, user_id)
            if user:
                name = user.name
                category = user.category
                decision = "authorized" if user.status == "active" else "forbidden"
            else:
                decision = "unknown"
                user_id = None

        log = AccessLog(
            user_id=user_id,
            decision=decision,
            score=score,
            req_id=req_id,
            ts=datetime.now(timezone.utc),
        )
        db.add(log)
        await db.flush()

        if decision in ("forbidden", "unknown"):
            alert = Alert(log_id=log.id, type=decision)
            db.add(alert)

        await db.commit()

    from app.routers.live import broadcast
    broadcast({
        "type": "identify",
        "decision": decision,
        "user_id": user_id,
        "name": name,
        "category": category,
        "score": score,
        "req_id": req_id,
        "ts": datetime.now(timezone.utc).isoformat(),
    })
    mqtt_client.publish_decision(req_id, decision, name, category)
    print(f"[MQTT] Identify: user={user_id}, decision={decision}, score={score}")


async def _handle_enroll_status(data: dict):
    session_id = data.get("session")
    state = data.get("state")  # 'capturing' | 'done' | 'failed'
    count = data.get("embeddings_count", 0)  # Pi sends "embeddings_count"

    async with AsyncSessionLocal() as db:
        session = await db.get(EnrollSession, session_id)
        if not session:
            print(f"[MQTT] Enroll status for unknown session {session_id}")
            return

        session.state = state
        session.embeddings_count = count
        if state in ("done", "failed"):
            session.ended_at = datetime.now(timezone.utc)
        await db.commit()
        from app.routers.live import broadcast
        broadcast({
            "type": "enroll_status",
            "session": session_id,
            "state": state,
            "embeddings_count": count,
            "ts": datetime.now(timezone.utc).isoformat(),
        })

        # Mark user as enrolled when done — get user_id from the session record
        if state == "done":
            user = await db.get(User, session.user_id)
            if user:
                user.face_enrolled = 1
                await db.commit()
                print(f"[MQTT] Enroll done — user={session.user_id}  embeddings={count}")


async def _handle_gallery_state(data: dict):
    enrolled_ids = data.get("enrolled_ids", [])
    model_version = data.get("model_version", "")
    from app.routers.live import broadcast
    broadcast({
        "type": "gallery_state",
        "enrolled_ids": enrolled_ids,
        "count": len(enrolled_ids),
        "ts": datetime.now(timezone.utc).isoformat(),
    })
    print(
        f"[MQTT] Gallery state from Pi: {len(enrolled_ids)} users enrolled, model={model_version}"
    )
