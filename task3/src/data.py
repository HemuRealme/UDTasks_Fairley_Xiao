"""MNIST IDX 数据读取工具：直接解析 gz 文件，不依赖 torchvision 下载。"""

import gzip
import os
import struct

import numpy as np


def _read_exact(handle, count):
    data = handle.read(count)
    if len(data) != count:
        raise ValueError("MNIST file is truncated: expected %d bytes, got %d" % (count, len(data)))
    return data


def load_images(path, expected_count=None):
    """读取 IDX3 图像文件，返回 (N, 28, 28) uint8 数组。"""
    with gzip.open(path, "rb") as handle:
        magic, count, rows, cols = struct.unpack(">IIII", _read_exact(handle, 16))
    if magic != 2051:
        raise ValueError("bad image file magic: %d" % magic)
    if expected_count is not None and count != expected_count:
        raise ValueError("image count %d != expected %d" % (count, expected_count))
    if rows != 28 or cols != 28:
        raise ValueError("unexpected image size: %dx%d" % (rows, cols))
    data = np.frombuffer(gzip.open(path, "rb").read()[16:], dtype=np.uint8)
    if data.size != count * rows * cols:
        raise ValueError("image data size mismatch")
    return data.reshape(count, rows, cols)


def load_labels(path, expected_count=None):
    """读取 IDX1 标签文件，返回 (N,) uint8 数组。"""
    with gzip.open(path, "rb") as handle:
        magic, count = struct.unpack(">II", _read_exact(handle, 8))
    if magic != 2049:
        raise ValueError("bad label file magic: %d" % magic)
    if expected_count is not None and count != expected_count:
        raise ValueError("label count %d != expected %d" % (count, expected_count))
    data = np.frombuffer(gzip.open(path, "rb").read()[8:], dtype=np.uint8)
    if data.size != count:
        raise ValueError("label data size mismatch")
    return data


def load_mnist(data_dir):
    """从 data_dir 加载 (train_x, train_y, test_x, test_y)。"""
    train_x = load_images(os.path.join(data_dir, "train-images-idx3-ubyte.gz"), 60000)
    train_y = load_labels(os.path.join(data_dir, "train-labels-idx1-ubyte.gz"), 60000)
    test_x = load_images(os.path.join(data_dir, "t10k-images-idx3-ubyte.gz"), 10000)
    test_y = load_labels(os.path.join(data_dir, "t10k-labels-idx1-ubyte.gz"), 10000)
    return train_x, train_y, test_x, test_y
