import base64
import time
from collections import deque

import cv2
import numpy as np

from ai.emotion import EmotionDetector, IntentDetector
from ai.inference.pipeline import MediaPipeProcessor, ModelPipeline


class VisionService:
    """Per-connection vision + inference.

    Owns one MediaPipe Hands instance, one FaceMesh instance (via
    EmotionDetector), one IntentDetector and one frame buffer. Everything is
    per-connection so two browser tabs cannot corrupt each other's state.
    """

    # FaceMesh is much more expensive than Hands; 3 frames (~3 Hz at 10 FPS)
    # is enough for emotion smoothing while keeping the socket responsive.
    EMOTION_STRIDE = 3

    def __init__(self):
        self.mp = MediaPipeProcessor()
        self.emotion_detector = EmotionDetector(
            debug_mode=False, auto_calibrate=True
        )
        self.intent_detector = IntentDetector()
        self.buffer: deque = deque(maxlen=30)
        self.model = ModelPipeline.get_instance()
        self.frame_count = 0

        self.emotion = "neutral"
        self.emotion_confidence = 0.0
        self.intent = None
        self._prev_hand_position = None

    def process_frame(self, jpeg_bytes: bytes) -> dict | None:
        """Decode JPEG → Hands + FaceMesh → buffer.

        Returns a prediction once the 30-frame buffer is full. The latest
        emotion/intent labels are exposed on the instance so the WebSocket
        layer can include them even before a prediction is ready.
        """
        np_arr = np.frombuffer(jpeg_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            return None

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = self.mp.extract(rgb)
        self.buffer.append(landmarks)
        self.frame_count += 1

        hand_position = landmarks[8].copy() if np.any(landmarks[:21]) else None
        if self._prev_hand_position is not None and hand_position is not None:
            hand_velocity = float(
                np.linalg.norm(hand_position - self._prev_hand_position)
            )
        else:
            hand_velocity = 0.0
        self._prev_hand_position = hand_position

        if self.frame_count % self.EMOTION_STRIDE == 0:
            self.emotion, self.emotion_confidence = self.emotion_detector.update(
                rgb, time.time(), hand_velocity
            )
            if hand_position is not None:
                self.intent = self.intent_detector.infer(hand_velocity)
            else:
                self.intent = None

        if len(self.buffer) == 30:
            result = self.model.predict(np.array(self.buffer))
            result["emotion"] = self.emotion or "neutral"
            result["intent"] = self.intent
            return result

        return None

    def close(self):
        self.mp.close()
        self.emotion_detector.face_mesh.close()

    @staticmethod
    def decode_frame_b64(data_url: str) -> bytes:
        """'data:image/jpeg;base64,...' → raw JPEG bytes."""
        _, b64 = data_url.split(",", 1)
        return base64.b64decode(b64)
