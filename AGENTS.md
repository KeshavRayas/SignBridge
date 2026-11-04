# AGENTS.md - SignBridge

## Commands

```powershell
# Start both (monorepo root)
bun run dev

# Individual services
bun run dev:web    # Next.js on :3000
bun run dev:api    # Uvicorn on :8000

# Backend setup
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Frontend setup
cd apps/web
bun install

# Training (from repo root)
.\apps\api\venv\Scripts\python.exe scripts\train_model.py

# Emergency recovery
.\scripts\start_dev.ps1
```

## Architecture

**Monorepo:** `apps/web` (Next.js 16), `apps/api` (FastAPI), `ai/` (PyTorch models), `models/` (checkpoints)

**Pipeline:** Browser → JPEG frames → WebSocket → FastAPI → VisionService (MediaPipe server-side) → Model → SentenceBuilder → TTS

**How sign recognition works (end-to-end):**
- `ConnectionManager` creates a **per-client** `VisionService` + `SentenceBuilder` keyed by `client_id`; the browser generates a UUID per tab
- `VisionService.process_frame()` decodes base64 JPEG → runs `MediaPipeProcessor.extract()` → produces `(42,3)` wrist-relative landmarks (zeros if no hand)
- Also runs `EmotionDetector.update()` every 3rd frame (FaceMesh) and `IntentDetector.infer()` from the index-fingertip velocity
- Accumulates 30 frames in a deque buffer. When full, calls `ModelPipeline.predict()` on the buffer
- `predict()` runs `preprocess()`: normalizes each frame → `compute_velocity()` (smoothed diffs) → `fingertip_dists()` (normalized fingertip separations) → concatenates into `(30,255)` tensor → unsqueezes to `(1,30,255)`
- The `(1,30,255)` tensor feeds `SignLanguageLSTM` (2-layer, 192 hidden) → classifier → sign + confidence
- `SentenceBuilder` (`ai/language/builder.py`) stabilizes predictions via streak tracking (min 5), release gating (prevents same-gesture repeats), and cooldown/freeze windows. Commits build phrases; idle timeout (2.5s) triggers finalization. `finalize()` carries the last committed emotion/intent.

**Emotion & Intent detection** (`ai/emotion/`):
- `EmotionDetector` uses MediaPipe FaceMesh, calibrates baseline from first 10 frames (mouth corner y, mouth width, eyebrow y), then scores 3 emotions geometrically:
  - **happy**: mouth corner rise ×0.7 + mouth width increase ×0.3
  - **sad**: mouth corner drop + eyebrow raise
  - **angry**: eyebrow compression (lowered) + tight lips
- State machine with temporal confirmation (0.3s) and confidence margin (0.08) before switching
- `IntentDetector` infers **polite** (slow hand velocity) vs **urgent** (fast) using adaptive thresholds from baseline
- `infer_stream.py` runs emotion every frame; `VisionService` runs it every 3rd frame with `auto_calibrate=True` (no interactive smile step)

**Two model files — usage is counterintuitive:**
- `ai/inference/model.py` → `SignBridgeModel` (GAT+Transformer) — experimental; only the legacy `ai/training/train.py` imports it
- `ai/training/model.py` → `SignLanguageLSTM` (LSTM) — used by the **live inference** pipeline and `scripts/train_model.py`
- Importing the wrong model causes shape mismatches

**WebSocket** (`/ws/live?client_id=...`):
- Input: `{"frame": "data:image/jpeg;base64,..."}` (base64 JPEG, not raw landmarks)
- Output: `{"type":"commit","sign","confidence","sentence","emotion","intent"}` and `{"type":"finalize","sentence","timestamp","emotion","intent"}`
- Missing `client_id` gets a generated `anon-*` id; each client owns its builder and MediaPipe instances

**Checkpoint loading:** `scripts/train_model.py` saves `model_state`, `input_size`, and `classes`, and `pipeline.py` reads them directly. For older checkpoints without those keys, derive `input_size` from the weights:
```python
state = torch.load("path.pt")["model_state"]
input_size = state["lstm.weight_ih_l0"].shape[1]  # weights are truth
```

## Frontend

- MediaPipe runs **server-side** (`apps/api/app/services/vision_service.py`). No `useMediaPipe.ts` hook exists.
- Key hooks: `useRealtimeBridge.ts` (orchestrator, generates a UUID `client_id` per tab), `useSpeech.ts`, `useSpeechEnhancement.ts`
- `useWebSocket.ts` and `useEmotion.ts` are currently unused leftovers
- `@/*` → `./src/*`, Tailwind CSS v4 + shadcn/ui (base-nova style), `NEXT_PUBLIC_WS_URL` in `.env.local`
- Build: `bun run build` / `cd apps/web && bun run build`

## Windows/PowerShell

- `.\venv\Scripts\Activate.ps1`; chain with `;` not `&&`
- No `torch-geometric` on Windows (adjacency matrix fallback in `GraphAttentionBlock`)
- Requirements at `scikit-learn>=1.5.0`; downgrade to 1.4.2 if sklearn imports break

## Dataset

`ai/datasets/<SIGN>/<sample_ID>/` contains `landmarks.npy` (30,42,3) + `label.txt`
Generate test data: `.\apps\api\venv\Scripts\python.exe scripts\generate_test_data.py`

## Test Scripts

Run from the repo root (scripts add the repo root to `sys.path`):
```powershell
.\apps\api\venv\Scripts\python.exe scripts\test_integration.py
.\apps\api\venv\Scripts\python.exe scripts\quick_test.py
# requires the API running on :8000
.\apps\api\venv\Scripts\python.exe scripts\test_websocket.py
```
`test_websocket.py` sends a base64 JPEG `{"frame":...}` and asserts the response contains `emotion`/`intent`.

## Important Scripts

All run from repo root with PYTHONPATH set:

| Script | Purpose |
|---|---|
| `scripts/infer_stream.py` | Full real-time webcam inference with OpenCV overlay. Runs MediaPipe + LSTM + emotion + sentence builder in a single standalone loop. Press `r` to reset buffer, `c` to recalibrate emotion, `d` for debug overlay. 572 lines. |
| `scripts/infer.py <landmarks.npy>` | Batch inference on a single `.npy` file using SignLanguageLSTM |
| `scripts/collect_data.py` | Webcam-based data collection. Captures `(30,42,3)` sequences to `ai/datasets/`. Press `R` to record, `N` next word, `Q` quit. |
| `scripts/train_model.ps1` / `scripts/train_model.py` | Standalone training pipeline — trains SignLanguageLSTM (not SignBridgeModel). Saves `models/best_model.pt` + `models/labels.json`. 6 classes. |
| `scripts/generate_test_data.py` | Generates synthetic `(30,42,3)` `.npy` samples for testing |
| `scripts/start_dev.ps1` | Emergency parallel start of both services via PowerShell jobs |
| `scripts/setup.ps1` | Full environment setup: venv, pip install, bun install, dir creation |
