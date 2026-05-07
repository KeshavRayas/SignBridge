import json
import shutil
from datetime import datetime
from pathlib import Path

import numpy as np


SRC_DIR = Path("dataset")
DST_DIR = Path("ai/datasets")


def safe_copy_dataset(src: Path, dst: Path) -> None:
    if not src.exists():
        raise FileNotFoundError("dataset/ not found")

    tmp = dst.with_name(dst.name + "_tmp")
    if tmp.exists():
        shutil.rmtree(tmp)

    shutil.copytree(src, tmp)

    if not any(tmp.rglob("landmarks.npy")):
        raise RuntimeError("Copy failed: no landmarks found in temp")

    if dst.exists():
        shutil.rmtree(dst)
    tmp.rename(dst)

    print("Migration complete. Verify before deleting source dataset/")


def convert_sample(landmarks_path: Path) -> bool:
    try:
        data = np.load(landmarks_path).astype(np.float32)
    except Exception as exc:
        print(f"Skipping corrupted file: {landmarks_path} ({exc})")
        return False

    if data.shape[0] != 30:
        print(f"Skipping wrong length: {landmarks_path} {data.shape}")
        return False

    if data.shape == (30, 63):
        data = np.concatenate(
            [data, np.zeros((30, 63), dtype=np.float32)],
            axis=1,
        )
    elif data.shape == (30, 126):
        data = data.astype(np.float32)
    else:
        print(f"Skipping unexpected shape: {landmarks_path} {data.shape}")
        return False

    np.save(landmarks_path, data)

    valid_frames = int((np.linalg.norm(data, axis=1) > 1e-6).sum())
    print(f"Processed: {landmarks_path} -> shape {data.shape}")

    sample_dir = landmarks_path.parent
    label_path = sample_dir / "label.txt"
    word = sample_dir.parent.name.upper()
    with open(label_path, "w", encoding="utf-8") as f:
        f.write(word)

    meta_path = sample_dir / "meta.json"
    meta = {"valid_frames": valid_frames}
    if meta_path.exists():
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
            meta["timestamp"] = existing.get(
                "timestamp",
                datetime.now().isoformat(timespec="seconds"),
            )
        except Exception:
            meta["timestamp"] = datetime.now().isoformat(timespec="seconds")
    else:
        meta["timestamp"] = datetime.now().isoformat(timespec="seconds")

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    return True


def main() -> None:
    safe_copy_dataset(SRC_DIR, DST_DIR)
    processed = 0
    skipped = 0

    for landmarks_path in DST_DIR.rglob("landmarks.npy"):
        if convert_sample(landmarks_path):
            processed += 1
        else:
            skipped += 1

    print("\nSummary:")
    print(f"Processed: {processed}")
    print(f"Skipped: {skipped}")


if __name__ == "__main__":
    main()
