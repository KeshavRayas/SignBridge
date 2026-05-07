import sys
from pathlib import Path
import torch
import logging

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ai.inference.model import SignBridgeModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def export_to_torchscript(model: torch.nn.Module, output_path: str, example_input: torch.Tensor = None):
    model.eval()
    
    if example_input is None:
        example_input = torch.randn(1, 30, 42, 3)
    
    try:
        traced_model = torch.jit.trace(model, example_input)
        traced_model.save(output_path)
        logger.info(f"Model exported to TorchScript: {output_path}")
        return True
    except Exception as e:
        logger.error(f"TorchScript export failed: {e}")
        return False


def export_to_onnx(model: torch.nn.Module, output_path: str, example_input: torch.Tensor = None):
    model.eval()
    
    if example_input is None:
        example_input = torch.randn(1, 30, 42, 3)
    
    try:
        torch.onnx.export(
            model,
            example_input,
            output_path,
            input_names=["landmarks"],
            output_names=["logits"],
            dynamic_axes={
                "landmarks": {0: "batch_size"},
                "logits": {0: "batch_size"}
            },
            opset_version=17
        )
        logger.info(f"Model exported to ONNX: {output_path}")
        return True
    except Exception as e:
        logger.error(f"ONNX export failed: {e}")
        return False


def save_checkpoint(model: torch.nn.Module, output_path: str, include_optimizer: bool = False):
    checkpoint = {
        "model_state_dict": model.state_dict(),
        "model_architecture": {
            "num_classes": model.classifier[-1].out_features,
            "hidden_dim": model.hidden_dim,
        }
    }
    
    if include_optimizer:
        checkpoint["optimizer_state_dict"] = model.optimizer.state_dict() if hasattr(model, "optimizer") else None
    
    torch.save(checkpoint, output_path)
    logger.info(f"Checkpoint saved: {output_path}")


def load_for_inference(checkpoint_path: str, device: torch.device = None) -> SignBridgeModel:
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
    
    arch = checkpoint.get("model_architecture", {"num_classes": 25, "hidden_dim": 128})
    model = SignBridgeModel(
        num_classes=arch["num_classes"],
        hidden_dim=arch["hidden_dim"]
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()
    
    logger.info(f"Model loaded from {checkpoint_path} on {device}")
    return model


def main():
    checkpoint_path = Path("checkpoints/best_model.pth")
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)
    
    if not checkpoint_path.exists():
        logger.error(f"Checkpoint not found: {checkpoint_path}")
        return
    
    model = load_for_inference(str(checkpoint_path))
    
    export_to_torchscript(model, str(output_dir / "signbridge_model.pt"))
    export_to_onnx(model, str(output_dir / "signbridge_model.onnx"))
    save_checkpoint(model, str(output_dir / "signbridge_model.pth"))


if __name__ == "__main__":
    main()
