"""
okti.py — OK Text Image (OKTI) 无损图像压缩格式的核心编解码器。

本模块手动实现 OKTI 的全部语法，不调用任何现成图像压缩库。

格式：
  第 1 行  okti
  第 2 行  W H
  第 3 行起 像素记录（定长，行内无分隔符；换行只是为了行宽不超过 79）

六种定长记录：
  pRRGGBB  完整 RGB，7 字符
  dXYZ     与前一像素的差（每通道加 8 后写成 1 位十六进制），4 字符
  rN       前一像素的 N 个额外副本，N∈[0,15]，2 字符
  RNN      前一像素的 N 个额外副本，N∈[0,255]，3 字符
  iN       索引列表第 N 项，N∈[0,15]，2 字符
  INN      索引列表第 N 项，N∈[0,255]，3 字符

状态机（编码/解码必须完全一致）：
  previous  初始为黑色 (0,0,0)
  seen      初始为 [黑色]；每写入一个新颜色就插到列表最前，最多保留 256 项
"""

BLACK = (0, 0, 0)
MAX_INDEX = 256
MAX_RUN_SHORT = 15
MAX_RUN_LONG = 255
WRAP_LIMIT = 79


def _initial_state():
    """返回 (previous_pixel, seen_colors) 的初始状态。"""
    return BLACK, [BLACK]


def _remember(seen, color):
    """把颜色插入 seen 前端（若已存在则不动），超出 256 项则丢弃末尾。"""
    if color not in seen:
        seen.insert(0, color)
        if len(seen) > MAX_INDEX:
            seen.pop()


def _h1(value):
    """整数转 1 位十六进制字符。"""
    return format(value, "x")


def _h2(value):
    """整数转至少 2 位十六进制字符串（含前导 0）。"""
    return format(value, "02x")


def encode(pixels, width, height, wrap=WRAP_LIMIT):
    """把 RGB 像素序列编码为 OKTI 文本。

    参数:
        pixels: 长度为 width*height 的 (r, g, b) 元组序列，按行优先排列。
        width: 图像宽度（正整数）。
        height: 图像高度（正整数）。
        wrap: 单行最大字符数；<=0 表示不换行。
    返回:
        OKTI 格式的 str（以换行结尾）。

    编码优先级：游程 > 索引 > 差分 > 完整 RGB。
    """
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    if len(pixels) != width * height:
        raise ValueError("pixel count does not match width*height")

    previous, seen = _initial_state()
    lines = ["okti", "%d %d" % (width, height)]
    current = []
    current_len = 0

    def emit(token):
        nonlocal current, current_len
        if wrap > 0 and current and current_len + len(token) > wrap:
            lines.append("".join(current))
            current = []
            current_len = 0
        current.append(token)
        current_len += len(token)

    count = len(pixels)
    index = 0
    while index < count:
        color = pixels[index]

        # 1) 游程：从当前像素开始，连续等于 previous 的像素个数
        if color == previous:
            run = 0
            scan = index
            while scan < count and pixels[scan] == previous:
                run += 1
                scan += 1
            remaining = run
            while remaining > 0:
                if remaining <= MAX_RUN_SHORT:
                    emit("r" + _h1(remaining))
                    used = remaining
                elif remaining <= MAX_RUN_LONG:
                    emit("R" + _h2(remaining))
                    used = remaining
                else:
                    emit("R" + _h2(MAX_RUN_LONG))
                    used = MAX_RUN_LONG
                remaining -= used
            index = scan
            # 游程副本颜色 == previous，previous 必已在 seen 中，状态不变
        else:
            # 2) 索引：颜色曾在 seen 中出现
            if color in seen:
                idx = seen.index(color)
                if idx <= MAX_RUN_SHORT:
                    emit("i" + _h1(idx))
                else:
                    emit("I" + _h2(idx))
            else:
                # 3) 差分：每通道差落在 [-8, 7]
                diff = tuple(color[channel] - previous[channel] for channel in range(3))
                if all(-8 <= delta <= 7 for delta in diff):
                    emit("d" + "".join(_h1(delta + 8) for delta in diff))
                else:
                    # 4) 完整 RGB
                    emit("p" + _h2(color[0]) + _h2(color[1]) + _h2(color[2]))
            _remember(seen, color)
            previous = color
            index += 1

    if current:
        lines.append("".join(current))
    return "\n".join(lines) + "\n"


