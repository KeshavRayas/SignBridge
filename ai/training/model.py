import torch
import torch.nn as nn


class SignLanguageLSTM(nn.Module):
    def __init__(self, input_size: int = 255, hidden_size: int = 192, num_layers: int = 2, num_classes: int = 6):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2,
        )
        self.classifier = nn.Linear(hidden_size, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        output, (hidden, _) = self.lstm(x)
        last_hidden = hidden[-1]
        return self.classifier(last_hidden)
