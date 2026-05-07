# SignBridge - Project Instructions

SignBridge is a real-time AI Sign Language Translator that uses Graph Neural Networks (GAT) and Transformers to translate hand landmarks into text and speech.

## Project Overview

- **Architecture**: Monorepo with a Next.js frontend, FastAPI backend, and PyTorch-based AI model.
- **AI Model**: `SignBridgeModel` combining Graph Attention Networks (for spatial joint relationships) and Transformers (for temporal sequence modeling).
- **Pipeline**: Browser (MediaPipe) -> WebSocket -> FastAPI -> AI Model -> Translation -> TTS.
- **Core Technologies**: Next.js 16, FastAPI, PyTorch, MediaPipe, TailwindCSS, Bun.

## Directory Structure

- `apps/api/`: FastAPI backend and services.
- `apps/web/`: Next.js frontend with MediaPipe integration.
- `ai/inference/`: PyTorch model definitions and TTS services.
- `ai/training/`: Training scripts and dataset utilities.
- `ai/datasets/`: Training and test data stored as `.npy` and `.txt` files.
- `scripts/`: Cross-platform utility scripts for setup and testing.
- `docker/`: Docker Compose and Dockerfile configurations.

## Building and Running

### Prerequisites
- **Python**: 3.10+
- **Node.js**: 18+ (Bun recommended for frontend)
- **Windows**: Use PowerShell.

### Backend (FastAPI)
```powershell
cd apps/api
# Create and activate venv
python -m venv venv
.\venv\Scripts\Activate.ps1
# Install dependencies
pip install -r requirements.txt
# Run the server (Must set PYTHONPATH to project root)
$env:PYTHONPATH = ".."
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend (Next.js)
```powershell
cd apps/web
bun install
bun run dev
```

### Training
```powershell
cd apps/api
$env:PYTHONPATH = ".."
.\venv\Scripts\python.exe ..\ai\training\train.py
```

## Development Conventions

- **Python Pathing**: Always set `PYTHONPATH=..` when running backend services or AI scripts from within subdirectories to ensure cross-module imports work correctly.
- **WebSocket Protocol**: The `/ws/live` endpoint expects a JSON object with `landmarks` (shape `30, 42, 3`). It returns `{"sign", "confidence", "sentence"}`.
- **Model Input**: The AI model expects `(batch, 30, 42, 3)` tensors, where 30 is the frame count and 42 represents 21 joints for two hands (or duplicated landmarks if one hand is used).
- **Windows Support**: `torch-geometric` is not available on Windows. The model includes a fallback adjacency matrix implementation. Use `;` instead of `&&` in PowerShell.
- **Testing**: Use `scripts/test_websocket.py` to verify backend connectivity and `scripts/quick_test.py` for model inference checks.

## Key Files
- `ai/inference/model.py`: Core GAT + Transformer model implementation.
- `apps/api/app/routes/ws.py`: WebSocket handler for real-time stream processing.
- `apps/web/src/hooks/useMediaPipe.ts`: Browser-side landmark extraction.
- `apps/web/src/hooks/useWebSocket.ts`: Client-side WebSocket management with retry logic.
- `STATUS.md`: Detailed implementation status and next steps.
- `AGENTS.md`: Technical guide for AI assistants (redundant once GEMINI.md is complete).
