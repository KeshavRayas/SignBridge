import asyncio
import websockets
import json
import numpy as np

async def test_websocket():
    uri = "ws://localhost:8000/ws/live?client_id=test"
    
    async with websockets.connect(uri) as websocket:
        print("Connected to WebSocket")
        
        test_landmarks = np.random.randn(30, 42, 3).tolist()
        
        await websocket.send(json.dumps({"landmarks": test_landmarks}))
        print("Sent test landmarks")
        
        response = await websocket.recv()
        data = json.loads(response)
        print(f"Received: {data}")
        
        assert "sign" in data
        assert "confidence" in data
        assert "sentence" in data
        print("Test passed!")

if __name__ == "__main__":
    asyncio.run(test_websocket())
