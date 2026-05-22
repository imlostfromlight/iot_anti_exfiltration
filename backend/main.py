import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from mqtt_handler import MQTTHandler
from routers import sensors, devices, alerts, network, camera
import simulator

websocket_clients: set[WebSocket] = set()
mqtt_handler: MQTTHandler | None = None


async def broadcast(message: dict):
    dead = set()
    for ws in websocket_clients:
        try:
            await ws.send_json(message)
        except Exception:
            dead.add(ws)
    websocket_clients.difference_update(dead)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    loop = asyncio.get_event_loop()
    global mqtt_handler
    mqtt_handler = MQTTHandler(broadcast_callback=broadcast, loop=loop)
    mqtt_handler.start()
    app.state.mqtt_handler = mqtt_handler
    yield
    mqtt_handler.stop()


app = FastAPI(title="IoT Safe Monitor", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sensors.router, prefix="/api/sensors", tags=["sensors"])
app.include_router(devices.router, prefix="/api/devices", tags=["devices"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["alerts"])
app.include_router(network.router, prefix="/api/network", tags=["network"])
app.include_router(simulator.router, prefix="/api/simulate", tags=["simulator"])
app.include_router(camera.router, prefix="/api/cameras", tags=["cameras"])


@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()
    websocket_clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_clients.discard(websocket)


@app.get("/api/health")
def health():
    return {"status": "ok"}
