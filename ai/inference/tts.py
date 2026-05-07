import subprocess
import os
import tempfile
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class PiperTTS:
    def __init__(self, model_path: Optional[str] = None, piper_binary: Optional[str] = None):
        self.model_path = model_path or str(Path(__file__).parent / "piper_models" / "en_US-amy-medium.onnx")
        self.piper_binary = piper_binary or "piper"
        self.temp_dir = tempfile.gettempdir()

    def synthesize(self, text: str) -> Optional[str]:
        if not text or text.strip() == "":
            return None
        
        try:
            output_path = os.path.join(self.temp_dir, f"tts_{abs(hash(text))}.wav")
            
            if not os.path.exists(self.model_path):
                logger.warning(f"Piper model not found at {self.model_path}")
                return None
            
            process = subprocess.run(
                [self.piper_binary, "-m", self.model_path, "-f", output_path],
                input=text.encode(),
                capture_output=True,
                timeout=5
            )
            
            if process.returncode == 0 and os.path.exists(output_path):
                return output_path
            else:
                logger.error(f"Piper TTS failed: {process.stderr.decode()}")
                return None
        except Exception as e:
            logger.error(f"TTS error: {e}")
            return None

    def get_audio_url(self, text: str) -> Optional[str]:
        path = self.synthesize(text)
        if path:
            return f"/audio/{os.path.basename(path)}"
        return None
