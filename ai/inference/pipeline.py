import sys
from collections import deque
from pathlib import Path
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ai.training.model import SignLanguageLSTM
from ai.training.preprocess import compute_velocity, fingertip_dists, normalize_frame

mp_hands = mp.solutions.hands


class MediaPipeProcessor:
    """Python MediaPipe Solutions — exact same init + extract as infer_stream.py."""

    def __init__(self, max_num_hands: int = 2, min_detection_confidence: float = 0.5):
        self.hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=0.5,
        )

    def extract(self, rgb_frame: np.ndarray) -> np.ndarray:
        """Single RGB frame → (42,3) wrist-relative landmarks.
        Identical to infer_stream.py lines 479-488.
        Returns zeros if no hand detected.
        Caches raw results for drawing via .last_results."""
        self._last_results = self.hands.process(rgb_frame)
        hand_data = np.zeros((42, 3), dtype=np.float32)
        if self._last_results.multi_hand_landmarks:
            hand = self._last_results.multi_hand_landmarks[0]
            landmarks = np.array(
                [[lm.x, lm.y, lm.z] for lm in hand.landmark], dtype=np.float32
            )
            base = landmarks[0].copy()
            landmarks = landmarks - base
            hand_data[:21] = landmarks
        return hand_data

    @property
    def last_results(self):
        """Raw MediaPipe results from the last extract() call (for drawing/etc)."""
        return getattr(self, '_last_results', None)

    def close(self):
        if hasattr(self, 'hands'):
            self.hands.close()


def preprocess(sequence: np.ndarray) -> torch.Tensor:
    """(30,42,3) → (1,30,255) feature tensor.
    Exact same logic as training dataset + infer_stream.py."""
    normalized_seq = np.zeros_like(sequence)
    for i in range(30):
        normalized_seq[i] = normalize_frame(sequence[i].copy())
    velocity = compute_velocity(normalized_seq)
    frames = []
    for i in range(30):
        frame_data = normalized_seq[i]
        vel = 0.5 * velocity[i].reshape(-1)
        ft = fingertip_dists(frame_data)
        flat = frame_data.reshape(-1)
        frames.append(np.concatenate([flat, ft, vel]))
    data = np.stack(frames, axis=0).astype(np.float32)
    return torch.from_numpy(data).float().unsqueeze(0)


class ModelPipeline:
    """Singleton — model loaded once, shared across all WS connections."""

    _instance: Optional['ModelPipeline'] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, model_path: Optional[str] = None):
        if getattr(self, '_loaded', False):
            return
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        path = model_path or str(
            Path(__file__).parent.parent.parent / "models" / "best_model.pt"
        )
        self._load(path)
        self._loaded = True

    def _load(self, model_path: str):
        ckpt = torch.load(model_path, map_location=self.device, weights_only=True)
        self.idx_to_label = {i: c for i, c in enumerate(ckpt["classes"])}
        self.model = SignLanguageLSTM(
            input_size=ckpt["input_size"],
            num_classes=len(ckpt["classes"]),
        ).to(self.device)
        self.model.load_state_dict(ckpt["model_state"])
        self.model.eval()
        print(f"[PIPELINE] Loaded model: {len(ckpt['classes'])} classes from {model_path}")

    @classmethod
    def get_instance(cls, model_path: Optional[str] = None) -> 'ModelPipeline':
        if cls._instance is None:
            cls._instance = cls(model_path)
        return cls._instance

    def predict(self, sequence: np.ndarray) -> dict:
        """(30,42,3) landmarks → {"sign", "confidence", "sign_idx"}."""
        tensor = preprocess(sequence).to(self.device)
        with torch.no_grad():
            logits = self.model(tensor)
            probs = torch.softmax(logits, dim=1)
            pred_idx = int(probs.argmax(dim=1).item())
            conf = probs[0][pred_idx].item()
            sign = self.idx_to_label.get(pred_idx, "UNKNOWN")
        return {"sign": sign, "confidence": round(conf, 2), "sign_idx": pred_idx}
