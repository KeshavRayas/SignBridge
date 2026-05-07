import os
from pathlib import Path
from typing import Optional

class Settings:
    def __init__(self):
        self.API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
        self.API_PORT: int = int(os.getenv("API_PORT", "8000"))
        self.DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
        self.CORS_ORIGINS: list = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        
        self.MODEL_PATH: Path = Path(os.getenv(
            "MODEL_PATH",
            str(Path(__file__).parent.parent.parent / "ai" / "inference" / "signbridge_model.pth")
        ))
        
        self.PIPER_MODEL_PATH: Optional[Path] = None
        piper_path = os.getenv("PIPER_MODEL_PATH")
        if piper_path:
            self.PIPER_MODEL_PATH = Path(piper_path)
        
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
        self.WEBSOCKET_PING_INTERVAL: int = int(os.getenv("WS_PING_INTERVAL", "20"))
        self.WEBSOCKET_PING_TIMEOUT: int = int(os.getenv("WS_PING_TIMEOUT", "20"))

settings = Settings()
