"""
main.py — OKTI 编解码命令行工具与自测入口。

用法：
  python main.py encode  input.png|input.ppm [output.okti]
  python main.py decode  input.okti [output.png]
  python main.py selftest [image_dir]

依赖：Pillow（用于 PNG/PPM 读写；OKTI 核心算法不依赖它）。
"""

import os
import random
import sys

from PIL import Image

from okti import BLACK, MAX_INDEX, decode, encode


def _read_rgb_image(path):
    """读取 PNG/PPM 并返回 (pixels, width, height)。"""
    with Image.open(path) as image:
        image = image.convert("RGB")
        width, height = image.size
        pixels = list(image.get_flattened_data())
    return pixels, width, height


def _write_rgb_image(path, pixels, width, height):
    """把 RGB 像素写出为 PNG；扩展名非 .png 时退回 PPM。"""
    image = Image.new("RGB", (width, height))
    image.putdata(pixels)
    image.save(path)


def _encode_cli(args):
    """处理 encode 子命令，返回退出码。"""
    if len(args) < 1 or len(args) > 2:
        print("usage: python main.py encode <image.png|image.ppm> [output.okti]")
        return 2
    source = args[0]
    target = args[1] if len(args) == 2 else "output.okti"
    if not os.path.isfile(source):
        print("error: input file does not exist: %s" % source)
        return 1
    try:
        pixels, width, height = _read_rgb_image(source)
    except Exception as error:
        print("error: cannot open image: %s" % error)
        return 1
    try:
        text = encode(pixels, width, height)
    except ValueError as error:
        print("error: encoding failed: %s" % error)
        return 1
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    raw_size = os.path.getsize(source)
    okti_size = os.path.getsize(target)
    print("encoded: %s -> %s" % (source, target))
    print("image: %dx%d, %d pixels" % (width, height, width * height))
    print("source bytes: %d, OKTI bytes: %d, ratio: %.2fx" % (
        raw_size, okti_size, raw_size / okti_size if okti_size else 0))
    return 0


def _decode_cli(args):
    """处理 decode 子命令，返回退出码。"""
    if len(args) < 1 or len(args) > 2:
        print("usage: python main.py decode <input.okti> [output.png]")
        return 2
    source = args[0]
    target = args[1] if len(args) == 2 else "output.png"
    if not os.path.isfile(source):
        print("error: input file does not exist: %s" % source)
        return 1
    try:
        with open(source, "r", encoding="utf-8") as handle:
            text = handle.read()
    except Exception as error:
        print("error: cannot read OKTI file: %s" % error)
        return 1
    try:
        pixels, width, height = decode(text)
    except ValueError as error:
        print("error: invalid OKTI: %s" % error)
        return 1
    _write_rgb_image(target, pixels, width, height)
    print("decoded: %s -> %s (%dx%d, %d pixels)" % (source, target, width, height, len(pixels)))
    return 0


def _self_test(image_dir):
    """对内置样例与随机图像做往返自测，返回退出码。"""
    names = [
        "tiny.png", "pixels_small.png", "differences_small.png",
        "runs_short_small.png", "runs_long_small.png", "smallindices_small.png",
        "runs_and_short_indices_small.png", "pixels.png", "differences.png",
        "shortruns.png", "longruns.png", "smallindices.png", "indices.png",
        "DelicateArch.png", "GiantSteps.png", "GrandPrismaticSpring.png",
        "ParkAvenue.png", "SIGCSE2023.png", "Toys.png",
    ]
    passed = 0
    failed = 0
    for name in names:
        path = os.path.join(image_dir, name)
        if not os.path.isfile(path):
            print("SKIP %s (not found)" % name)
            continue
        pixels, width, height = _read_rgb_image(path)
        text = encode(pixels, width, height)
        restored, rwidth, rheight = decode(text)
        ok = (restored == pixels and rwidth == width and rheight == height)
        # A+ 变体：模拟任意位置缺换行/双字符换行
        compact = text.replace("\n", "")
        ok_compact = decode(compact)[0] == pixels
        status = "PASS" if ok and ok_compact else "FAIL"
        print("%s %s %dx%d  okti=%dB" % (status, name, width, height, len(text.encode("utf-8"))))
        if ok and ok_compact:
            passed += 1
        else:
            failed += 1

    random.seed(20261207)
    for size in [(1, 1), (2, 2), (17, 13), (64, 16)]:
        width, height = size
        palette = [BLACK, (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)]
        pixels = [random.choice(palette) for _ in range(width * height)]
        text = encode(pixels, width, height)
        ok = decode(text)[0] == pixels
        print("%s random-%dx%d (palette)" % ("PASS" if ok else "FAIL", width, height))
        if ok:
            passed += 1
        else:
            failed += 1

    # 异常输入检查
    for label, text in [
        ("bad magic", "jpeg\n1 1\np000000\n"),
        ("bad size", "okti\n0 1\np000000\n"),
        ("bad pixel type", "okti\n1 1\nq000000\n"),
        ("index out of range", "okti\n1 1\ni5\n"),
    ]:
        try:
            decode(text)
            print("FAIL exception-%s" % label)
            failed += 1
        except ValueError:
            print("PASS exception-%s" % label)
            passed += 1

    print("self-test: %d passed, %d failed" % (passed, failed))
    return 0 if failed == 0 else 1


def main():
    """命令行入口：分发子命令。"""
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    command = sys.argv[1]
    args = sys.argv[2:]
    if command == "encode":
        return _encode_cli(args)
    if command == "decode":
        return _decode_cli(args)
    if command == "selftest":
        image_dir = args[0] if args else os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "..", "task data", "main_task2", "images")
        return _self_test(os.path.abspath(image_dir))
    print("unknown command: %s" % command)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
