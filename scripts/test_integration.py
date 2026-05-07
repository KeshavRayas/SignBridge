import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import torch
import numpy as np
from ai.inference.model import SignBridgeModel

np.set_printoptions(legacy='1.25')

def test_model():
    print("Testing SignBridge Model...")
    
    model = SignBridgeModel(num_classes=25)
    print(f"Model created with {model.count_parameters()} parameters")
    
    dummy_input = torch.randn(1, 30, 42, 3)
    output = model(dummy_input)
    print(f"Output shape: {output.shape}")
    assert output.shape == (1, 25), "Output shape mismatch"
    
    print("Model test passed!")

def test_dataset():
    print("\nTesting Dataset loading...")
    
    from ai.training.dataset import SignLanguageDataset
    
    dataset = SignLanguageDataset("ai/datasets")
    print(f"Dataset size: {len(dataset)} samples")
    assert len(dataset) == 250, "Dataset size mismatch"
    
    sample, label = dataset[0]
    print(f"Sample shape: {sample.shape}, Label: {label}")
    assert sample.shape == (30, 42, 3), "Sample shape mismatch"
    
    print("Dataset test passed!")

def test_sentence_builder():
    print("\nTesting Sentence Builder...")
    
    from apps.api.app.services.sentence_builder import SentenceBuilder
    
    builder = SentenceBuilder()
    
    assert builder.build("HELLO") == "Hello."
    assert builder.build("HELP") == "I need help."
    assert builder.build("WATER") == "I want water."
    assert builder.build("UNKNOWN") == ""
    
    print("Sentence builder test passed!")

if __name__ == "__main__":
    try:
        test_model()
        test_dataset()
        test_sentence_builder()
        print("\n✅ All integration tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
