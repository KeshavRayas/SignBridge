# AGENTS.md - SignBridge

## Commands

```powershell
# MONOREPO UNIFIED DEV (Recommended)
bun run dev

# Individual services (fallback/emergency)
bun run dev:web    # Frontend only (Next.js on :3000)
bun run dev:api    # Backend only (Uvicorn on :8000)

# Backend setup (Windows/PowerShell)
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt  # torch CPU auto-selected on Windows

# Frontend setup
cd apps/web
bun install

# Emergency recovery (PowerShell)
.\scripts\start_dev.ps1

# Training
cd apps/api
.\venv\Scripts\python.exe ..\ai\training\train.py
```

## Architecture

**Monorepo:** `apps/web` (Next.js), `apps/api` (FastAPI), `ai/` (PyTorch models)

**Python imports:** Backend uses `sys.path.insert(0, "..")` to import `ai.*` modules. Always set `$env:PYTHONPATH = ".."` before running scripts from `apps/api/`.

**Model:** `ai/inference/model.py` - SignBridgeModel with GAT+Transformer. 305k params. Input: `(batch, 30, 42, 3)` landmarks. Output: 25 sign classes.

**WebSocket:** `apps/api/app/routes/ws.py` - `/ws/live` endpoint expects `{"landmarks": [[[x,y,z],...],...]}` (30 frames × 21 joints × 3 coords). Returns `{"sign", "confidence", "sentence"}`.

**WebSocket backend:** Uses `uvicorn[standard]` for full WebSocket support. Install: `pip install -r requirements.txt`

**Monorepo dev orchestration:** Root `package.json` with `concurrently` manages both services. Run `bun run dev` from monorepo root. Ctrl+C stops both. Use `--kill-others-on-fail` so one crash terminates the other.

**Frontend hooks:** `useMediaPipe.ts` imports from CDN URL (dynamic import). `useWebSocket.ts` handles reconnect with 3s interval, max 5 attempts.

## Windows/PowerShell Quirks

- Use `.\venv\Scripts\Activate.ps1` not `source venv/bin/activate`
- Use `;` to chain commands, NOT `&&`
- Python exec: `.\venv\Scripts\python.exe script.py` (not `python script.py`)
- No `torch-geometric` on Windows (falls back to adjacency matrix in model)
- `scikit-learn==1.4.2` required (newer versions break imports)

## Dataset Format

`ai/datasets/<SIGN>/<sample_ID>/` contains:
- `landmarks.npy` - shape `(30, 42, 3)`
- `label.txt` - sign name (e.g., "HELLO")

Generate test data: `python scripts/generate_test_data.py`

## Model Types (CRITICAL)

**Two separate models exist - import the right one:**
- `ai/training/model.py` → `SignLanguageLSTM` (LSTM-based, used in training/inference scripts)
- `ai/inference/model.py` → `SignBridgeModel` (GAT+Transformer, used in FastAPI backend)

**Common mistake:** Importing wrong model class causes shape mismatches.

## Checkpoint Loading (CRITICAL)

Always derive input_size from saved weights, NOT from checkpoint metadata:

```python
ckpt = torch.load("path/to/model.pt")
state = ckpt["model_state"]
if "lstm.weight_ih_l0" in state:
    input_size = state["lstm.weight_ih_l0"].shape[1]  # Derive from weights
else:
    input_size = ckpt.get("input_size", 255)  # Fallback
```

**Why:** Checkpoint metadata can be stale/hardcoded wrong (see train_model.py line 120).

## Common Pitfalls

- **Import errors:** Set `PYTHONPATH=..` before running Python from `apps/api/`
- **sklearn breaks:** Pin to `1.4.2` on Windows
- **Frontend build fails:** MediaPipe import typed as `https://...` URL - handled by `src/types/mediapipe.d.ts`
- **WebSocket 404:** Ensure backend running and URL is `ws://localhost:8000/ws/live?client_id=test`
- **Model size mismatch:** Checkpoint expects different input_size than model was initialized with → derive from weights
- **Training saves wrong metadata:** Always use `model.lstm.input_size`, not hardcoded values
