import base64
from collections import deque

import cv2
import numpy as np

from ai.inference.pipeline import MediaPipeProcessor, ModelPipeline


class VisionService:
    """Per-connection vision + inference.
    Owns one MediaPipe instance (tracking state) + one frame buffer."""

    def __init__(self):
        self.mp = MediaPipeProcessor()
        self.buffer: deque = deque(maxlen=30)
        self.model = ModelPipeline.get_instance()
        self.frame_count = 0

    def process_frame(self, jpeg_bytes: bytes) -> dict | None:
        """Decode JPEG → MediaPipe → buffer. Returns prediction when buffer full."""
        np_arr = np.frombuffer(jpeg_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            return None

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = self.mp.extract(rgb)
        self.buffer.append(landmarks)
        self.frame_count += 1

        if len(self.buffer) == 30:
            result = self.model.predict(np.array(self.buffer))
            return result

        return None

    def close(self):
        self.mp.close()

    @staticmethod
    def decode_frame_b64(data_url: str) -> bytes:
        """'data:image/jpeg;base64,...' → raw JPEG bytes."""
        _, b64 = data_url.split(",", 1)
        return base64.b64decode(b64)
