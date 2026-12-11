import torch
from torch import nn


class BC(nn.Module):
    def __init__(self, state_dim, action_dim, cameras):
        super().__init__()
        self.cameras = cameras
        self.encoder = nn.Sequential(
            nn.Conv2d(3, 32, 5, 2),
            nn.ReLU(),
            nn.Conv2d(32, 64, 3, 2),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
        )
        self.head = nn.Sequential(
            nn.Linear(state_dim + 64 * len(cameras), 256),
            nn.ReLU(),
            nn.Linear(256, action_dim),
        )

    def forward(self, batch):
        features = [self.encoder(batch[key].float()) for key in self.cameras]
        return self.head(torch.cat([batch['observation.state'].float(), *features], dim=-1))
