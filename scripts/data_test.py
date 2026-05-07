import numpy as np
from pathlib import Path

root = Path("ai/datasets")

for word_dir in root.iterdir():
    if not word_dir.is_dir():
        continue
    for sample in word_dir.iterdir():
        data = np.load(sample / "landmarks.npy")
        print(word_dir.name, data.shape)
        break