def decode(text):
    """解析 OKTI 文本，返回 (pixels, width, height)。

    出错时抛 ValueError，消息包含具体原因；像素类型错误还含行号与原文。
    支持 A+ 要求：像素记录之间可有可无换行，也可任意位置换行。

    实现要点：头部在原文上按字符扫描，兼容两种写法：
      标准  "okti\\nW H\\n..." 与紧凑 "oktiW H..."（去换行测试用）。
    数据区定长记录，去掉所有空白后逐条读取；错误行号从原文位置反推。
    """
    lines = text.splitlines()
    if not lines:
        raise ValueError("empty file")

    def line_text(lineno):
        return lines[lineno - 1] if 1 <= lineno <= len(lines) else ""

    # 1) 魔数：允许前导空白；标准写法 "okti" 独占一行，紧凑写法 "oktiW H..."
    start = 0
    while start < len(text) and text[start].isspace():
        start += 1
    if not text.startswith("okti", start):
        raise ValueError("not an OKTI file: first line is %r" % lines[0].strip())
    pos = start + 4
    if pos < len(text) and text[pos] == "\n":
        pos += 1
    elif pos < len(text) and text[pos].isspace():
        pass  # "okti 2 2\n..." 变体

    def read_decimal(p):
        while p < len(text) and text[p].isspace():
            p += 1
        begin = p
        while p < len(text) and text[p].isdigit():
            p += 1
        if p == begin:
            lineno = text.count("\n", 0, p) + 1
            raise ValueError(
                "line %d: invalid image size near %r" % (lineno, text[max(0, p - 4):p + 8])
            )
        return int(text[begin:p]), p

    width, pos = read_decimal(pos)
    height, pos = read_decimal(pos)
    if width <= 0 or height <= 0:
        raise ValueError("invalid image size: %d %d" % (width, height))

    # 2) 数据区：去掉所有空白，按定长记录解析
    data_offset = pos
    stream = "".join(ch for ch in text[pos:] if not ch.isspace())
    n = len(stream)
    # 预处理每个数据字符对应的原文行号，错误报告用（增量扫描，O(n)）
    char_lines = []
    lineno = text.count("\n", 0, pos) + 1
    for ch in text[pos:]:
        if ch == "\n":
            lineno += 1
        elif not ch.isspace():
            char_lines.append(lineno)

    def line_at(p):
        lineno = char_lines[p] if p < n else (char_lines[-1] if char_lines else 1)
        return lineno, line_text(lineno)

    total = width * height
    pixels = []
    previous, seen = _initial_state()
    pos = 0

    while pos < n and len(pixels) < total:
        lineno, raw = line_at(pos)
        tag = stream[pos]

        if tag == "p":
            token = stream[pos:pos + 7]
            if len(token) < 7:
                raise ValueError("line %d: truncated pixel %r" % (lineno, raw))
            color = (int(token[1:3], 16), int(token[3:5], 16), int(token[5:7], 16))
            pos += 7
            pixels.append(color)
            _remember(seen, color)
            previous = color

        elif tag == "d":
            token = stream[pos:pos + 4]
            if len(token) < 4:
                raise ValueError("line %d: truncated pixel %r" % (lineno, raw))
            delta = tuple(int(token[k], 16) - 8 for k in (1, 2, 3))
            color = tuple(max(0, min(255, previous[c] + delta[c])) for c in range(3))
            pos += 4
            pixels.append(color)
            _remember(seen, color)
            previous = color

        elif tag == "r":
            token = stream[pos:pos + 2]
            if len(token) < 2:
                raise ValueError("line %d: truncated pixel %r" % (lineno, raw))
            copies = int(token[1], 16)
            pos += 2
            while copies > 0 and len(pixels) < total:
                pixels.append(previous)
                copies -= 1

        elif tag == "R":
            token = stream[pos:pos + 3]
            if len(token) < 3:
                raise ValueError("line %d: truncated pixel %r" % (lineno, raw))
            copies = int(token[1:3], 16)
            pos += 3
            while copies > 0 and len(pixels) < total:
                pixels.append(previous)
                copies -= 1

        elif tag == "i":
            token = stream[pos:pos + 2]
            if len(token) < 2:
                raise ValueError("line %d: truncated pixel %r" % (lineno, raw))
            idx = int(token[1], 16)
            pos += 2
            if idx >= len(seen):
                raise ValueError("line %d: index %d out of range in %r" % (lineno, idx, raw))
            previous = seen[idx]
            pixels.append(previous)

        elif tag == "I":
            token = stream[pos:pos + 3]
            if len(token) < 3:
                raise ValueError("line %d: truncated pixel %r" % (lineno, raw))
            idx = int(token[1:3], 16)
            pos += 3
            if idx >= len(seen):
                raise ValueError("line %d: index %d out of range in %r" % (lineno, idx, raw))
            previous = seen[idx]
            pixels.append(previous)

        else:
            raise ValueError("line %d: invalid pixel type %r in %r" % (lineno, tag, raw))

    if len(pixels) != total:
        raise ValueError("image data incomplete: got %d pixels, expected %d" % (len(pixels), total))
    return pixels, width, height
