import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import torch

from ai.language.builder import SentenceBuilder
from ai.training.dataset import SignLanguageDataset
from ai.training.model import SignLanguageLSTM


def test_model():
    print("Testing SignLanguageLSTM...")
    model = SignLanguageLSTM(input_size=255, num_classes=6)
    dummy_input = torch.randn(1, 30, 255)
    output = model(dummy_input)
    print(f"Output shape: {output.shape}")
    assert output.shape == (1, 6), "Output shape mismatch"
    print("Model test passed!")


def test_dataset():
    print("\nTesting dataset loading...")
    dataset = SignLanguageDataset("ai/datasets")
    print(f"Dataset size: {len(dataset)} samples")
    assert len(dataset) > 0, "Dataset is empty"

    sample, label = dataset[0]
    print(f"Sample shape: {sample.shape}, Label: {label}")
    assert sample.shape == (30, 255), "Sample shape mismatch"
    print("Dataset test passed!")


def test_sentence_builder():
    print("\nTesting sentence builder...")
    builder = SentenceBuilder()

    result = None
    for i in range(7):
        result = builder.update(
            "HELLO", 0.95, "happy", "polite", 100.0 + i
        )
        if i < 6:
            assert result is None, "Committed before stability window"

    assert result is not None, "Expected a commit after stability window"
    assert result["emotion"] == "happy"
    assert result["sentence"].startswith("Hello")

    assert builder.should_finalize(110.0)
    finalized = builder.finalize(110.0)
    assert finalized is not None
    assert finalized["emotion"] == "happy"
    assert finalized["intent"] == "polite"
    print(f"Built sentence: {finalized['sentence']}")
    print("Sentence builder test passed!")


if __name__ == "__main__":
    try:
        test_model()
        test_dataset()
        test_sentence_builder()
        print("\nAll integration tests passed!")
    except Exception as e:
        print(f"\nTest failed: {e}")
        sys.exit(1)
