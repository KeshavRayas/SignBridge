import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).parent.parent))

from ai.training.model import SignLanguageLSTM
from ai.training.preprocess import compute_velocity, fingertip_dists, normalize_frame


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/infer.py path/to/landmarks.npy")
        sys.exit(1)

    sample_path = sys.argv[1]
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    threshold = 0.7

    data = np.load(sample_path)
    assert data.shape == (30, 42, 3), f"Bad shape: {data.shape}"

    normalized_seq = np.zeros_like(data)
    for i in range(30):
        normalized_seq[i] = normalize_frame(data[i].copy())

    velocity = compute_velocity(normalized_seq)

    frames = []
    for i in range(30):
        frame = normalized_seq[i]
        vel = 0.5 * velocity[i].reshape(-1)
        ft = fingertip_dists(frame)
        flat = frame.reshape(-1)
        frames.append(np.concatenate([flat, ft, vel]))

    data = np.stack(frames, axis=0).astype(np.float32)
    print("Feature shape:", data.shape)
    data = torch.from_numpy(data).float().reshape(1, 30, 255)

    ckpt = torch.load("models/best_model.pt", map_location=device)
    state = ckpt["model_state"]
    if "lstm.weight_ih_l0" in state:
        saved_input_size = state["lstm.weight_ih_l0"].shape[1]
    else:
        saved_input_size = ckpt.get("input_size", 255)

    model = SignLanguageLSTM(
        input_size=saved_input_size,
        num_classes=len(ckpt["classes"]),
    ).to(device)
    model.load_state_dict(state)
    model.eval()

    import inspect
    print("Model file:", inspect.getfile(SignLanguageLSTM))
    print("Input size from weights:", saved_input_size)
    print("Model input size:", model.lstm.input_size)

    idx_to_label = {i: c for i, c in enumerate(ckpt["classes"])}

    with torch.no_grad():
        logits = model(data.to(device))
        probs = torch.softmax(logits, dim=1)
        conf = probs.max().item()
        pred_idx = int(probs.argmax(dim=1).item())

    if conf < threshold:
        print(f"Predicted: {idx_to_label[pred_idx]} (Low confidence: {conf:.2f})")
    else:
        print(f"Predicted: {idx_to_label[pred_idx]} ({conf:.2f})")


if __name__ == "__main__":
    main()
