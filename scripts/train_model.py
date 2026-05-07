import json
import os
import random
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Subset

sys.path.insert(0, str(Path(__file__).parent.parent))

from ai.training.dataset import SignLanguageDataset
from ai.training.model import SignLanguageLSTM


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def evaluate(model: nn.Module, loader: torch.utils.data.DataLoader, device: torch.device) -> float:
    model.eval()
    correct = 0
    total = 0
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            out = model(x)
            preds = out.argmax(dim=1)
            correct += (preds == y).sum().item()
            total += y.size(0)
    if total == 0:
        return 0.0
    return 100.0 * correct / total


def train():
    set_seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    train_dataset_full = SignLanguageDataset("ai/datasets", train=True)
    val_dataset_full = SignLanguageDataset("ai/datasets", train=False)
    indices = list(range(len(train_dataset_full)))
    train_idx, val_idx = train_test_split(
        indices,
        test_size=0.2,
        stratify=train_dataset_full.labels,
        random_state=42,
    )

    train_dataset = Subset(train_dataset_full, train_idx)
    val_dataset = Subset(val_dataset_full, val_idx)
    train_loader = DataLoader(
        train_dataset,
        batch_size=8,
        shuffle=True,
        num_workers=0,
        collate_fn=SignLanguageDataset.collate_fn,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=8,
        shuffle=False,
        num_workers=0,
        collate_fn=SignLanguageDataset.collate_fn,
    )

    model = SignLanguageLSTM(num_classes=6).to(device)
    weights = torch.ones(len(train_dataset_full.classes), device=device)
    for idx, cls in enumerate(train_dataset_full.classes):
        if cls == "NO":
            weights[idx] = 1.7
    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = optim.Adam(model.parameters(), lr=1e-3)

    os.makedirs("models", exist_ok=True)
    label_data = {
        "label_map": train_dataset_full.label_map,
        "idx_to_label": {v: k for k, v in train_dataset_full.label_map.items()},
    }
    with open("models/labels.json", "w") as f:
        json.dump(label_data, f, indent=2)

    best_val_acc = 0.0
    patience = 5
    wait = 0
    num_epochs = 35

    for epoch in range(1, num_epochs + 1):
        model.train()
        running_loss = 0.0

        for x, y in train_loader:
            x, y = x.to(device), y.to(device)

            optimizer.zero_grad()
            outputs = model(x)
            loss = criterion(outputs, y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            running_loss += loss.item()

        avg_loss = running_loss / max(1, len(train_loader))
        val_acc = evaluate(model, val_loader, device)

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            wait = 0
            torch.save(
                    {
                        "model_state": model.state_dict(),
                        "input_size": model.lstm.input_size,
                        "classes": train_dataset_full.classes,
                    },
                    "models/best_model.pt",
                )
        else:
            wait += 1
            if wait >= patience:
                print(f"Early stopping triggered at epoch {epoch}")
                break

        print(f"Epoch {epoch} | Loss: {avg_loss:.2f} | Val Acc: {val_acc:.1f}%")

    print(f"Best Validation Accuracy: {best_val_acc:.2f}%")


if __name__ == "__main__":
    train()
