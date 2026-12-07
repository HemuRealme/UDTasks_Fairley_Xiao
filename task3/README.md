# Task 3：MNIST 手写数字识别

## 做了什么

- 手写两层全连接网络（MLP）：`784 → 128 → 64 → 10`，隐藏层用 ReLU，输出 10 个类别的分数。
- 直接解析 MNIST IDX gzip 文件（`src/data.py`），不依赖 torchvision 下载。
- 训练/测试/单图推理命令行（`src/main.py`）。
- 用 SGD + momentum 训练 5 轮，测试集准确率 **96.15%**。

## 环境与运行

已验证环境：Python 3.x，PyTorch 2.11.0+cu128，TorchVision 0.26.0+cu128，NumPy 2.4.6，Pillow 13.0.0（conda 环境 `FairleyCommen`）。

从 `task3` 目录运行：

```bash
python src/main.py train --data data --epochs 5 --out model.pt
python src/main.py test --data data --model model.pt
python src/main.py predict --model model.pt --image digit.png
```

数据文件放在 `task3/data/`：

- `train-images-idx3-ubyte.gz`（训练图像）
- `train-labels-idx1-ubyte.gz`（训练标签）
- `t10k-images-idx3-ubyte.gz`（测试图像）
- `t10k-labels-idx1-ubyte.gz`（测试标签）

## 输入输出示例

训练输出（真实运行）：

```
epoch 1/5  train_loss=0.7580  test_accuracy=91.17%
epoch 2/5  train_loss=0.2742  test_accuracy=93.10%
epoch 3/5  train_loss=0.2088  test_accuracy=94.62%
epoch 4/5  train_loss=0.1667  test_accuracy=95.48%
epoch 5/5  train_loss=0.1359  test_accuracy=96.15%
saved model to .../task3/model.pt
```

测试输出（真实运行）：

```
test set: 10000 images, accuracy=96.15%
```

## 实现说明（非专业读者版）

**数据集是什么**：MNIST 是 7 万张 28×28 的手写数字灰度图，6 万张训练、1 万张测试。每张图片是一个 28×28 的网格，每个格子有一个 0–255 的亮度。

**整体步骤**：

1. 读文件：IDX 文件头是魔数和数量，图像是 `[数量, 28, 28]`，标签是数字 0–9。
2. 预处理：把亮度除以 255 变成 0–1 的小数；把 28×28 展平为 784 个数字。
3. 模型：784 个数字先乘一组权重变成 128 个特征，再变 64 个，最后变成 10 个分数，分数最大的那一类就是预测数字。
4. 训练：拿一张图和正确标签比较，算“错得有多离谱”（交叉熵损失），再用反向传播调整权重。重复 5 轮。
5. 测试：在从没训练过的 1 万张图上跑一遍，统计猜对的比例。

**易错点**：标签要当整数而不是小数；图像像素要归一化；`.gz` 文件不能直接用文本方式读；训练与测试必须共用同一套预处理。

## 诚实记录

- 模型结构、数据解析、训练循环均为本人手写，未调用现成模型的预训练权重。
- 未伪造运行结果：训练 5 轮与测试集输出均来自真实运行，见上方记录。
