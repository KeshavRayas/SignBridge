# SignBridge - Real-Time AI Sign Language Translator

Hackathon-winning real-time sign language translation using Graph Neural Networks + Transformers.

## Architecture

```
signbridge/
├── apps/
│   ├── web/          # Next.js frontend with MediaPipe WASM
│   └── api/          # FastAPI backend with WebSocket
├── ai/
│   ├── inference/    # PyTorch GAT+Transformer model
│   ├── training/     # Training pipeline
│   └── datasets/     # Training data
├── packages/
│   └── shared/       # Shared types/utils
├── docker/           # Container configs
├── scripts/          # Utility scripts
└── notebooks/        # Jupyter notebooks
```

## Pipeline

MediaPipe WASM (browser landmarks) → WebSocket → FastAPI → GAT + Transformer → Sign Prediction → Sentence Builder → TTS

## Quick Start

### Backend
```bash
cd apps/api
pip install -r requirements.txt
python -m app.main
```

### Frontend
```bash
cd apps/web
bun install
bun run dev
```

### Docker
```bash
docker-compose -f docker/docker-compose.yml up
```

## Features

- Real-time hand landmark extraction in browser
- Graph Attention Network + Transformer model
- WebSocket streaming (<150ms latency)
- 25 sign classes with sentence building
- Reconnect-safe WebSocket client
- Piper TTS integration
- ROCm compatible for AMD GPUs

## Model

- Input: (batch, 30 frames, 21 joints, 3 coords)
- Architecture: 2×GAT layers → Positional Embedding → 2×Transformer Encoder → MLP Classifier
- Output: 25 sign classes
- PyTorch Geometric support with adjacency fallback

## Training

```bash
cd ai/training
python train.py
python evaluate.py
python export_model.py
```

## License

MIT
