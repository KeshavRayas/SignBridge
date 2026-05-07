import sys
from pathlib import Path
import numpy as np
import torch
import logging
from typing import Optional, Dict

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from ai.inference.pipeline import ModelPipeline, preprocess as pipeline_preprocess

logger = logging.getLogger(__name__)


class ModelService:
    """Thin wrapper around canonical ai.inference.pipeline for backward compat."""

    def __init__(self, model_path: Optional[str] = None):
        self.pipeline = ModelPipeline.get_instance(model_path)
        self.is_loaded = True

    async def load_model(self):
        pass

    @staticmethod
    def preprocess(sequence: torch.Tensor) -> torch.Tensor:
        seq = sequence.cpu().numpy()
        if seq.shape[1] == 21:
            padded = np.zeros((30, 42, 3), dtype=np.float32)
            padded[:, :21, :] = seq
            seq = padded
        return pipeline_preprocess(seq)

    async def predict(self, landmarks: torch.Tensor) -> Dict:
        seq = landmarks.cpu().numpy()
        if seq.shape[1] == 21:
            padded = np.zeros((30, 42, 3), dtype=np.float32)
            padded[:, :21, :] = seq
            seq = padded
        return self.pipeline.predict(seq)
