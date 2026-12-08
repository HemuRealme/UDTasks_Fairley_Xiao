# Task 3：MNIST 手写数字识别

## 任务要求

1. 实现 MNIST 手写数字识别，在测试集上运行程序并输出实验结果，记录模型的测试准确率。
2. 撰写项目说明文档，写明：
   - 环境安装步骤；
   - 程序运行方式；
   - 项目所需的数据文件及其放置位置。
3. 用通俗的文字说明数据集的内容、程序的主要执行步骤，以及运行时容易出错的情况（如路径错误、依赖缺失、显存不足）。
4. 如实记录开发进度：已完成模块与尚未实现的部分都要写进文档，不伪造运行结果。
5. 将源代码与测试集的运行结果上传到个人 GitHub 仓库。

## 内容

- `src/data.py`：直接解析 MNIST IDX gzip 文件，不靠 torchvision 下载。
- `src/model.py`：两层全连接网络（MLP），`784 → 128 → 64 → 10`，隐藏层 ReLU，输出 10 个类别分数。
- `src/main.py`：训练、测试、单图推理三个子命令。
- SGD + momentum 训练 5 轮，测试集准确率 96.15%。

## 环境与运行

验证环境：Python 3.x，PyTorch 2.11.0+cu128，TorchVision 0.26.0+cu128，NumPy 2.4.6，Pillow 13.0.0（conda 环境 `FairleyCommen`）。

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

训练输出：

```
epoch 1/5  train_loss=0.7580  test_accuracy=91.17%
epoch 2/5  train_loss=0.2742  test_accuracy=93.10%
epoch 3/5  train_loss=0.2088  test_accuracy=94.62%
epoch 4/5  train_loss=0.1667  test_accuracy=95.48%
epoch 5/5  train_loss=0.1359  test_accuracy=96.15%
saved model to .../task3/model.pt
```

测试输出：

```
test set: 10000 images, accuracy=96.15%
```

## 实现思路

MNIST 是 7 万张 28×28 手写数字灰度图，6 万训练、1 万测试。每张图一个 28×28 的网格，每个格子一个 0–255 的亮度。

1. 读文件：IDX 文件头是魔数和数量，图像是 `[数量, 28, 28]`，标签是数字 0–9。
2. 预处理：亮度除以 255 变成 0–1，28×28 展平成 784 个数字。
3. 模型：784 个数字乘一组权重变成 128 个特征，再到 64 个，最后到 10 个分数，分数最大的那类是预测数字。
4. 训练：拿一张图和正确标签比较，算交叉熵损失，再用反向传播调整权重，重复 5 轮。
5. 测试：在从没训练过的 1 万张图上跑一遍，统计猜对的比例。

几个容易出错的地方：标签要当整数而不是小数；像素要归一化；`.gz` 文件不能当文本读；训练和测试要用同一套预处理。

> md文件由 ChatGPT 生成，内容仅供学习参考。
