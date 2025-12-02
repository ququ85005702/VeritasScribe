# VeritasScribe

<div align="center">

![VeritasScribe Logo](https://img.shields.io/badge/VeritasScribe-v2.0-blue?style=for-the-badge)
[![Python](https://img.shields.io/badge/Python-3.6+-green?style=for-the-badge&logo=python)](https://python.org)
[![Windows](https://img.shields.io/badge/Platform-Windows-lightgrey?style=for-the-badge&logo=windows)](https://www.microsoft.com/windows)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

**智能文字提取与翻译水印工具**

*屏幕文字识别 · 自动翻译 · 实时显示 · 一键复制*

</div>

## 📖 简介

VeritasScribe 是一款功能强大的桌面水印工具，集成了 OCR 文字识别和机器翻译功能。它能够智能识别屏幕上的文字内容，并将英文实时翻译为中文，为用户提供了便捷的跨语言阅读体验。

### ✨ 核心特性

- 🔍 **智能 OCR 识别** - 支持中英文文字识别
- 🌍 **实时翻译** - 英译中自动翻译，基于 Small100 模型
- 📝 **双语显示** - 原文与译文同时呈现
- 🎨 **优雅界面** - 半透明水印，不干扰使用
- 📋 **一键复制** - 支持文本快速复制到剪贴板
- 🎛️ **灵活调节** - 滑块控制透明度，可调整窗口大小
- 🖱️ **智能拖动** - 文本模式下无选中时可拖动，选中时不影响文本选择
- 🎯 **直观操作** - 直观的右键菜单和拖拽操作

## 🚀 快速开始

### 系统要求

- **操作系统**: Windows 10/11
- **Python 版本**: 3.6 或更高版本
- **内存**: 至少 4GB RAM
- **存储**: 需要约 4GB 空间用于翻译模型（可选）

### 安装步骤

#### 1. 检查环境

```bash
python check_env.py
```

运行环境检查工具，自动检测所有依赖和配置。

#### 2. 安装依赖

```bash
pip install -r requirements.txt
```

或手动安装 requirements.txt 中列出的包。

#### 2. 安装 Tesseract OCR

访问 [Tesseract 官网](https://github.com/UB-Mannheim/tesseract/wiki) 下载 Windows 版本：

- 下载 `tesseract-ocr-w64-setup-*.exe`
- 安装时**必须勾选**中文语言包 (Chinese Simplified)
- 如安装在自定义路径，请修改代码中的路径设置

#### 3. 下载翻译模型

由于 GitHub 文件大小限制，翻译模型需要单独下载。请在项目根目录下执行以下命令：

**官方源：**
```bash
git clone https://huggingface.co/alirezamsh/small100
```

**国内镜像源（推荐）：**
```bash
git clone https://hf-mirror.com/alirezamsh/small100
```

下载完成后，确保 `small100/` 文件夹与 `main.py` 在同一目录下。模型大小约 4GB，请确保有足够的存储空间和网络带宽。

#### 4. 启动应用

```bash
python main.py
```

## 🎮 使用指南

### 基本操作

1. **移动位置** - 左键拖动水印到目标区域
   - **智能拖动**: 在文本显示模式下，没有选中文字时可拖动；选中文字时不拖动
2. **调整大小** - 右键 → "缩放"，拖拽蓝色调整点
3. **提取文字** - 右键 → "提取文字"
4. **翻译文本** - 右键 → "翻译为中文"
5. **复制内容** - 右键 → "复制文本" 或 `Ctrl+C`

### 透明度控制

- **滑块调节** - 右键 → "透明度调节"
- **预设模式** - 水印模式 (30%) / 阅读模式 (85%)
- **智能调整** - 提取文字后自动提高到阅读透明度

### 右键菜单

| 功能 | 说明 |
|------|------|
| 提取文字 | OCR 识别屏幕文字 |
| 翻译为中文 | 将英文翻译为中文 |
| 复制文本 | 复制到剪贴板 |
| 清除文本 | 清空当前显示 |
| 缩放 | 调整窗口大小 |
| 透明度调节 | 滑块控制透明度 |
| 关闭 | 退出程序 |

## 📂 项目结构

```
VeritasScribe/
├── main.py                       # 主程序
├── check_env.py                  # 环境检查工具
├── text_extraction_watermark.py    # 基础版本（无翻译）
├── watermark.py                  # 原始水印工具
├── requirements.txt              # Python 依赖列表
├── LICENSE                      # MIT 开源许可证
├── small100/                    # Small100 翻译模型
│   ├── model.onnx               # ONNX 模型文件
│   ├── pytorch_model.bin        # PyTorch 模型权重
│   └── ...                     # 其他模型文件
└── README.md                    # 项目说明文档
```

## 🔧 技术架构

### 核心组件

- **OCR 引擎**: Tesseract 5.x - 高精度文字识别
- **翻译模型**: Small100 - 多语言神经网络翻译
- **深度学习框架**: PyTorch - 高效模型推理
- **GUI 框架**: Tkinter + Win32 API - 跨平台窗口管理
- **图像处理**: PIL - 截图与图像预处理

### 工作流程

1. **截图捕获** - 隐藏窗口 → 截取指定区域
2. **文字识别** - 图像预处理 → OCR 提取文字
3. **机器翻译** - 文本编码 → 模型推理 → 解码输出
4. **界面渲染** - 双语格式显示 → 智能透明度调整

## 🎨 界面特性

### 设计理念

- **极简主义** - 无边框设计，最小化视觉干扰
- **半透明效果** - 自适应透明度，兼顾可读性与美观
- **响应式布局** - 文字内容自动换行与滚动
- **直观交互** - 拖拽操作与上下文菜单

### 视觉效果

- **背景**: 半透明灰色蒙版 (`#808080`)
- **文字**: 黑色粗体 Microsoft YaHei 字体
- **选中**: 深灰背景 + 白色文字
- **边框**: 蓝色虚线与调整手柄（缩放模式）

## 🔍 高级功能

### 多语言回退策略

OCR 支持三级语言回退：
1. `chi_sim+eng` - 中英文混合识别
2. `chi_sim` - 仅中文识别  
3. `eng` - 仅英文识别

### GPU 加速

如果系统支持 NVIDIA GPU，翻译模型将自动使用 CUDA 加速：
- 检测 CUDA 可用性
- 模型和数据自动迁移到 GPU
- 显著提升翻译速度

### 智能透明度管理

- **初始状态**: 30% 透明度（水印模式）
- **文字提取**: 85% 透明度（阅读模式）
- **翻译完成**: 保持 85% 透明度（对照模式）
- **清除文本**: 恢复 30% 透明度

## 🐛 故障排除

### 常见问题

<details>
<summary><strong>🔍 OCR 识别失败</strong></summary>

**解决方案:**
1. 确认 Tesseract 正确安装
2. 检查中文语言包是否安装
3. 确保目标文字清晰、对比度高
4. 避免复杂背景干扰
</details>

<details>
<summary><strong>🌍 翻译功能不可用</strong></summary>

**解决方案:**
1. 运行 `install_requirements.py` 安装翻译依赖
2. 确认 `small100/` 目录存在且完整
3. 检查系统内存是否充足（建议 8GB+）
4. 如使用 GPU，确认 CUDA 驱动正常
</details>

<details>
<summary><strong>🖥️ 程序无法启动</strong></summary>

**解决方案:**
1. 确认 Python 版本 3.6+
2. 检查是否在 Windows 系统运行
3. 以管理员身份运行程序
4. 确认所有依赖库已安装
</details>

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

### 开发环境设置

```bash
# 克隆项目
git clone https://github.com/ququ85005702/VeritasScribe.git
cd VeritasScribe

# 检查环境
python check_env.py

# 安装依赖
pip install -r requirements.txt

# 运行程序
python main.py
```


## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) - 强大的文字识别引擎
- [Small100](https://huggingface.co/alirezamsh/small100) - 高质量多语言翻译模型
- [PyTorch](https://pytorch.org/) - 深度学习框架
- [Tkinter](https://docs.python.org/3/library/tkinter.html) - Python GUI 工具包

---

<div align="center">

**VeritasScribe** - 让跨语言阅读变得简单

[![GitHub stars](https://img.shields.io/github/stars/your-repo/VeritasScribe?style=social)](https://github.com/your-repo/VeritasScribe)
[![GitHub forks](https://img.shields.io/github/forks/your-repo/VeritasScribe?style=social)](https://github.com/your-repo/VeritasScribe/fork)

Made with ❤️ for seamless multilingual experience

</div>
