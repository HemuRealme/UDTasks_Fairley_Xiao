"""
OKTI 图像格式的编解码实现。

格式：
  第 1 行  okti
  第 2 行  W H
  第 3 行起  像素记录

记录长度固定：
  pRRGGBB  dXYZ  rN  RNN  iN  INN
"""

BLACK = (0, 0, 0)
MAX_INDEX = 256
MAX_RUN_SHORT = 15
MAX_RUN_LONG = 255
WRAP_LIMIT = 79


def _initial_state():
    return BLACK, [BLACK]


def _remember(seen, color):
    if color not in seen:
        seen.insert(0, color)
        if len(seen) > MAX_INDEX:
            seen.pop()


def _h1(value):
    return format(value, "x")


def _h2(value):
    return format(value, "02x")


def encode(pixels, width, height, wrap=WRAP_LIMIT):
    """把 RGB 像素序列编码成 OKTI 文本。"""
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
        else:
            if color in seen:
                idx = seen.index(color)
                if idx <= MAX_RUN_SHORT:
                    emit("i" + _h1(idx))
                else:
                    emit("I" + _h2(idx))
            else:
                diff = tuple(color[c] - previous[c] for c in range(3))
                if all(-8 <= delta <= 7 for delta in diff):
                    emit("d" + "".join(_h1(delta + 8) for delta in diff))
                else:
                    emit("p" + _h2(color[0]) + _h2(color[1]) + _h2(color[2]))
            _remember(seen, color)
            previous = color
            index += 1

    if current:
        lines.append("".join(current))
    return "\n".join(lines) + "\n"


def decode(text):
    """解析 OKTI 文本，返回 (pixels, width, height)。"""
    lines = text.splitlines()
    if not lines:
        raise ValueError("empty file")

    def line_text(lineno):
        return lines[lineno - 1] if 1 <= lineno <= len(lines) else ""

    start = 0
    while start < len(text) and text[start].isspace():
        start += 1
    if not text.startswith("okti", start):
        raise ValueError("not an OKTI file: first line is %r" % lines[0].strip())
    pos = start + 4
    if pos < len(text) and text[pos] == "\n":
        pos += 1
    elif pos < len(text) and text[pos].isspace():
        pass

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

    stream = "".join(ch for ch in text[pos:] if not ch.isspace())
    n = len(stream)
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
