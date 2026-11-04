# SignBridge

Real-time sign language translation in the browser. A webcam feeds hand and
face landmarks to a small PyTorch model, which turns gestures into phrases,
adds emotion/intent context, and speaks the result. Built for a six-sign demo
vocabulary, not production ASL translation.

## What works

- Live webcam capture at ~10 FPS, streamed over a WebSocket
- Server-side MediaPipe Hands (no browser WASM model)
- 30-frame gesture window classified by a 2-layer LSTM
- Sentence building with streak, confidence, cooldown, and release gating
- Per-connection state, so multiple browser tabs do not share a sentence
- Emotion (happy / sad / angry / neutral) from MediaPipe FaceMesh
- Intent (polite / urgent) from hand velocity
- Emotion- and intent-aware speech through the browser's `speechSynthesis`

Recognized signs: **HELLO, HELP, NO, THANKS, WATER, YES**.

## Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16, React 19, Tailwind CSS v4, shadcn/base-ui |
| Realtime | FastAPI + Uvicorn WebSocket at `/ws/live` |
| Vision | MediaPipe Hands + FaceMesh (Python, server-side) |
| Model | PyTorch `SignLanguageLSTM`, checkpoint at `models/best_model.pt` |
| Speech | Browser `SpeechSynthesis` API (Piper TTS exists but is unused) |

## Pipeline

```
WebcamPanel (JPEG, 10 FPS)
        │  ws://localhost:8000/ws/live?client_id=<uuid>
        ▼
FastAPI route (apps/api/app/routes/ws.py)
        │  per-client VisionService + SentenceBuilder
        ▼
MediaPipe Hands ──► (42, 3) landmarks (wrist-relative, 21 per hand slot)
MediaPipe FaceMesh ─► emotion every 3rd frame
Hand velocity ─────► intent
        │
        ▼
30-frame buffer ──► preprocess ──► (1, 30, 255)
        │
        ▼
SignLanguageLSTM ──► sign + confidence
        │
        ▼
SentenceBuilder ──► commit / finalize JSON
        │
        ▼
Transcript UI + speechSynthesis
```

Each processed frame can produce a `commit` message. A committed sign has passed:

- 5 consecutive predictions of the same sign
- confidence ≥ 0.80
- 0.8 s of stable prediction
- 2 s commit freeze and 5 s repeat suppression
- release gating, so holding one sign does not repeat it

After 2.5 s without a commit, the active sentence is finalized.

## Repository layout

```
SignBridge/
├── apps/
│   ├── api/app/            # FastAPI app, WebSocket route, services
│   └── web/                # Next.js dashboard, hooks, realtime components
├── ai/
│   ├── inference/          # MediaPipe + LSTM runtime, legacy GAT model, TTS
│   ├── training/           # dataset/preprocess, LSTM definition, legacy trainer
│   ├── emotion/            # FaceMesh emotion detector + intent detector
│   ├── language/           # SentenceBuilder (streak/cooldown/finalize logic)
│   └── datasets/           # <SIGN>/sample_NNN/landmarks.npy + label.txt
├── models/                 # best_model.pt and labels.json
├── scripts/                # data collection, training, demos, tests
├── docker/                 # container files (not currently maintained)
└── package.json            # root dev scripts
```

## Quick start (Windows)

Prerequisites: Python 3.11, [Bun](https://bun.sh), and a webcam.

```powershell
# From the repository root
.\scripts\setup.ps1
bun run dev
```

`setup.ps1` creates `apps/api/venv`, installs Python and frontend dependencies,
then `bun run dev` starts:

- Next.js on http://localhost:3000
- FastAPI on http://localhost:8000

Open the page, click **Start Camera**, and sign one of the six supported words.

### Manual setup

```powershell
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

cd ../web
bun install
```

Start the API from `apps/api` so `PYTHONPATH` resolves the `ai` package:

```powershell
$env:PYTHONPATH = ".."
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

The frontend reads `NEXT_PUBLIC_WS_URL` from `apps/web/.env.local`:

```
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws/live
```

## WebSocket protocol

Connect to `ws://localhost:8000/ws/live?client_id=<any-id>`. If `client_id` is
omitted the server generates one. Each client gets its own MediaPipe instances,
frame buffer, and `SentenceBuilder`.

Send a base64 data URL:

```json
{ "frame": "data:image/jpeg;base64,..." }
```

Receive commits and finalizations:

```json
{
  "type": "commit",
  "sign": "HELLO",
  "confidence": 0.93,
  "sentence": "Hello,",
  "emotion": "happy",
  "intent": "polite",
  "timestamp": 1778000000.0
}
```

```json
{
  "type": "finalize",
  "sentence": "Hello, water,",
  "emotion": "happy",
  "intent": "polite",
  "timestamp": 1778000002.5
}
```

While the frame buffer is filling, the server sends
`{"type": "commit", "sign": "DETECTING", ...}` messages. The frontend ignores
empty sentences and only speaks finalized ones.

## Model

- Input: `(batch, 30 frames, 255 features)`
- Features per frame: 126 normalized landmarks + 3 fingertip distances + 126 velocity values
- Architecture: 2-layer LSTM, 192 hidden units, linear classifier
- Classes: 6, derived from the checkpoint and `models/labels.json`

`scripts/train_model.py` is the trainer that produced the current checkpoint. It
saves `model_state`, `input_size`, and `classes`, so inference loads the class
list directly from the weights.

Two other model paths are **not** used by the live system:

- `ai/inference/model.py` — GAT + Transformer experiment (READMEs from earlier
  versions describe this as the main model; it is not)
- `ai/training/train.py` — legacy trainer that feeds flat `(30, 255)` tensors to
  the GAT model, which expects `(B, 30, 42, 3)`

## Training and tools

Run these from the repository root. The scripts add the project root to
`sys.path` themselves, so no `PYTHONPATH` is required:

| Script | Purpose |
|---|---|
| `scripts/collect_data.py` | Webcam collection into `ai/datasets/` |
| `scripts/train_model.py` | Train the LSTM and write `models/best_model.pt` |
| `scripts/infer_stream.py` | Standalone OpenCV demo with overlay and live emotion |
| `scripts/infer.py <file.npy>` | Classify a single landmark sequence |
| `scripts/generate_test_data.py` | Synthetic 25-class fixtures for shape tests, not for training the shipped model |

Dataset format: `ai/datasets/<SIGN>/<sample>/landmarks.npy` shaped
`(30, 42, 3)`, plus `label.txt` and `meta.json`.

## Known limitations

- **Small, inconsistent dataset.** There are about 247 sequences across six
  signs. Handedness was not normalized during collection: some samples store
  the active hand in slots `0:21`, others in `21:42`, and some in both. The
  live pipeline only fills `0:21`. This is a train/inference mismatch that
  needs a recollected or normalized dataset and a retrain to fix. The three
  fingertip-distance features also read indices 29/33/37, so they are constant
  zero unless the second hand slot is populated.
- **Geometric emotion.** Emotion is a heuristic over mouth/eyebrow geometry,
  not a trained classifier. In server mode it auto-calibrates with default
  feature directions after ten neutral frames; the standalone demo supports an
  explicit smile-calibration step.
- **No authentication.** `client_id` is caller-supplied and used only to keep
  sessions separate.
- **Docker files are aspirational.** `docker/docker-compose.yml` and the
  Dockerfiles were not kept in sync with the current layout and have not been
  validated.
- **Windows note.** `torch-geometric` is not installed on Windows, so the GAT
  model falls back to a dense adjacency implementation.

## License

MIT
