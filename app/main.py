import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, users, logs, alerts, dashboard, live
from app.mqtt.client import mqtt_client
from app.mqtt import handlers
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    loop = asyncio.get_event_loop()
    handlers.set_event_loop(loop)
    mqtt_client.set_message_handler(handlers.handle_message)
    mqtt_client.connect_async()
    yield
    mqtt_client.disconnect()


app = FastAPI(title="Pointage API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(logs.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)
app.include_router(live.router)


@app.get("/")
def root():
    return {"message": "Pointage API is running"}
