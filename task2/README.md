# Task 2：OKTI 无损图像压缩

## 内容

- `src/okti.py`：OKTI 编解码器，六种定长记录 `pRRGGBB`、`dXYZ`、`rN`、`RNN`、`iN`、`INN` 都实现了。
- `src/main.py`：命令行工具，支持 encode、decode、selftest 三个子命令。
- 编码器把每行控制在 79 字符以内；解码器不依赖固定行结构，换行放在哪里都能读。
- 自测跑了 19 张官方图、4 张随机调色板图和 4 组异常输入，27 项全过。

## 环境与运行

需要 Python 3.9+。读写 PNG/PPM 用 Pillow，OKTI 编解码本身只用标准库。

```bash
python src/main.py encode  input.png [output.okti]
python src/main.py decode  input.okti [output.png]
python src/main.py selftest [image_dir]
```

## 输入输出示例

`tiny.png`（2×2）四个像素分别是红、白、绿、蓝：

```
okti
2 2
pff0000pffffffp00ff00p0000ff
```

原文件 187 字节，OKTI 38 字节，压到约五分之一。解码后像素、宽高和原图一致。

其他几张图的实测结果：

| 图片 | 原文件 | OKTI | 倍数 |
|---|---:|---:|---:|
| tiny.png | 187 B | 38 B | 4.92× |
| SIGCSE2023.png | 119499 B | 43881 B | 2.72× |
| longruns.png | 3248 B | 7796 B | 0.42× |
| pixels_small.png | 934 B | 1763 B | 0.53× |
| Toys.png | 81004 B | 194815 B | 0.42× |

OKTI 是文本格式。PNG 本身已经压过一轮，再写成 OKTI 常常更大；纯色、重复色、小色板的图才划算。

## 实现思路

把图片看成从左到右、从上到下一长串像素。每一步比较当前像素和前一个像素，选最短的写法：

1. 连续相同写游程 `rN` / `RNN`：记“再重复 N 次”，N≤15 用一个字符，否则用 `RNN`。游程跨行也没问题，因为数据本来就是一维流。
2. 旧颜色写索引 `iN` / `INN`：维护一个最多 256 色的最近颜色表，当前颜色在表里就写编号。新颜色插到表头，满了丢末尾。
3. 颜色接近写差分 `dXYZ`：三个通道的差都在 -8 到 7 之间时，每通道加 8 写成一位十六进制。
4. 其他情况写完整 RGB `pRRGGBB`。

编码和解码都从黑色 `(0,0,0)`、颜色表 `[黑色]` 开始，按同样顺序更新状态，所以能逐像素还原。

异常输入会说明原因，比如：

- `not an OKTI file: first line is 'jpeg'`
- `invalid image size: 0 1`
- `line 3: invalid pixel type 'q' in 'q000000'`
- `line 3: index 5 out of range in 'i5'`

## 行宽和换行

编码器每行最多 79 字符。解码时把数据区的空白全部去掉，再按定长记录读，因此换行放在哪里都不影响结果，完全没有换行也能读。
