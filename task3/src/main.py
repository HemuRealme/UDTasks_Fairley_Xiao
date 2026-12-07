"""MNIST 手写数字识别：训练、测试、单图推理。

用法（从 task3 目录运行）：
  python src/main.py train --data data --epochs 5 --out model.pt
  python src/main.py test --data data --model model.pt
  python src/main.py predict --model model.pt --image path.png
"""

import argparse
import os

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from data import load_mnist
from model import MNISTMLP


def _tensors(data_dir):
    train_x, train_y, test_x, test_y = load_mnist(data_dir)
    x_train = torch.from_numpy(train_x.astype(np.float32) / 255.0).unsqueeze(1)
    y_train = torch.from_numpy(train_y.astype(np.int64))
    x_test = torch.from_numpy(test_x.astype(np.float32) / 255.0).unsqueeze(1)
    y_test = torch.from_numpy(test_y.astype(np.int64))
    return x_train, y_train, x_test, y_test


def train(data_dir, epochs, batch_size, learning_rate, out_path):
    torch.manual_seed(42)
    x_train, y_train, x_test, y_test = _tensors(data_dir)
    train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=batch_size, shuffle=True)

    model = MNISTMLP()
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.SGD(model.parameters(), lr=learning_rate, momentum=0.9)

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for images, labels in train_loader:
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * labels.size(0)
        accuracy = evaluate(model, x_test, y_test, batch_size)
        print("epoch %d/%d  train_loss=%.4f  test_accuracy=%.2f%%" % (
            epoch, epochs, total_loss / len(x_train), accuracy * 100))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    torch.save(model.state_dict(), out_path)
    print("saved model to %s" % out_path)


@torch.no_grad()
def evaluate(model, x_test, y_test, batch_size):
    model.eval()
    correct = 0
    for start in range(0, len(x_test), batch_size):
        logits = model(x_test[start:start + batch_size])
        correct += int((logits.argmax(dim=1) == y_test[start:start + batch_size]).sum())
    return correct / len(y_test)


def test(data_dir, model_path, batch_size):
    _, _, x_test, y_test = _tensors(data_dir)
    model = MNISTMLP()
    model.load_state_dict(torch.load(model_path, map_location="cpu"))
    accuracy = evaluate(model, x_test, y_test, batch_size)
    print("test set: %d images, accuracy=%.2f%%" % (len(y_test), accuracy * 100))


def predict(model_path, image_path):
    model = MNISTMLP()
    model.load_state_dict(torch.load(model_path, map_location="cpu"))
    model.eval()
    with Image.open(image_path) as image:
        image = image.convert("L").resize((28, 28))
        tensor = torch.from_numpy(np.asarray(image, dtype=np.float32) / 255.0)
        tensor = tensor.unsqueeze(0).unsqueeze(0)
    with torch.no_grad():
        logits = model(tensor)
        probability = torch.softmax(logits, dim=1)
    print("predicted digit: %d (confidence %.2f%%)" % (
        int(probability.argmax(dim=1)), float(probability.max()) * 100))


def main():
    parser = argparse.ArgumentParser(description="MNIST MLP trainer/tester")
    sub = parser.add_subparsers(dest="command", required=True)

    train_parser = sub.add_parser("train")
    train_parser.add_argument("--data", default="data")
    train_parser.add_argument("--epochs", type=int, default=5)
    train_parser.add_argument("--batch-size", type=int, default=128)
    train_parser.add_argument("--lr", type=float, default=0.01)
    train_parser.add_argument("--out", default="model.pt")

    test_parser = sub.add_parser("test")
    test_parser.add_argument("--data", default="data")
    test_parser.add_argument("--model", default="model.pt")
    test_parser.add_argument("--batch-size", type=int, default=1024)

    predict_parser = sub.add_parser("predict")
    predict_parser.add_argument("--model", default="model.pt")
    predict_parser.add_argument("--image", required=True)

    args = parser.parse_args()
    if args.command == "train":
        train(args.data, args.epochs, args.batch_size, args.lr, args.out)
    elif args.command == "test":
        test(args.data, args.model, args.batch_size)
    elif args.command == "predict":
        predict(args.model, args.image)


if __name__ == "__main__":
    main()
