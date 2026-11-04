import sys
import traceback
from pathlib import Path
import logging
import time
import uuid
from typing import Dict, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from ..services.vision_service import VisionService
from ai.language.builder import SentenceBuilder

router = APIRouter()
logger = logging.getLogger(__name__)


class FrameMessage(BaseModel):
    frame: str
    timestamp: Optional[float] = None


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.vision_services: Dict[str, VisionService] = {}
        self.sentence_builders: Dict[str, SentenceBuilder] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        # A reconnect can reuse the same client_id; drop the stale connection
        # so its MediaPipe instances and partial sentence do not leak.
        if client_id in self.active_connections:
            self.disconnect(client_id)

        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.vision_services[client_id] = VisionService()
        self.sentence_builders[client_id] = SentenceBuilder()
        logger.info(f"Client {client_id} connected")

    def disconnect(self, client_id: str, websocket: WebSocket | None = None):
        # A replaced socket can disconnect after a newer one took over the same
        # client_id; only clean up state that still belongs to this socket.
        if websocket is not None and self.active_connections.get(client_id) is not websocket:
            return

        if client_id in self.active_connections:
            del self.active_connections[client_id]
        if client_id in self.vision_services:
            self.vision_services[client_id].close()
            del self.vision_services[client_id]
            logger.info(f"Client {client_id} disconnected")
        self.sentence_builders.pop(client_id, None)

    async def send_response(self, client_id: str, message: dict):
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_json(message)


manager = ConnectionManager()


@router.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket, client_id: Optional[str] = None):
    client_id = client_id or f"anon-{uuid.uuid4().hex[:8]}"
    await manager.connect(websocket, client_id)
    try:
        while True:
            data = await websocket.receive_json()
            frame_b64 = data.get("frame", "")

            if not frame_b64:
                await manager.send_response(client_id, {
                    "type": "commit",
                    "sign": "UNKNOWN",
                    "confidence": 0.0,
                    "sentence": ""
                })
                continue

            try:
                vision = manager.vision_services[client_id]
                builder = manager.sentence_builders[client_id]
                jpeg_bytes = VisionService.decode_frame_b64(frame_b64)
                result = vision.process_frame(jpeg_bytes)
                emotion = vision.emotion or "neutral"
                intent = vision.intent
                current_time = time.time()

                if result is None:
                    await manager.send_response(client_id, {
                        "type": "commit",
                        "sign": "DETECTING",
                        "confidence": 0.0,
                        "sentence": "",
                        "emotion": emotion,
                        "intent": intent or "neutral",
                    })
                    continue

                sign = result["sign"]
                confidence = result["confidence"]

                commit_result = builder.update(
                    sign, confidence, emotion, intent, current_time
                )

                if commit_result:
                    await manager.send_response(client_id, {
                        **commit_result,
                        "sign": sign,
                        "confidence": confidence,
                        "emotion": commit_result.get("emotion") or "neutral",
                        "intent": commit_result.get("intent") or "neutral",
                    })

                if builder.should_finalize(current_time):
                    finalize_result = builder.finalize(current_time)
                    if finalize_result:
                        finalize_result["emotion"] = (
                            finalize_result.get("emotion") or "neutral"
                        )
                        finalize_result["intent"] = (
                            finalize_result.get("intent") or "neutral"
                        )
                        await manager.send_response(client_id, finalize_result)
            except Exception as e:
                print("\n=== INFERENCE ERROR ===")
                print(f"Exception: {e}")
                traceback.print_exc()
                print("=======================\n")

                await manager.send_response(client_id, {
                    "type": "commit",
                    "sign": "ERROR",
                    "confidence": 0.0,
                    "sentence": "Processing error",
                    "emotion": "neutral",
                    "intent": "neutral"
                })
    except WebSocketDisconnect:
        manager.disconnect(client_id, websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(client_id, websocket)
