import sys
from pathlib import Path
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, confusion_matrix
import numpy as np
import logging
from typing import Dict

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ai.training.dataset import SignLanguageDataset, create_dataloaders
from ai.inference.model import SignBridgeModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Evaluator:
    def __init__(
        self,
        model: SignBridgeModel,
        val_loader: DataLoader,
        device: torch.device,
        label_map: Dict
    ):
        self.model = model.to(device)
        self.val_loader = val_loader
        self.device = device
        self.label_map = label_map
        self.idx_to_label = {v: k for k, v in label_map.items()}

    def evaluate(self) -> dict:
        self.model.eval()
        all_preds = []
        all_targets = []
        total_loss = 0.0
        criterion = torch.nn.CrossEntropyLoss()
        
        with torch.no_grad():
            for data, target in self.val_loader:
                data, target = data.to(self.device), target.to(self.device)
                output = self.model(data)
                loss = criterion(output, target)
                total_loss += loss.item()
                
                probs = F.softmax(output, dim=1)
                _, predicted = output.max(1)
                
                all_preds.extend(predicted.cpu().numpy())
                all_targets.extend(target.cpu().numpy())
        
        all_preds = np.array(all_preds)
        all_targets = np.array(all_targets)
        
        accuracy = (all_preds == all_targets).mean() * 100
        
        labels = [self.idx_to_label[i] for i in range(len(self.label_map))]
        report = classification_report(
            all_targets, all_preds, target_names=labels, zero_division=0
        )
        
        cm = confusion_matrix(all_targets, all_preds, labels=range(len(labels)))
        
        return {
            "accuracy": accuracy,
            "loss": total_loss / len(self.val_loader),
            "report": report,
            "confusion_matrix": cm,
            "predictions": all_preds,
            "targets": all_targets
        }

    def print_results(self, results: dict):
        logger.info(f"Accuracy: {results['accuracy']:.2f}%")
        logger.info(f"Loss: {results['loss']:.4f}")
        logger.info(f"\nClassification Report:\n{results['report']}")
        logger.info(f"\nConfusion Matrix:\n{results['confusion_matrix']}")

    def save_confusion_matrix(self, results: dict, output_path: str = "outputs/confusion_matrix.png"):
        import matplotlib.pyplot as plt
        
        cm = results["confusion_matrix"]
        labels = [self.idx_to_label[i] for i in range(len(self.label_map))]
        
        plt.figure(figsize=(12, 10))
        plt.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
        plt.title("Confusion Matrix")
        plt.colorbar()
        
        tick_marks = np.arange(len(labels))
        plt.xticks(tick_marks, labels, rotation=45, ha="right")
        plt.yticks(tick_marks, labels)
        
        plt.tight_layout()
        plt.ylabel("True label")
        plt.xlabel("Predicted label")
        
        Path(output_path).parent.mkdir(exist_ok=True)
        plt.savefig(output_path)
        plt.close()
        logger.info(f"Confusion matrix saved to {output_path}")


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    _, val_loader, label_map = create_dataloaders(data_dir="datasets", batch_size=32)
    
    model = SignBridgeModel(num_classes=len(label_map))
    checkpoint_path = Path("checkpoints/best_model.pth")
    
    if checkpoint_path.exists():
        checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
        model.load_state_dict(checkpoint["model_state_dict"])
        logger.info(f"Loaded model from {checkpoint_path}")
    else:
        logger.warning("No checkpoint found, using untrained model")
    
    evaluator = Evaluator(model, val_loader, device, label_map)
    results = evaluator.evaluate()
    evaluator.print_results(results)
    evaluator.save_confusion_matrix(results)


if __name__ == "__main__":
    main()
