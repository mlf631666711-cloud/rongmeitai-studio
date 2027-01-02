<div align="center">
  <img src="assets/logo.png" width="96" height="96" alt="融媒台 Studio Logo" />
  <h1>融媒台 · RongMeiTai Studio</h1>
  <p><strong>本地多账号隔离 · 12 大内置平台 + 自定义站点自由扩展与置顶 · 流量诊断与选题参考中心</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
    <img src="https://img.shields.io/badge/Engine-Edge%20WebView2%20%2B%20QtWebEngine-00A1D6?style=flat-square" />
    <img src="https://img.shields.io/badge/Codecs-H.264%20%7C%20HEVC%20%7C%20AAC%20%7C%20VP9%20%7C%20AV1-10B981?style=flat-square" />
    <img src="https://img.shields.io/badge/Platforms-12%20内置%20%2B%20无限自定义-FF6B35?style=flat-square" />
    <img src="https://img.shields.io/badge/License-MIT-F5B759?style=flat-square" />
  </p>
</div>

---

一个用 **PySide6 + Windows 原生 Edge WebView2 / Qt WebEngine 双内核** 打造的本地自媒体创作与多平台矩阵发布工作台：**一次登录，长期有效**；完整支持 **H.264 / HEVC / AAC / VP9 / AV1 硬解播放与真全屏**，彻底解决 QtWebEngine 内嵌播放器黑屏/不兼容问题，告别开十几个浏览器标签反复扫码、多账号串号与数据分散的烦恼。

> **隐私优先**：所有登录态 Cookie、缓存与流量数据仅保存在你本机目录下的 `_profiles/`、`_profiles_wv2/` 与 `_state.json` 中，不经过任何第三方服务器。

---

## ✨ 界面预览

### 落日暗房（Sunset Studio · 默认暗色主题）
![落日暗房主题](docs/preview_sunset.png)

### 抹茶宣纸（Editorial Matcha · 暖浅色主题）
![抹茶宣纸主题](docs/preview_matcha.png)

### 选题参考库 & 霓虹胶片（Tokyo Cyber-Mist）
![选题参考库](docs/preview_topics.png)

---

## 🚀 核心特性

- **自定义平台配置 · 自由置顶固定与隐藏（v1.2 新增）**
  - **默认清爽不强制固定**：首次打开保持干净的 12 大内置平台，绝不塞满冷门站点。
  - **无限自定义扩展（`+ 添加平台`）**：支持添加**任意自定义平台网址**（自定义名称、副标题、首页/发布页 URL、国内外分组与图标标识色），并内置 **搜狐号 / 头条号 / 百家号 / 网易号 / 企鹅号 / 大鱼号 / CSDN / 掘金 / Threads / LinkedIn / Medium / Reddit** 等 12 个可选一键预设模板，点一下自动填好网址与配色。
  - **自由置顶固定与侧栏精简**：在侧栏右键任意平台，或点击左下角 **`管理`**，即可把常用平台（如自己加的搜狐号）**置顶固定**到顶部，也可**隐藏暂时用不到的内置平台**或随时恢复；所有自定义平台自动享有独立多账号隔离沙盒、Edge WebView2 全编码播放、Cookie 导入与数据中心联动。
- **双渲染内核 · 彻底解决内嵌播放器不兼容（v1.1 新增）**
  - **Windows 原生 Edge WebView2 全编码内核（默认）**：纯 Python `ctypes` + COM 零额外依赖直连系统 Edge WebView2 运行时，完整支持 **H.264 (AVC) / HEVC (H.265) / AAC / VP9 / AV1 / MSE / GPU 硬件解码与 HTML5 真全屏播放**，B站、抖音、小红书、微博、快手、YouTube、TikTok 视频全部原生丝滑播放。
  - **一键热切内核 + 编解码实时诊断**：点击底部状态栏 `● Edge WebView2 · 全编码 ▾` 即可在 `Edge WebView2` 与 `QtWebEngine（保留旧版登录态）` 之间实时切换，并可随时打开编解码诊断面板查看各项格式支持状态。
