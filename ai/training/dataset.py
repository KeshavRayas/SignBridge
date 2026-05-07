import os
from pathlib import Path
from typing import Optional

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset, Subset

from ai.training.preprocess import compute_velocity, fingertip_dists, normalize_frame


class SignLanguageDataset(Dataset):
    def __init__(self, data_dir: str, transform: Optional[callable] = None, train: bool = True):
        self.data_dir = Path(data_dir)
        self.transform = transform
        self.train = train
        self.samples = []
        self.labels = []
        self.classes = sorted([d.name for d in self.data_dir.iterdir() if d.is_dir()])
        self.label_map = {cls_name: idx for idx, cls_name in enumerate(self.classes)}
        
        self._load_dataset()

    def _load_dataset(self):
        for label_dir in self.classes:
            label_path = self.data_dir / label_dir
            if not label_path.is_dir():
                continue

            for sample_dir in sorted(label_path.iterdir()):
                if not sample_dir.is_dir():
                    continue

                landmarks_file = sample_dir / "landmarks.npy"
                if not landmarks_file.exists():
                    continue

                label_file = sample_dir / "label.txt"
                label_name = label_dir
                if label_file.exists():
                    with open(label_file, "r") as f:
                        label_name = f.read().strip() or label_dir

                self.samples.append(str(landmarks_file))
                self.labels.append(self.label_map.get(label_name, self.label_map[label_dir]))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        landmarks_path = self.samples[idx]
        label = self.labels[idx]
        
        landmarks = np.load(landmarks_path)
        assert landmarks.shape == (30, 42, 3), f"Bad shape: {landmarks.shape}"

        normalized_seq = np.zeros_like(landmarks)
        for i in range(30):
            normalized_seq[i] = normalize_frame(landmarks[i].copy())

        velocity = compute_velocity(normalized_seq)

        frames = []
        for i in range(30):
            frame = normalized_seq[i]
            vel = 0.5 * velocity[i].reshape(-1)
            ft = fingertip_dists(frame)
            flat = frame.reshape(-1)
            frames.append(np.concatenate([flat, ft, vel]))

        data = np.stack(frames, axis=0).astype(np.float32)
        if not hasattr(self, "_printed_shape"):
            print(data.shape)
            self._printed_shape = True
        if self.train:
            noise = np.random.normal(0, 0.01, size=data.shape).astype(np.float32)
            data = (data + noise).astype(np.float32)
            if np.random.rand() < 0.3:
                shift = np.random.randint(-2, 3)
                data = np.roll(data, shift, axis=0)
        landmarks = torch.from_numpy(data).float()
        
        if self.transform:
            landmarks = self.transform(landmarks)
        
        return landmarks, label

    @staticmethod
    def collate_fn(batch):
        landmarks = torch.stack([item[0] for item in batch])
        labels = torch.tensor([item[1] for item in batch])
        return landmarks, labels


def create_dataloaders(
    data_dir: str,
    batch_size: int = 32,
    train_split: float = 0.8,
    num_workers: int = 4
) -> tuple[DataLoader, DataLoader, dict]:
    train_dataset_full = SignLanguageDataset(data_dir, train=True)
    val_dataset_full = SignLanguageDataset(data_dir, train=False)

    torch.manual_seed(42)
    
    train_size = int(len(train_dataset_full) * train_split)
    val_size = len(train_dataset_full) - train_size
    indices = torch.randperm(len(train_dataset_full)).tolist()
    train_idx = indices[:train_size]
    val_idx = indices[train_size:]
    train_dataset = Subset(train_dataset_full, train_idx)
    val_dataset = Subset(val_dataset_full, val_idx)
    
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        collate_fn=SignLanguageDataset.collate_fn
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        collate_fn=SignLanguageDataset.collate_fn
    )
    
    return train_loader, val_loader, train_dataset_full.label_map
