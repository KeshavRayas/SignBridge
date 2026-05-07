import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).parent.parent))

from ai.training.model import SignLanguageLSTM
from ai.training.preprocess import fingertip_dists, normalize_frame


def preprocess(data: np.ndarray) -> torch.Tensor:
    frames = []
    for i in range(30):
        frame = normalize_frame(data[i].copy())
        ft = fingertip_dists(frame)
        flat = frame.reshape(-1)
        frames.append(np.concatenate([flat, ft]))
    stacked = np.stack(frames, axis=0).astype(np.float32)
    return torch.from_numpy(stacked).float().unsqueeze(0)


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    ckpt = torch.load("models/best_model.pt", map_location=device)
    model = SignLanguageLSTM(
        input_size=ckpt["input_size"],
        num_classes=len(ckpt["classes"]),
    ).to(device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    idx_to_label = {i: c for i, c in enumerate(ckpt["classes"])}

    root = Path("test_samples")
    if not root.exists():
        print("test_samples folder not found")
        sys.exit(1)

    samples = []
    for class_dir in sorted([p for p in root.iterdir() if p.is_dir()]):
        true_label = class_dir.name
        for sample_dir in sorted([p for p in class_dir.iterdir() if p.is_dir()]):
            npy_path = sample_dir / "landmarks.npy"
            if npy_path.exists():
                samples.append((true_label, npy_path))

    if not samples:
        print("No samples found in test_samples")
        sys.exit(1)

    total = 0
    correct = 0
    per_class_total = {}
    per_class_correct = {}
    confusion = {}
    correct_confs = []
    incorrect_confs = []

    with torch.no_grad():
        for true_label, npy_path in samples:
            data = np.load(npy_path)
            assert data.shape == (30, 42, 3), f"Bad shape: {data.shape}"

            input_tensor = preprocess(data).to(device)
            logits = model(input_tensor)
            probs = torch.softmax(logits, dim=1)
            conf = probs.max().item()
            pred_idx = int(probs.argmax(dim=1).item())
            pred_label = idx_to_label[pred_idx]

            total += 1
            per_class_total[true_label] = per_class_total.get(true_label, 0) + 1
            if pred_label == true_label:
                correct += 1
                per_class_correct[true_label] = per_class_correct.get(true_label, 0) + 1
                correct_confs.append(conf)
                status = "OK"
            else:
                incorrect_confs.append(conf)
                status = "ERR"
                confusion.setdefault(true_label, {})[pred_label] = (
                    confusion.get(true_label, {}).get(pred_label, 0) + 1
                )

            sample_name = npy_path.parent.name
            print(
                f"{sample_name:<15} | True: {true_label:<6} | Pred: {pred_label:<6} | Conf: {conf:.2f} {status}"
            )

    accuracy = 100.0 * correct / total if total else 0.0
    print(f"\nAccuracy: {accuracy:.2f}% ({correct}/{total})")

    print("\nPer-class accuracy:")
    for cls in sorted(per_class_total.keys()):
        cls_total = per_class_total[cls]
        cls_correct = per_class_correct.get(cls, 0)
        cls_acc = 100.0 * cls_correct / cls_total if cls_total else 0.0
        print(f"{cls}: {cls_acc:.1f}% ({cls_correct}/{cls_total})")

    print("\nConfusion:")
    if confusion:
        for true_label in sorted(confusion.keys()):
            for pred_label, count in sorted(confusion[true_label].items()):
                print(f"{true_label} -> {pred_label} ({count})")
    else:
        print("None")

    avg_correct = sum(correct_confs) / len(correct_confs) if correct_confs else 0.0
    avg_incorrect = sum(incorrect_confs) / len(incorrect_confs) if incorrect_confs else 0.0
    print("\nConfidence analysis:")
    print(f"Correct avg: {avg_correct:.2f}")
    print(f"Incorrect avg: {avg_incorrect:.2f}")

    confused_pairs = []
    for true_label, preds in confusion.items():
        for pred_label, count in preds.items():
            confused_pairs.append((count, true_label, pred_label))
    confused_pairs.sort(reverse=True)

    print("\nRecommendations:")
    if confused_pairs:
        top = confused_pairs[0]
        print(f"- Most confused: {top[1]} -> {top[2]} ({top[0]} samples)")
        print(f"- Collect more data for: {top[1]}")
    else:
        print("- No confusion observed; expand test set to confirm")

    threshold = 0.6
    if avg_incorrect >= threshold:
        print(f"- Model is overconfident on errors; consider raising threshold above {threshold}")
    elif avg_correct < threshold:
        print(f"- Model confidence is low; consider lowering threshold below {threshold}")
    else:
        print(f"- Threshold {threshold} looks reasonable")


if __name__ == "__main__":
    main()
