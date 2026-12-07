"""手写两层全连接网络（MLP），仅用 torch，不用现成模型。"""

import torch
from torch import nn


class MNISTMLP(nn.Module):
    """784 -> 128 -> 64 -> 10，隐藏层 ReLU，输出 logits。"""

    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Flatten(),
            nn.Linear(28 * 28, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 10),
        )

    def forward(self, x):
        return self.net(x)
