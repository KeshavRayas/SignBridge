import base64
import json

import asyncio

import cv2
import numpy as np
import websockets


def make_frame() -> str:
    """Tiny blank JPEG as a data URL (no hand, exercises the socket path)."""
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    ok, buffer = cv2.imencode(".jpg", frame)
    assert ok, "Failed to encode test frame"
    return "data:image/jpeg;base64," + base64.b64encode(buffer).decode()


async def test_websocket():
    uri = "ws://localhost:8000/ws/live"
    frame = make_frame()

    async with websockets.connect(uri) as websocket:
        print("Connected to WebSocket")
        for _ in range(5):
            await websocket.send(json.dumps({"frame": frame}))

        response = await asyncio.wait_for(websocket.recv(), timeout=10)
        data = json.loads(response)
        print(f"Received: {data}")

        assert data["type"] in ("commit", "finalize"), "Unexpected message type"
        assert "emotion" in data, "Missing emotion field"
        assert "intent" in data, "Missing intent field"
        print("WebSocket test passed!")


if __name__ == "__main__":
    asyncio.run(test_websocket())
