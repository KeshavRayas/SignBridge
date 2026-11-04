import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import torch

from ai.language.builder import SentenceBuilder
from ai.training.model import SignLanguageLSTM

print("Testing SignLanguageLSTM...")
model = SignLanguageLSTM(input_size=255, num_classes=6)
output = model(torch.randn(1, 30, 255))
print(f"Output shape: {output.shape}")
assert output.shape == (1, 6)

print("\nTesting SentenceBuilder...")
builder = SentenceBuilder()
result = None
for i in range(7):
    result = builder.update("HELLO", 0.95, "happy", "urgent", 100.0 + i)
if result is None:
    sys.exit("Expected a commit")

print(result["sentence"])
print("\nAll core tests passed!")
