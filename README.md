<div align="center">
  <img src="assets/icon.png" alt="专注学习助手 Logo" width="112" height="112" />
  <h1>专注学习助手 · Focus Study Assistant</h1>
  <p>一个安静、克制、零第三方运行依赖的桌面沉浸式专注学习面板。</p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/Dependencies-Zero-2E8B57" alt="Zero Runtime Dependencies" />
    <img src="https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white" alt="Windows" />
    <img src="https://img.shields.io/badge/License-MIT-D4AF37" alt="MIT License" />
  </p>
</div>

---

## 宣传片

<div align="center">
  <a href="https://github.com/Amati1as/focus-study-assistant/blob/main/docs/focus-study-promo.mp4">
    <img src="docs/promo-preview.gif" alt="专注学习助手官方宣传片动效预览" width="760" />
  </a>
  <p>
    🎬 <a href="https://github.com/Amati1as/focus-study-assistant/blob/main/docs/focus-study-promo.mp4">观看完整 1080p 有声宣传片（28s）</a> ·
    <a href="https://github.com/Amati1as/focus-study-assistant/raw/main/docs/focus-study-promo.mp4">下载高清 MP4</a>
  </p>
</div>

---

## 界面预览

<table>
  <tr>
    <td align="center"><strong>暗夜黑金（默认）</strong></td>
    <td align="center"><strong>暖纸护眼（浅色）</strong></td>
  </tr>
  <tr>
    <td><img src="docs/preview-dark.png" alt="暗夜黑金主题预览" /></td>
    <td><img src="docs/preview-light.png" alt="暖纸护眼主题预览" /></td>
  </tr>
</table>

---

## 主要特性

- **沉浸式 Kiosk 全屏体验**：自动查找本机 Edge / Chrome，并以独立的用户数据目录启动全屏无边框专注模式，不干扰日常浏览器标签与扩展。
- **黑金 / 暖纸双主题**：支持一键切换夜间黑金与日间暖纸护眼模式，自动记忆选择并防止页面加载闪烁。
- **实时时钟与小时进度**：大字号等宽数字时钟 + 本次学习正计时 + 每小时进度条，清晰感知时间流逝。
- **中英文名言与激励语轮播**：内置 30 条中英文名言与 8 条激励语（可在 `web/js/quotes.js` 中自由增删）。
- **本地专注统计**：自动记录 **今日专注时长**、**今日学习次数** 与 **连续打卡天数**（基于 `localStorage` 本地存储，无需注册或联网）。
- **学习工具自定义与一键启动**：直接在页面点击「自定义」即可图形化增删改学习工具（支持原生文件选择器选取 `.exe` / `.lnk`，也支持填写网址或系统命令，自动保存到本地 `config.json`），无需手动编辑 JSON。
- **防误触退出仪式感**：拦截意外关闭页面；点击「结束学习」时会给出当前专注时长挽留提示，并在退出时展示今日学习小结。
- **零第三方运行依赖**：核心仅使用 Python 3.10+ 标准库与原生 HTML / CSS / JavaScript，开箱即用。

---

## 项目结构

```text
focus-study-assistant/
├── assets/                   # 图标源文件与成品（SVG / PNG / ICO）
├── docs/                     # 预览截图与官方宣传片
├── focus_study/              # Python 本地启动器与 HTTP 服务包
│   ├── __init__.py
│   ├── __main__.py           # 命令行入口（支持 --no-kiosk / --no-browser / --port）
│   ├── browser.py            # Edge / Chrome 探测与 Kiosk 启动
│   ├── config.py             # 配置加载（自动读取或初始化 config.json）
│   └── server.py             # 本地静态资源与安全 API 服务（/api/apps, /api/launch, /api/quit）
├── scripts/
│   ├── build_icons.py        # 从 assets/icon.svg 生成 PNG / ICO 与网页图标
│   └── create_shortcut.py    # 一键生成带图标的 Windows 桌面快捷方式
├── tests/
│   └── test_server.py        # 标准库 unittest 单元测试
├── web/                      # 前端页面（HTML / CSS / JS / Web 图标）
├── config.example.json       # 配置模板（已纳入版本控制）
├── config.json               # 个人本地配置（已在 .gitignore 中忽略，不会上传）
├── pyproject.toml            # Python 标准打包与 CLI 元数据
├── start.bat                 # Windows 命令行兜底启动脚本
├── start.vbs                 # Windows 静默启动脚本（无控制台黑框）
└── LICENSE                   # MIT 开源协议
```

---

## 快速开始

### 1. 获取项目

```bash
git clone https://github.com/Amati1as/focus-study-assistant.git
cd focus-study-assistant
```

### 2. 启动

- **日常使用（推荐，无黑框）**：双击 `start.vbs`，或运行下方脚本生成桌面快捷方式（快捷方式直接调用 `pythonw.exe -m focus_study`，启动时不会闪出命令行窗口）。
- **选择你的学习工具**：首次启动时工具列表为空，点击卡片中的 **「+ 添加学习工具」** 或右上角的 **「+ 自定义」** 按钮，即可自行选择本地 `.exe` 程序、快捷方式或添加学习网页（自动写入本地 `config.json`）。
- **命令行启动**：

```bash
# 全屏沉浸模式
python -m focus_study

# 窗口调试模式（非全屏）
python -m focus_study --no-kiosk

# 仅启动本地服务，不自动弹窗
python -m focus_study --no-browser --port 18921
```

---

## `config.json` 配置说明

默认模板 `config.example.json` 初始化为 `"apps": []`（空工具列表），首次运行时会自动复制为 `config.json`。除了在页面内可视化添加，你也可以按如下格式手动编辑 `config.json`：

```json
{
  "port": 18921,
  "browser": "auto",
  "kiosk": true,
  "apps": [
    {
      "key": "notepad",
      "name": "记事本",
      "icon": "📝",
      "command": ["notepad.exe"]
    },
    {
      "key": "vscode",
      "name": "VS Code",
      "icon": "💻",
      "command": ["C:\\Users\\YourName\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"]
    },
    {
      "key": "notes",
      "name": "在线笔记",
      "icon": "🌐",
      "command": "https://notes.example.com"
    }
  ]
}
```

- `port`：本地服务端口，默认 `18921`。
- `browser`：`auto`（优先 Edge，其次 Chrome）、`edge`、`chrome` 或 `default`（系统默认浏览器）。
- `kiosk`：是否启用全屏沉浸模式（`true` / `false`）。
- `apps[].command`：
  - **数组形式** `["程序路径", "参数..."]`：直接启动 `.exe` 或 UWP 应用（如 `["explorer", "shell:appsFolder\\..."]`）。
  - **字符串形式** `"路径或网址"`：调用系统默认方式打开 `.lnk` 快捷方式、文件或网页。

---

## 实用脚本

### 创建桌面快捷方式（Windows）

```bash
# 默认生成到桌面：专注学习助手.lnk
python scripts/create_shortcut.py

# 或指定任意输出路径（例如替换已有快捷方式）
python scripts/create_shortcut.py --output "D:\Desktop\专注学习助手.lnk"
```

### 重新生成图标

修改 `assets/icon.svg` 后，安装可选依赖 `pillow` 并执行：

```bash
pip install pillow
python scripts/build_icons.py
```

---

## 运行测试

```bash
python -m unittest discover -s tests -v
```

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
