import numpy as np
from pathlib import Path
from typing import List

SIGN_CLASSES = [
    "HELLO", "HELP", "WATER", "FOOD", "THANKS", "STOP", "YES", "NO",
    "PLEASE", "SORRY", "LOVE", "GOOD", "BAD", "UNDERSTAND", "KNOW",
    "LEARN", "TEACH", "LISTEN", "SPEAK", "READ", "WRITE", "WORK",
    "PLAY", "EAT", "DRINK"
]

def generate_sample(sign_idx: int, noise_level: float = 0.1) -> np.ndarray:
    landmarks = np.random.randn(30, 42, 3) * noise_level
    
    base_pos = np.array([sign_idx * 0.1, sign_idx * 0.05, 0.0])
    landmarks += base_pos
    
    return landmarks.astype(np.float32)

def create_test_dataset(output_dir: str = "ai/datasets", samples_per_class: int = 10):
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    for sign_idx, sign_name in enumerate(SIGN_CLASSES):
        sign_dir = output_path / sign_name
        sign_dir.mkdir(exist_ok=True)
        
        for sample_idx in range(samples_per_class):
            sample_dir = sign_dir / f"sample_{sample_idx:03d}"
            sample_dir.mkdir(exist_ok=True)
            
            landmarks = generate_sample(sign_idx)
            np.save(sample_dir / "landmarks.npy", landmarks)
            
            with open(sample_dir / "label.txt", "w") as f:
                f.write(sign_name)
            
            print(f"Created {sign_name}/sample_{sample_idx:03d}")
    
    print(f"\nDataset created at {output_dir}")
    print(f"Total samples: {len(SIGN_CLASSES) * samples_per_class}")

if __name__ == "__main__":
    create_test_dataset()