- **12 大国内外主流平台一站直达**
  - **国内 8 大平台**：B站 / 小红书 / 抖音 / 视频号 / 公众号 / 微博 / 快手 / 知乎
  - **海外 4 大平台**：YouTube (YouTube Studio) / X (Twitter) / TikTok Studio / Instagram（自动跟随 Windows 系统代理）
  - 全部配备纯 SVG 高分矢量图标，支持左侧按 `全部 12 / 国内 8 / 海外 4` 一键筛选与侧栏折叠模式（`Ctrl+B`）。
- **多账号矩阵彻底隔离（账号 1 / 账号 2 / 账号 3 / 无限扩展）**
  - 每个 `账号 × 平台` 拥有独立的 Chromium Persistent Profile，互不串号、按需懒加载不占内存。
  - 支持自定义账号名称、标识色、右键管理与一键清除单平台登录态。
- **数据汇总、智能流量诊断与选题参考中心（`Ctrl+D`）**
  - 非对称 Bento 主次视觉布局：焦点播放大卡 + 3 项核心指标 + TOP 1 爆款标杆卡 + 快捷平台入口网。
  - 支持在「当前账号」与「全矩阵汇总」间一键切换；支持一键抓取已登录 B站等平台的实时播放与稿件明细，自动生成 3 秒跳出/播粉转化/爆款基因等诊断建议。
  - 内置 **选题参考库**，支持 `灵感池 → 制作中 → 已发布` 流转、记录前 3 秒钩子与互动指令，点「去发布」自动复制标题并直达发布页。
- **4 套精选去 AI 味渐变配色主题（左下角色球实时热切）**
  - 🌅 落日暗房 (`Sunset Studio`) · 🎞️ 霓虹胶片 (`Tokyo Cyber-Mist`) · 🍵 抹茶宣纸 (`Editorial Matcha`) · 🍊 工业橘钛 (`Dieter Industrial`)，自动联动 Windows 原生深/浅标题栏。
- **海外 Google 登录友好方案**
  - 内置独立 OAuth 授权弹窗（保留 `window.opener`）、支持粘贴导入浏览器 Cookie（Cookie-Editor JSON / Netscape / Header），并支持为海外平台拉起带独立 `--user-data-dir` 的隔离 Chrome 应用窗口。

---

## 📦 快速开始

### 1. 环境准备
需要 Python 3.10+（推荐 Python 3.11 ~ 3.13）：

```bash
git clone https://github.com/mlf631666711-cloud/rongmeitai-studio.git
cd rongmeitai-studio
pip install -r requirements.txt
```

### 2. 启动程序

```bash
python app.py
```

Windows 也可以直接双击 `start.bat` 无黑窗启动。

---

## ⌨️ 常用快捷键

| 功能 | 快捷键 |
|---|---|
| 数据汇总与选题中心 | `Ctrl+D` |
| 快速切换平台 | `Ctrl+1` ~ `Ctrl+9` |
| 快速切换账号 | `Alt+1` ~ `Alt+9` |
| 收起 / 展开侧栏 | `Ctrl+B` |
| 网页后退 / 前进 | `Alt+←` / `Alt+→` |
| 刷新 / 停止加载 | `F5` / `Ctrl+R` |
| 页面缩放 / 重置 | `Ctrl++` / `Ctrl+-` / `Ctrl+0` |
| 退出视频全屏 | `Esc` |

---

## 📁 项目结构

```text
rongmeitai-studio/
├── app.py              # 主窗口、双内核管理、多账号隔离、全屏视频与海外登录同步
├── webview2_view.py    # Windows 原生 Edge WebView2 嵌入视图（零额外依赖 · 全编码播放）
├── dashboard.py        # 数据汇总、实时采集、智能诊断与选题参考库
├── styles.py           # 4 套创意主题配色与梯度 QSS 样式系统
├── icons.py            # 纯 SVG 品牌 Logo、12 大内置图标、自定义平台徽章与多尺寸 ICO 导出器
├── assets/             # 导出的 logo.svg / logo.png / rongmeitai.ico
├── docs/               # README 预览截图
├── requirements.txt    # Python 依赖
├── start.bat           # Windows 通用启动脚本
└── LICENSE             # MIT 开源协议
```

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源，欢迎 Star、Fork 与二次定制！
