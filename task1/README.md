# 任务一：环境配置

## 任务要求

1. 在本地电脑安装 Anaconda/Miniconda。
2. 创建一个独立的 Python 虚拟环境。
3. 安装 PyTorch，根据电脑显卡选择 CPU 版或 CUDA 版。
4. 学会简单使用 Git，在 GitHub 新建个人仓库，用于提交本次考核的全部代码和文档。

笔记必答：

- 如何判断自己应该安装哪个版本的 PyTorch。
- 配置过程中遇到了什么报错（如 conda 命令找不到、依赖冲突、网络超时等），如何解决。
- 复盘自己的排查思路。

## 我配置了什么环境
- 我使用`VS Code`作为我的主要开发环境。
- 我使用`anaconda`来管理我的Python环境。
- 安装的pytorch为`CUDA版`。
>电脑的显卡是`NVDIA  Geforce RTX5070 Laptop`，显存为8G，驱动版本为592.47，CUDA版本为12.8,是pytorch携带的CUDA版本。我选择CUDA版是因为这台电脑装载了英伟达独显，可用GPU来执行深度学习的训练。

# 配置环境的时候遇到的问题
感谢四川农业大学国际化拔尖人才培养计划，我报名参与了 MIT 教授 Gunther Roland 的 `Data Science and Deep Learning` 课程。根据助教的介绍和教程，我比较顺利地配置了anaconda和pytorch。配置过程中遇到的主要问题有这些：
- 国内网络访问国外网站速度慢，下载anaconda和pytorch的安装包时很慢，所以我采用了清华大学镜像源来下载anaconda和pytorch的安装包，速度快了很多。
- 在安装pytorch时，我选择了`CUDA版`，但是在安装过程中遇到了`CUDA`版本不兼容的问题。经过查阅资料，我发现需要安装与我电脑显卡驱动版本匹配的`CUDA`版本，最终我选择了`CUDA 12.8`，并成功安装了pytorch。
- 第一次上手尝试使用pytorch时，我使用了
    > imort pytorch

    但是报错了，提示没有这个模块。经过查阅资料，我发现应该使用
    > import torch

    才能正确导入pytorch模块。
    也是一件很有意思的事情。

还有一些问题出在账号上。使用github copilot、codex等工具时，需要很多境外账号。我重新整理了我曾经使用的hotmail和gmail，完成了我的微软、谷歌、openai等账号的构建。