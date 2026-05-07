import sys
import torch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ai.inference.model import SignBridgeModel

print("Testing SignBridge Model...")
model = SignBridgeModel(num_classes=25)
print(f"Model created with {model.count_parameters()} parameters")

dummy_input = torch.randn(1, 30, 42, 3)
output = model(dummy_input)
print(f"Output shape: {output.shape}")

print("\nTesting Sentence Builder...")
sys.path.insert(0, str(Path(__file__).parent / "apps" / "api"))
from app.services.sentence_builder import SentenceBuilder

builder = SentenceBuilder()
assert builder.build("HELLO") == "Hello."
assert builder.build("HELP") == "I need help."
print("Sentence builder test passed!")

print("\n✅ All core tests passed!")
