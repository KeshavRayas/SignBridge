import sys
import traceback
from pathlib import Path
import json
import logging
import asyncio
import time
from typing import Dict, Optional

import torch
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
        self.sentence_builder = SentenceBuilder()

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.vision_services[client_id] = VisionService()
        logger.info(f"Client {client_id} connected")

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
        if client_id in self.vision_services:
            self.vision_services[client_id].close()
            del self.vision_services[client_id]
            logger.info(f"Client {client_id} disconnected")

    async def send_response(self, client_id: str, message: dict):
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_json(message)


manager = ConnectionManager()


@router.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket, client_id: str = "default"):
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
                jpeg_bytes = VisionService.decode_frame_b64(frame_b64)
                result = vision.process_frame(jpeg_bytes)

                if result is None:
                    await manager.send_response(client_id, {
                        "type": "commit",
                        "sign": "DETECTING",
                        "confidence": 0.0,
                        "sentence": ""
                    })
                    continue

                sign = result["sign"]
                confidence = result["confidence"]
                current_time = time.time()

                commit_result = manager.sentence_builder.update(
                    sign, confidence, "neutral", "neutral", current_time
                )

                if commit_result:
                    await manager.send_response(client_id, {
                        "type": "commit",
                        "sign": sign,
                        "confidence": confidence,
                        "sentence": commit_result.get("sentence", ""),
                        "emotion": commit_result.get("emotion"),
                        "intent": commit_result.get("intent")
                    })

                if manager.sentence_builder.should_finalize(current_time):
                    finalize_result = manager.sentence_builder.finalize(current_time)
                    if finalize_result:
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
        manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(client_id)
