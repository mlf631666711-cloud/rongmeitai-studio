# -*- coding: utf-8 -*-
"""融媒台 · 多平台矩阵内容发布工作台（双内核：Edge WebView2 全编码 + QtWebEngine）
- 双渲染内核：Windows 默认采用系统原生 Edge WebView2（完整支持 H.264 / HEVC / AAC / 硬解 / 全屏视频），
  同时支持一键切回 QtWebEngine 兼容模式（无损保留旧版 _profiles/<pid>/ 登录态）。
- 多账号完全隔离：账号 1 / 账号 2 / 账号 3 / ... 各平台独立存储，互不串号。
- 12 大平台：国内 8 大创作平台 + 海外 4 大平台（YouTube / X / TikTok / Instagram）。
- 内置「数据汇总 · 智能流量诊断 · 选题参考库」工作台。
"""
import ctypes
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

# 在创建 QApplication 之前注入 Chromium 媒体/GPU 加速参数（用于 QtWebEngine 兼容模式）
_EXTRA_FLAGS = (
    "--autoplay-policy=no-user-gesture-required "
    "--enable-gpu-rasterization "
    "--ignore-gpu-blocklist "
    "--disable-blink-features=AutomationControlled"
)
if _EXTRA_FLAGS not in os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", ""):
    cur_flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "").strip()
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = f"{cur_flags} {_EXTRA_FLAGS}".strip()

from PySide6.QtCore import Qt, QUrl, QTimer, QSize, QPoint, QDateTime, Signal
from PySide6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PySide6.QtNetwork import QNetworkProxyFactory, QNetworkCookie
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QListWidgetItem, QPushButton, QStackedWidget,
    QLabel, QMessageBox, QFrame, QProgressBar, QDialog, QLineEdit,
    QMenu, QTextEdit, QComboBox, QScrollArea, QGridLayout
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineSettings

import icons
from styles import ACCOUNT_COLORS, THEMES, THEME_ORDER, DEFAULT_THEME, get_theme, build_qss
from dashboard import AnalyticsStore, DashboardWidget, BILI_SYNC_JS, GENERIC_DOM_SYNC_JS, get_sync_js, sanitize_auto_metric
from webview2_view import WebView2View, detect_webview2_runtime

BASE = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("RMT_DATA_DIR", str(BASE))).resolve()
ASSETS_DIR = BASE / "assets"
PROF_DIR = DATA_DIR / "_profiles"
PROF_DIR.mkdir(parents=True, exist_ok=True)
WV2_PROF_DIR = DATA_DIR / "_profiles_wv2"
STATE_FILE = DATA_DIR / "_state.json"

CODEC_DIAG_JS = r"""
(() => {
  const vid = document.createElement('video');
  const checks = [
    ['H.264 + AAC (MP4 主流视频)', 'video/mp4; codecs="avc1.42E01E, mp4a.40.2"'],
    ['H.264 High (1080P/60fps)', 'video/mp4; codecs="avc1.640028"'],
    ['HEVC / H.265 (4K 高清)', 'video/mp4; codecs="hev1.1.6.L93.B0"'],
    ['AAC 音频 (mp4a.40.2)', 'audio/mp4; codecs="mp4a.40.2"'],
    ['VP9 + Opus (YouTube/B站)', 'video/webm; codecs="vp9, opus"'],
    ['AV1 (新一代高压缩编码)', 'video/mp4; codecs="av01.0.04M.08"'],
  ];
  const items = checks.map(([label, mime]) => ({
    label,
    mime,
    canPlay: vid.canPlayType(mime) || '',
    mse: typeof MediaSource !== 'undefined' ? !!MediaSource.isTypeSupported(mime) : false,
  }));
  return JSON.stringify({
    ua: navigator.userAgent,
    hasMSE: typeof MediaSource !== 'undefined',
    hasFullscreen: !!(document.fullscreenEnabled || document.webkitFullscreenEnabled),
    items,
  });
})()
"""

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

PLATFORMS = [
    # ---- 国内 8 大平台 ----
    {
        "id": "bilibili", "name": "B站", "sub": "创作中心", "region": "domestic", "color": "#00A1D6",
        "home": "https://member.bilibili.com/platform/home",
        "publish": "https://member.bilibili.com/platform/upload/video/frame",
        "cookies": ["SESSDATA"], "login": ["passport.bilibili.com"],
    },
    {
        "id": "xiaohongshu", "name": "小红书", "sub": "创作者服务", "region": "domestic", "color": "#FF2442",
        "home": "https://creator.xiaohongshu.com/new/home",
        "publish": "https://creator.xiaohongshu.com/publish/publish",
        "cookies": ["web_session"], "login": ["/login"],
    },
    {
        "id": "douyin", "name": "抖音", "sub": "创作者中心", "region": "domestic", "color": "#FE2C55",
        "home": "https://creator.douyin.com/creator-micro/home",
        "publish": "https://creator.douyin.com/creator-micro/content/upload",
        "cookies": ["sessionid", "sessionid_ss"], "login": ["/login"],
    },
    {
        "id": "channels", "name": "视频号", "sub": "助手后台", "region": "domestic", "color": "#FA9D3B",
        "home": "https://channels.weixin.qq.com/platform",
        "publish": "https://channels.weixin.qq.com/platform/post/create",
        "cookies": ["sessionid"], "login": ["login.html"],
    },
    {
        "id": "mp", "name": "公众号", "sub": "公众平台", "region": "domestic", "color": "#07C160",
        "home": "https://mp.weixin.qq.com/",
        "publish": "https://mp.weixin.qq.com/",
        "cookies": ["slave_sid"], "login": [],
    },
    {
        "id": "weibo", "name": "微博", "sub": "微博创作", "region": "domestic", "color": "#E6162D",
        "home": "https://weibo.com/",
        "publish": "https://weibo.com/",
        "cookies": ["SUB"], "login": ["login"],
    },
    {
        "id": "kuaishou", "name": "快手", "sub": "创作者平台", "region": "domestic", "color": "#FF5000",
        "home": "https://cp.kuaishou.com/",
        "publish": "https://cp.kuaishou.com/article/publish/video",
        "cookies": ["kuaishou.web.cp.api_st", "kuaishou.web.cp.api_ph"], "login": ["/login"],
    },
    {
        "id": "zhihu", "name": "知乎", "sub": "专栏写作", "region": "domestic", "color": "#0066FF",
        "home": "https://zhuanlan.zhihu.com/writer",
        "publish": "https://zhuanlan.zhihu.com/write",
        "cookies": ["z_c0"], "login": ["/signin"],
    },
    # ---- 海外 4 大平台 ----
    {
        "id": "youtube", "name": "YouTube", "sub": "YouTube Studio", "region": "overseas", "color": "#FF2020",
        "home": "https://studio.youtube.com/",
        "publish": "https://www.youtube.com/upload",
        "cookies": ["SID", "__Secure-3PSID", "SAPISID", "LOGIN_INFO"],
        "login": ["accounts.google.com"],
    },
    {
        "id": "x", "name": "X / Twitter", "sub": "海外社媒发布", "region": "overseas", "color": "#E2E8F0",
        "home": "https://x.com/home",
        "publish": "https://x.com/compose/post",
        "cookies": ["auth_token", "ct0"],
        "login": ["/i/flow/login", "/login"],
    },
    {
        "id": "tiktok", "name": "TikTok", "sub": "TikTok Studio", "region": "overseas", "color": "#25F4EE",
        "home": "https://www.tiktok.com/tiktokstudio",
        "publish": "https://www.tiktok.com/tiktokstudio/upload",
        "cookies": ["sessionid", "sid_tt", "sessionid_ss"],
        "login": ["/login"],
    },
    {
        "id": "instagram", "name": "Instagram", "sub": "视觉与 Reels", "region": "overseas", "color": "#E1306C",
        "home": "https://www.instagram.com/",
        "publish": "https://www.instagram.com/",
        "cookies": ["sessionid", "ds_user_id"],
        "login": ["/accounts/login"],
    },
]

# 可选自定义平台一键预设模板（绝不强制固定在侧栏，用户按需点选添加）
PLATFORM_PRESETS = [
    {"slug": "sohu", "name": "搜狐号", "sub": "搜狐自媒体后台", "region": "domestic", "color": "#F59E0B",
     "home": "https://mp.sohu.com/", "publish": "https://mp.sohu.com/"},
    {"slug": "toutiao", "name": "头条号", "sub": "今日头条创作", "region": "domestic", "color": "#F04142",
     "home": "https://mp.toutiao.com/", "publish": "https://mp.toutiao.com/profile_v4/graphic/publish"},
    {"slug": "baijiahao", "name": "百家号", "sub": "百度创作者平台", "region": "domestic", "color": "#2932E1",
     "home": "https://baijiahao.baidu.com/", "publish": "https://baijiahao.baidu.com/builder/rc/edit"},
    {"slug": "netease", "name": "网易号", "sub": "网易自媒体", "region": "domestic", "color": "#D43C33",
     "home": "https://mp.163.com/", "publish": "https://mp.163.com/"},
    {"slug": "qqom", "name": "企鹅号", "sub": "腾讯内容开放平台", "region": "domestic", "color": "#12B7F5",
     "home": "https://om.qq.com/", "publish": "https://om.qq.com/"},
    {"slug": "dayu", "name": "大鱼号", "sub": "阿里文娱创作", "region": "domestic", "color": "#FF6A00",
     "home": "https://mp.dayu.com/", "publish": "https://mp.dayu.com/"},
    {"slug": "csdn", "name": "CSDN", "sub": "开发者博客创作", "region": "domestic", "color": "#FC5531",
     "home": "https://mp.csdn.net/", "publish": "https://editor.csdn.net/md/"},
    {"slug": "juejin", "name": "掘金", "sub": "技术社区创作", "region": "domestic", "color": "#1E80FF",
     "home": "https://juejin.cn/creator/home", "publish": "https://juejin.cn/editor/drafts/new"},
    {"slug": "threads", "name": "Threads", "sub": "Meta 海外轻社交", "region": "overseas", "color": "#334155",
     "home": "https://www.threads.net/", "publish": "https://www.threads.net/"},
    {"slug": "linkedin", "name": "LinkedIn", "sub": "海外职场内容", "region": "overseas", "color": "#0A66C2",
     "home": "https://www.linkedin.com/feed/", "publish": "https://www.linkedin.com/feed/"},
    {"slug": "medium", "name": "Medium", "sub": "英文深度专栏", "region": "overseas", "color": "#10B981",
     "home": "https://medium.com/", "publish": "https://medium.com/new-story"},
    {"slug": "reddit", "name": "Reddit", "sub": "海外社区发帖", "region": "overseas", "color": "#FF4500",
     "home": "https://www.reddit.com/", "publish": "https://www.reddit.com/submit"},
]

PLATFORM_COLORS = [
    "#F59E0B", "#FF6B35", "#F04142", "#E1306C", "#A855F7",
    "#2932E1", "#00A1D6", "#10B981", "#06B6D4", "#475569",
]


def set_windows_titlebar_dark(hwnd: int, dark: bool = True):
    """在 Windows 10/11 上根据当前主题同步切换原生标题栏深/浅色。"""
    if sys.platform != "win32":
        return
    try:
        dwmapi = ctypes.windll.dwmapi
        val = ctypes.c_int(1 if dark else 0)
        if dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val)) != 0:
            dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


def enable_windows_dark_titlebar(hwnd: int):
    set_windows_titlebar_dark(hwnd, True)


def set_windows_app_id():
    """设置独立 AppUserModelID，确保任务栏显示融媒台自定义图标而非 Python 默认图标。"""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RongMeiTai.Studio.Desktop.2")
    except Exception:
        pass


def find_system_chromium() -> str:
    """查找本机已安装的 Chrome 或 Edge，用于海外平台独立账号隔离窗口。"""
    candidates = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return ""


def parse_cookies_text(raw_text: str, default_domain: str) -> list:
    """解析 3 种常见浏览器导出格式：
    1) Cookie-Editor / EditThisCookie JSON 数组（或 {"cookies": [...]}）
    2) Netscape cookies.txt
    3) Chrome/Edge DevTools 复制的 Cookie 请求头 (k1=v1; k2=v2)
    返回 [{"name", "value", "domain", "path", "secure", "httpOnly", "expires"}] 列表。
    """
    text = raw_text.strip()
    if not text:
        return []

    # 1. JSON 格式
    if text.startswith("[") or text.startswith("{"):
        try:
            obj = json.loads(text)
            if isinstance(obj, dict) and isinstance(obj.get("cookies"), list):
                obj = obj["cookies"]
            if isinstance(obj, list):
                out = []
                for item in obj:
                    if not isinstance(item, dict):
                        continue
                    name = str(item.get("name", "")).strip()
                    val = str(item.get("value", ""))
                    if not name:
                        continue
                    dom = str(item.get("domain", "") or default_domain).strip()
                    path = str(item.get("path", "/") or "/")
                    exp = item.get("expirationDate") or item.get("expires")
                    try:
                        exp_ts = int(float(exp)) if exp is not None else 0
                    except Exception:
                        exp_ts = 0
                    out.append({
                        "name": name,
                        "value": val,
                        "domain": dom,
                        "path": path,
                        "secure": bool(item.get("secure", True)),
                        "httpOnly": bool(item.get("httpOnly", False)),
                        "expires": exp_ts,
                    })
                if out:
                    return out
        except Exception:
            pass

    # 2. Netscape cookies.txt 格式（制表符 7 列）
    netscape = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7:
            dom, _flag, path, sec, exp, name, val = parts[:7]
            try:
                exp_ts = int(float(exp))
            except Exception:
                exp_ts = 0
            if name.strip():
                netscape.append({
                    "name": name.strip(),
                    "value": val,
                    "domain": dom.strip() or default_domain,
                    "path": path.strip() or "/",
                    "secure": sec.strip().upper() == "TRUE",
                    "httpOnly": False,
                    "expires": exp_ts,
                })
    if netscape:
        return netscape

    # 3. Raw Cookie Header 格式（支持带前缀 "Cookie: ..."）
    hdr = re.sub(r"^cookie\s*:\s*", "", text, flags=re.IGNORECASE).replace("\n", ";")
    out = []
    for seg in hdr.split(";"):
        seg = seg.strip()
        if "=" not in seg:
            continue
        k, v = seg.split("=", 1)
        k = k.strip()
        if not k:
            continue
        out.append({
            "name": k,
            "value": v.strip(),
            "domain": default_domain,
            "path": "/",
            "secure": True,
            "httpOnly": False,
            "expires": 0,
        })
    return out


class OAuthPopupWindow(QMainWindow):
    """用于承载 Google / X / TikTok 等第三方 OAuth 登录弹窗，完整保留 window.opener。"""

    def __init__(self, profile: QWebEngineProfile, parent=None):
        super().__init__(parent)
        self.setWindowTitle("融媒台 · 账号授权登录")
        self.setWindowIcon(icons.brand_icon())
        self.resize(560, 720)
        self.view = QWebEngineView(self)
        page = QWebEnginePage(profile, self.view)
        page.windowCloseRequested.connect(self.close)
        self.view.setPage(page)
        self.view.titleChanged.connect(lambda t: self.setWindowTitle(f"授权登录 · {t}" if t else "融媒台 · 账号授权登录"))
        self.setCentralWidget(self.view)

    def showEvent(self, event):
        super().showEvent(event)
        enable_windows_dark_titlebar(int(self.winId()))


class CookieImportDialog(QDialog):
    """将外部 Chrome / Edge 的登录 Cookie 同步导入到当前账号的内置平台空间。"""

    def __init__(self, platform_name: str, acc_name: str, default_domain: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"同步外部登录 · {platform_name}")
        self.setFixedWidth(540)
        self.default_domain = default_domain

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(11)

        hdr = QLabel(f"将外部浏览器登录态同步到「{acc_name} · {platform_name}」")
        hdr.setStyleSheet("font-size:15px;font-weight:700;color:#F8FAFC;")
        lay.addWidget(hdr)

        guide = QLabel(
            "因为系统浏览器（Chrome/Edge）与融媒台内置窗口登录态相互隔离，在外部登录后请按以下任一方式粘贴 Cookie：\n"
            "• 推荐：在 Chrome/Edge 装 Cookie-Editor 扩展 → 打开已登录的 YouTube/X 页面 → 点 Export → Export as JSON → 粘贴到下方\n"
            "• 或免插件：按 F12 → Network → 随便点一个请求 → 复制 Request Headers 里的 Cookie 整行粘贴到下方"
        )
        guide.setWordWrap(True)
        guide.setStyleSheet(
            "background:#0D121C;color:#94A3B8;border:1px solid #1E293B;"
            "border-radius:8px;padding:10px 12px;font-size:12px;line-height:1.5;"
        )
        lay.addWidget(guide)

        self.ed = QTextEdit()
        self.ed.setFixedHeight(170)
        self.ed.setPlaceholderText(
            "支持直接粘贴：\n"
            "1. Cookie-Editor 导出的 JSON 数组\n"
            "2. Netscape cookies.txt\n"
            "3. DevTools 复制的 Cookie 请求头（例如 SID=xxx; SAPISID=xxx; ...）"
        )
        lay.addWidget(self.ed)

        self.preview_lbl = QLabel("等待粘贴 Cookie 内容...")
        self.preview_lbl.setStyleSheet("color:#64748B;font-size:12px;")
        self.ed.textChanged.connect(self._on_text_changed)
        lay.addWidget(self.preview_lbl)

        btns = QHBoxLayout()
        btn_paste = QPushButton("从剪贴板粘贴", objectName="toolBtn")
        btn_paste.setCursor(Qt.PointingHandCursor)
        btn_paste.clicked.connect(lambda: self.ed.setPlainText(QApplication.clipboard().text()))
        btns.addWidget(btn_paste)
        btns.addStretch(1)

        bc = QPushButton("取消", objectName="toolBtn")
        bc.setCursor(Qt.PointingHandCursor)
        bc.clicked.connect(self.reject)
        self.bo = QPushButton("导入并刷新页面", objectName="publishBtn")
        self.bo.setCursor(Qt.PointingHandCursor)
        self.bo.clicked.connect(self._on_ok)
        btns.addWidget(bc)
        btns.addWidget(self.bo)
        lay.addLayout(btns)

        self.parsed = []

    def showEvent(self, event):
        super().showEvent(event)
        enable_windows_dark_titlebar(int(self.winId()))

    def _on_text_changed(self):
        self.parsed = parse_cookies_text(self.ed.toPlainText(), self.default_domain)
        if self.parsed:
            domains = sorted({c["domain"] for c in self.parsed})
            self.preview_lbl.setText(
                f"✓ 已识别 {len(self.parsed)} 条 Cookie（域名：{', '.join(domains[:3])}{' 等' if len(domains) > 3 else ''}）"
            )
            self.preview_lbl.setStyleSheet("color:#34D399;font-size:12px;font-weight:600;")
        else:
            self.preview_lbl.setText("未识别到有效 Cookie，请检查粘贴内容。")
            self.preview_lbl.setStyleSheet("color:#94A3B8;font-size:12px;")

    def _on_ok(self):
        self.parsed = parse_cookies_text(self.ed.toPlainText(), self.default_domain)
        if not self.parsed:
            QMessageBox.warning(self, "格式无法识别", "没有识别到有效的 Cookie 内容，请重新复制后粘贴。")
            return
        self.accept()


class _PopupRedirectPage(QWebEnginePage):
    """捕获普通 target=_blank 跳转并在当前主视图内加载，避免新窗口丢失或无响应。"""

    def __init__(self, profile, target_view: QWebEngineView):
        super().__init__(profile, target_view)
        self._target_view = target_view
        self.urlChanged.connect(self._on_redirect)

    def _on_redirect(self, url: QUrl):
        if url.isValid() and url.toString() not in ("", "about:blank"):
            self._target_view.load(url)
            QTimer.singleShot(0, self.deleteLater)


class PlatformView(QWebEngineView):
    """QtWebEngine 平台浏览器视图（统一接口，支持媒体硬件加速、全屏、OAuth 弹窗）。"""

    urlChangedStr = Signal(str)
    fullScreenChanged = Signal(bool)
    cookiesUpdated = Signal(object)
    zoomChanged = Signal(float)

    def __init__(self, profile: QWebEngineProfile, parent=None):
        super().__init__(parent)
        self._profile = profile
        self._redirect_holders = []
        self._oauth_popups = []
        page = QWebEnginePage(profile, self)
        self.setPage(page)

        s = page.settings()
        for attr, val in [
            (QWebEngineSettings.LocalStorageEnabled, True),
            (QWebEngineSettings.JavascriptCanOpenWindows, True),
            (QWebEngineSettings.FullScreenSupportEnabled, True),
            (QWebEngineSettings.PlaybackRequiresUserGesture, False),
            (QWebEngineSettings.WebGLEnabled, True),
            (QWebEngineSettings.Accelerated2dCanvasEnabled, True),
            (QWebEngineSettings.PluginsEnabled, True),
            (QWebEngineSettings.AllowRunningInsecureContent, True),
        ]:
            try:
                s.setAttribute(attr, val)
            except Exception:
                pass

        page.fullScreenRequested.connect(self._on_fullscreen_requested)
        page.featurePermissionRequested.connect(self._on_feature_permission)
        self.urlChanged.connect(lambda u: self.urlChangedStr.emit(u.toString()))
        self.setStyleSheet("background:#110E13;")

    def _on_fullscreen_requested(self, req):
        req.accept()
        self.fullScreenChanged.emit(bool(req.toggleOn()))

    def _on_feature_permission(self, origin: QUrl, feature):
        # 自动授予媒体/剪贴板/全屏相关权限，避免视频播放器或复制按钮静默失效
        self.page().setFeaturePermission(
            origin, feature, QWebEnginePage.PermissionGrantedByUser
        )

    def engine_name(self) -> str:
        return "qtwebengine"

    def load_url(self, url_str: str):
        if url_str:
            self.load(QUrl(url_str))

    def current_url_str(self) -> str:
        return self.url().toString()

    def can_go_back(self) -> bool:
        return self.history().canGoBack()

    def can_go_forward(self) -> bool:
        return self.history().canGoForward()

    def get_zoom(self) -> float:
        return float(self.zoomFactor())

    def set_zoom(self, factor: float):
        nf = max(0.5, min(2.0, round(float(factor), 2)))
        self.setZoomFactor(nf)
        self.zoomChanged.emit(nf)

    def run_js(self, script: str, callback=None):
        if callback is None:
            self.page().runJavaScript(script)
        else:
            self.page().runJavaScript(script, callback)

    def import_cookies(self, items: list, default_domain: str) -> int:
        store = self._profile.cookieStore()
        fallback_exp = QDateTime.currentDateTimeUtc().addDays(180)
        count = 0
        for item in items:
            qc = QNetworkCookie(
                item["name"].encode("utf-8"),
                item["value"].encode("utf-8"),
            )
            dom = item["domain"] or default_domain
            path = item["path"] or "/"
            qc.setDomain(dom)
            qc.setPath(path)
            qc.setSecure(bool(item.get("secure", True)))
            qc.setHttpOnly(bool(item.get("httpOnly", False)))
            if item.get("expires") and item["expires"] > 0:
                qc.setExpirationDate(QDateTime.fromSecsSinceEpoch(int(item["expires"])))
            else:
                qc.setExpirationDate(fallback_exp)
            origin_host = dom.lstrip(".")
            origin = QUrl(f"https://{origin_host}{path}")
            store.setCookie(qc, origin)
            count += 1
        return count

    def clear_all_cookies(self):
        self._profile.cookieStore().deleteAllCookies()
        try:
            self._profile.clearHttpCache()
        except Exception:
            pass

    def refresh_cookies(self, url_hint: str = ""):
        pass

    def exit_fullscreen(self):
        self.page().runJavaScript("if (document.fullscreenElement) { document.exitFullscreen().catch(()=>{}); }")

    def notify_parent_moved(self):
        pass

    def close_view(self):
        for p in list(self._oauth_popups):
            try:
                p.close()
            except Exception:
                pass
        self._oauth_popups.clear()
        self.setPage(None)

    def createWindow(self, win_type):
        # Google / X / TikTok 第三方 OAuth 登录会以 Dialog/Window 弹窗形式打开，需保留 window.opener
        if win_type in (
            QWebEnginePage.WebBrowserDialog,
            QWebEnginePage.WebDialog,
            QWebEnginePage.WebBrowserWindow,
        ):
            popup = OAuthPopupWindow(self._profile, self.window())
            self._oauth_popups.append(popup)
            popup.destroyed.connect(
                lambda _=None, p=popup: self._oauth_popups.remove(p) if p in self._oauth_popups else None
            )
            popup.show()
            return popup.view

        tmp = QWebEngineView(self)
        tmp.hide()
        rp = _PopupRedirectPage(self._profile, self)
        tmp.setPage(rp)
        holder = (tmp, rp)
        self._redirect_holders.append(holder)

        def _cleanup(_=None, h=holder):
            if h in self._redirect_holders:
                self._redirect_holders.remove(h)
            h[0].deleteLater()

        rp.destroyed.connect(_cleanup)
        QTimer.singleShot(15000, _cleanup)
        return tmp


class CodecDiagDialog(QDialog):
    """内核编解码与播放器兼容性实时诊断对话框。"""

    def __init__(self, engine: str, wv2_info: dict, diag_data: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("融媒台 · 内嵌播放器编解码诊断")
        self.setFixedWidth(540)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(12)

        is_wv2 = (engine == "webview2")
        ver = wv2_info.get("version", "") if is_wv2 else ""
        title = QLabel(
            f"当前内核：Edge WebView2 全编码内核 {ver}".strip()
            if is_wv2 else "当前内核：QtWebEngine（开源精简内核）"
        )
        title.setStyleSheet("font-size:15px;font-weight:700;")
        lay.addWidget(title)

        tip = QLabel(
            "Edge WebView2 原生调用系统 Edge 浏览器内核，完整支持 H.264 / HEVC / AAC / 硬解与真全屏播放，"
            "彻底解决 B站、抖音、小红书、微博、YouTube 等站点视频黑屏或提示「浏览器不支持」的问题。"
            if is_wv2 else
            "PySide6 内置 QtWebEngine 未编译专有编码器（缺少 H.264 / HEVC / AAC），"
            "仅支持 VP9 / AV1 / Opus。建议在 Windows 上切换为「Edge WebView2 全编码内核」。"
        )
        tip.setWordWrap(True)
        tip.setStyleSheet("font-size:12px;opacity:0.85;")
        lay.addWidget(tip)

        items = (diag_data or {}).get("items", [])
        if items:
            box = QFrame()
            box.setObjectName("diagBox")
            box.setStyleSheet(
                "QFrame#diagBox{border:1px solid rgba(148,163,184,0.22);border-radius:10px;padding:6px;}"
            )
            bv = QVBoxLayout(box)
            bv.setContentsMargins(12, 10, 12, 10)
            bv.setSpacing(7)
            for it in items:
                row = QHBoxLayout()
                lbl = QLabel(it["label"])
                lbl.setStyleSheet("font-size:12px;font-weight:600;")
                ok = bool(it.get("canPlay")) and bool(it.get("mse"))
                st = QLabel("✓ 原生支持 (MSE)" if ok else "✕ 不支持")
                st.setStyleSheet(
                    "color:#34D399;font-size:12px;font-weight:700;"
                    if ok else "color:#F87171;font-size:12px;font-weight:700;"
                )
                row.addWidget(lbl, 1)
                row.addWidget(st)
                bv.addLayout(row)
            lay.addWidget(box)
        else:
            empty = QLabel("请先打开任意一个平台页面，再查看实时编解码检测结果。")
            empty.setStyleSheet("font-size:12px;opacity:0.75;")
            lay.addWidget(empty)

        ua = (diag_data or {}).get("ua", "")
        if ua:
            ua_lbl = QLabel(f"UA：{ua}")
            ua_lbl.setWordWrap(True)
            ua_lbl.setStyleSheet("font-size:11px;opacity:0.65;")
            lay.addWidget(ua_lbl)

        btns = QHBoxLayout()
        btns.addStretch(1)
        ok_btn = QPushButton("知道了", objectName="publishBtn")
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.clicked.connect(self.accept)
        btns.addWidget(ok_btn)
        lay.addLayout(btns)

    def showEvent(self, event):
        super().showEvent(event)
        enable_windows_dark_titlebar(int(self.winId()))


class AccountDialog(QDialog):
    """新建 / 编辑账号对话框（支持自定义名称与标识色）。"""

    def __init__(self, title: str, default_name: str, default_color: str,
                 confirm_text: str = "确定", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedWidth(360)
        self.setModal(True)
        self.selected_color = default_color

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(14)

        hdr = QLabel(title)
        hdr.setStyleSheet("font-size:15px;font-weight:700;color:#F8FAFC;")
        lay.addWidget(hdr)

        sub = QLabel("每个账号拥有独立的本地登录空间，切换时互不串号。")
        sub.setWordWrap(True)
        sub.setStyleSheet("font-size:12px;color:#64748B;")
        lay.addWidget(sub)

        lbl_name = QLabel("账号名称")
        lbl_name.setStyleSheet("font-size:12px;font-weight:600;color:#CBD5E1;")
        lay.addWidget(lbl_name)

        self.name_edit = QLineEdit(default_name)
        self.name_edit.setPlaceholderText("例如：账号 2 / 海外号 / 品牌号")
        self.name_edit.setMaxLength(18)
        self.name_edit.selectAll()
        self.name_edit.returnPressed.connect(self._on_accept)
        lay.addWidget(self.name_edit)

        lbl_color = QLabel("账号标识色")
        lbl_color.setStyleSheet("font-size:12px;font-weight:600;color:#CBD5E1;")
        lay.addWidget(lbl_color)

        color_row = QHBoxLayout()
        color_row.setSpacing(10)
        self._color_btns = []
        for hex_c, cname in ACCOUNT_COLORS:
            b = QPushButton()
            b.setFixedSize(30, 30)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(cname)
            b.clicked.connect(lambda _=False, c=hex_c: self._pick_color(c))
            self._color_btns.append((hex_c, b))
            color_row.addWidget(b)
        color_row.addStretch(1)
        lay.addLayout(color_row)
        self._refresh_color_btns()

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch(1)
        btn_cancel = QPushButton("取消")
        btn_cancel.setObjectName("toolBtn")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)

        self.btn_ok = QPushButton(confirm_text)
        self.btn_ok.setObjectName("publishBtn")
        self.btn_ok.setCursor(Qt.PointingHandCursor)
        self.btn_ok.setDefault(True)
        self.btn_ok.clicked.connect(self._on_accept)

        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(self.btn_ok)
        lay.addSpacing(4)
        lay.addLayout(btn_row)

    def showEvent(self, event):
        super().showEvent(event)
        enable_windows_dark_titlebar(int(self.winId()))
        self.name_edit.setFocus()

    def _pick_color(self, hex_c: str):
        self.selected_color = hex_c
        self._refresh_color_btns()

    def _refresh_color_btns(self):
        for hex_c, btn in self._color_btns:
            if hex_c == self.selected_color:
                btn.setStyleSheet(
                    f"background:{hex_c};border-radius:15px;"
                    "border:3px solid #F8FAFC;"
                )
            else:
                btn.setStyleSheet(
                    f"background:{hex_c};border-radius:15px;"
                    "border:2px solid transparent;"
                )

    def _on_accept(self):
        if not self.name_edit.text().strip():
            self.name_edit.setFocus()
            return
        self.accept()

    def result_data(self):
        return self.name_edit.text().strip(), self.selected_color


def _normalize_url(raw: str) -> str:
    u = (raw or "").strip()
    if not u:
        return ""
    if not re.match(r"^https?://", u, flags=re.IGNORECASE):
        u = "https://" + u
    return u


class PlatformConfigDialog(QDialog):
    """添加 / 编辑用户自定义平台配置（支持可选常用预设一键填入，不强制固定）。"""

    def __init__(self, existing: dict = None, is_dark: bool = True, parent=None):
        super().__init__(parent)
        self._existing = existing
        self._is_dark = is_dark
        self._preset_slug = ""
        self._preset_home = ""
        self.setWindowTitle("编辑自定义平台" if existing else "添加自定义平台")
        self.setFixedWidth(520)
        self.setModal(True)
        self.selected_color = (existing or {}).get("color", PLATFORM_COLORS[0])

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(10)

        # 顶部预览行
        top = QHBoxLayout()
        top.setSpacing(12)
        self.preview_icon = QLabel()
        self.preview_icon.setFixedSize(40, 40)
        self.preview_icon.setAlignment(Qt.AlignCenter)
        hdr_v = QVBoxLayout()
        hdr_v.setContentsMargins(0, 0, 0, 0)
        hdr_v.setSpacing(2)
        hdr = QLabel("编辑自定义平台" if existing else "添加自定义平台（如搜狐号 / 头条号 / 任意站点）")
        hdr.setStyleSheet("font-size:15px;font-weight:700;")
        sub = QLabel("添加后自动拥有独立多账号登录沙盒与全编码播放器；右键侧栏可随时置顶固定或删除。")
        sub.setWordWrap(True)
        sub.setStyleSheet("font-size:12px;opacity:0.72;")
        hdr_v.addWidget(hdr)
        hdr_v.addWidget(sub)
        top.addWidget(self.preview_icon)
        top.addLayout(hdr_v, 1)
        lay.addLayout(top)

        # 可选常用预设区（仅新增时展示）
        if not existing:
            plbl = QLabel("可选常用模板（点击一键填入，不做强制固定）：")
            plbl.setStyleSheet("font-size:12px;font-weight:600;opacity:0.85;")
            lay.addWidget(plbl)

            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(6)
            for idx, pre in enumerate(PLATFORM_PRESETS):
                btn = QPushButton(pre["name"], objectName="presetChip")
                btn.setCursor(Qt.PointingHandCursor)
                btn.setToolTip(f"{pre['name']} · {pre['home']}")
                btn.clicked.connect(lambda _=False, pr=pre: self._apply_preset(pr))
                grid.addWidget(btn, idx // 4, idx % 4)
            lay.addLayout(grid)

        # 名称 + 分组
        row1 = QHBoxLayout()
        row1.setSpacing(10)
        v_name = QVBoxLayout()
        v_name.setSpacing(4)
        v_name.addWidget(QLabel("平台名称 *"))
        self.ed_name = QLineEdit((existing or {}).get("name", ""))
        self.ed_name.setPlaceholderText("例如：搜狐号 / 头条号 / 我的博客")
        self.ed_name.setMaxLength(20)
        self.ed_name.textChanged.connect(self._update_preview)
        v_name.addWidget(self.ed_name)

        v_reg = QVBoxLayout()
        v_reg.setSpacing(4)
        v_reg.addWidget(QLabel("所属分组"))
        self.cb_region = QComboBox()
        self.cb_region.addItem("国内平台", "domestic")
        self.cb_region.addItem("海外平台（跟随系统代理）", "overseas")
        if (existing or {}).get("region") == "overseas":
            self.cb_region.setCurrentIndex(1)
        v_reg.addWidget(self.cb_region)
        row1.addLayout(v_name, 3)
        row1.addLayout(v_reg, 2)
        lay.addLayout(row1)

        # 副标题
        lay.addWidget(QLabel("平台副标题（选填）"))
        self.ed_sub = QLineEdit((existing or {}).get("sub", ""))
        self.ed_sub.setPlaceholderText("例如：搜狐自媒体后台（留空默认显示「自定义平台」）")
        self.ed_sub.setMaxLength(24)
        lay.addWidget(self.ed_sub)

        # 首页 URL
        lay.addWidget(QLabel("创作者后台 / 首页网址 *"))
        self.ed_home = QLineEdit((existing or {}).get("home", ""))
        self.ed_home.setPlaceholderText("例如：https://mp.sohu.com/")
        lay.addWidget(self.ed_home)

        # 发布页 URL
        lay.addWidget(QLabel("「去发布」直达网址（选填，留空默认同首页）"))
        self.ed_pub = QLineEdit((existing or {}).get("publish", ""))
        self.ed_pub.setPlaceholderText("例如：https://mp.sohu.com/")
        lay.addWidget(self.ed_pub)

        # 标识色球
        lay.addWidget(QLabel("图标标识色"))
        crow = QHBoxLayout()
        crow.setSpacing(8)
        self._cbtns = []
        for hx in PLATFORM_COLORS:
            b = QPushButton()
            b.setFixedSize(26, 26)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, c=hx: self._pick_color(c))
            self._cbtns.append((hx, b))
            crow.addWidget(b)
        crow.addStretch(1)
        lay.addLayout(crow)

        # 底部操作
        btns = QHBoxLayout()
        btns.setSpacing(10)
        btns.addStretch(1)
        bc = QPushButton("取消", objectName="toolBtn")
        bc.setCursor(Qt.PointingHandCursor)
        bc.clicked.connect(self.reject)
        bo = QPushButton("保存修改" if existing else "添加并打开", objectName="publishBtn")
        bo.setCursor(Qt.PointingHandCursor)
        bo.setDefault(True)
        bo.clicked.connect(self._on_ok)
        btns.addWidget(bc)
        btns.addWidget(bo)
        lay.addSpacing(4)
        lay.addLayout(btns)

        self._refresh_colors()
        self._update_preview()

    def showEvent(self, event):
        super().showEvent(event)
        set_windows_titlebar_dark(int(self.winId()), self._is_dark)
        self.ed_name.setFocus()

    def _apply_preset(self, pre: dict):
        self._preset_slug = pre.get("slug", "")
        self._preset_home = _normalize_url(pre.get("home", ""))
        self.ed_name.setText(pre["name"])
        self.ed_sub.setText(pre["sub"])
        self.ed_home.setText(pre["home"])
        self.ed_pub.setText(pre["publish"])
        self.cb_region.setCurrentIndex(1 if pre.get("region") == "overseas" else 0)
        self._pick_color(pre.get("color", PLATFORM_COLORS[0]))

    def _pick_color(self, hx: str):
        self.selected_color = hx
        self._refresh_colors()
        self._update_preview()

    def _refresh_colors(self):
        ring = "#F8FAFC" if self._is_dark else "#111318"
        for hx, btn in self._cbtns:
            if hx == self.selected_color:
                btn.setStyleSheet(f"background:{hx};border-radius:13px;border:3px solid {ring};")
            else:
                btn.setStyleSheet(f"background:{hx};border-radius:13px;border:2px solid transparent;")

    def _update_preview(self):
        nm = self.ed_name.text().strip() or "新"
        self.preview_icon.setPixmap(icons.custom_platform_pixmap(nm, self.selected_color, size=38))

    def _on_ok(self):
        name = self.ed_name.text().strip()
        home = _normalize_url(self.ed_home.text())
        if not name:
            QMessageBox.warning(self, "请填写平台名称", "请先输入平台名称（例如：搜狐号）。")
            self.ed_name.setFocus()
            return
        if not home or "." not in QUrl(home).host():
            QMessageBox.warning(self, "请填写有效网址", "请输入正确的平台后台网址（例如：https://mp.sohu.com/）。")
            self.ed_home.setFocus()
            return
        self.accept()

    def result_platform(self, existing_ids: set) -> dict:
        name = self.ed_name.text().strip()
        sub = self.ed_sub.text().strip() or "自定义平台"
        home = _normalize_url(self.ed_home.text())
        pub = _normalize_url(self.ed_pub.text()) or home
        region = self.cb_region.currentData() or "domestic"

        if self._existing:
            pid = self._existing["id"]
        else:
            if self._preset_slug and home == self._preset_home:
                raw_slug = self._preset_slug
            else:
                host = re.sub(r"^www\.", "", QUrl(home).host().lower())
                parts = [p for p in host.split(".") if p]
                if len(parts) >= 3 and parts[-2] in ("com", "net", "org", "co", "gov", "edu"):
                    raw_slug = parts[-3]
                elif len(parts) >= 2:
                    raw_slug = parts[-2]
                else:
                    raw_slug = parts[0] if parts else "site"
            slug = re.sub(r"[^a-z0-9]+", "_", raw_slug).strip("_") or "site"
            pid = f"custom_{slug}"
            k = 2
            while pid in existing_ids:
                pid = f"custom_{slug}_{k}"
                k += 1

        return {
            "id": pid,
            "name": name,
            "sub": sub,
            "region": region,
            "color": self.selected_color,
            "home": home,
            "publish": pub,
            "cookies": [],
            "login": ["/login", "/signin", "passport."],
            "custom": True,
        }


class PlatformManageDialog(QDialog):
    """自由管理平台：置顶固定 / 隐藏内置平台 / 编辑与删除自定义平台。"""

    def __init__(self, main_win: "MainWindow"):
        super().__init__(main_win)
        self.mw = main_win
        self._is_dark = get_theme(main_win.theme_id)["is_dark"]
        self.setWindowTitle("管理与固定平台")
        self.resize(560, 560)
        self.setModal(True)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 16)
        lay.setSpacing(10)

        hdr = QLabel("自由组装你的创作平台列表")
        hdr.setStyleSheet("font-size:15px;font-weight:700;")
        sub = QLabel("可随时添加自定义平台（如搜狐号），把常用平台置顶固定，或隐藏暂时用不到的内置平台。")
        sub.setWordWrap(True)
        sub.setStyleSheet("font-size:12px;opacity:0.75;")
        lay.addWidget(hdr)
        lay.addWidget(sub)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.list_host = QWidget()
        self.list_lay = QVBoxLayout(self.list_host)
        self.list_lay.setContentsMargins(0, 2, 6, 2)
        self.list_lay.setSpacing(6)
        self.scroll.setWidget(self.list_host)
        lay.addWidget(self.scroll, 1)

        foot = QHBoxLayout()
        foot.setSpacing(8)
        btn_add = QPushButton("+ 添加自定义平台", objectName="publishBtn")
        btn_add.setCursor(Qt.PointingHandCursor)
        btn_add.clicked.connect(self._on_add)
        btn_reset = QPushButton("恢复全部内置显示", objectName="toolBtn")
        btn_reset.setCursor(Qt.PointingHandCursor)
        btn_reset.clicked.connect(self._on_reset_hidden)
        btn_done = QPushButton("完成", objectName="toolBtn")
        btn_done.setCursor(Qt.PointingHandCursor)
        btn_done.clicked.connect(self.accept)
        foot.addWidget(btn_add)
        foot.addWidget(btn_reset)
        foot.addStretch(1)
        foot.addWidget(btn_done)
        lay.addLayout(foot)

        self._rebuild_rows()

    def showEvent(self, event):
        super().showEvent(event)
        set_windows_titlebar_dark(int(self.winId()), self._is_dark)

    def _rebuild_rows(self):
        while self.list_lay.count():
            it = self.list_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        th = get_theme(self.mw.theme_id)
        pinned = set(self.mw.pinned_platforms)
        hidden = set(self.mw.hidden_platforms)
        # 展示顺序：已固定 -> 其余可见 -> 已隐藏
        all_p = self.mw._all_platforms()
        ordered = (
            [p for p in all_p if p["id"] in pinned and p["id"] not in hidden]
            + [p for p in all_p if p["id"] not in pinned and p["id"] not in hidden]
            + [p for p in all_p if p["id"] in hidden]
        )

        for p in ordered:
            pid = p["id"]
            is_pin = pid in pinned
            is_hid = pid in hidden
            is_custom = bool(p.get("custom"))

            card = QFrame()
            card.setObjectName("mgrPlatRow")
            card.setStyleSheet(
                f"QFrame#mgrPlatRow{{background:{th['row_bg']};border:1px solid {th['border']};"
                "border-radius:9px;}}"
            )
            rh = QHBoxLayout(card)
            rh.setContentsMargins(10, 7, 10, 7)
            rh.setSpacing(10)

            ico = QLabel()
            ico.setFixedSize(24, 24)
            ico.setPixmap(icons.platform_pixmap(pid, 24))
            rh.addWidget(ico)

            tv = QVBoxLayout()
            tv.setContentsMargins(0, 0, 0, 0)
            tv.setSpacing(1)
            tag_txt = "自定义" if is_custom else ("海外" if p.get("region") == "overseas" else "内置")
            nm = QLabel(f"{p['name']}  [{tag_txt}]" + ("  · 已隐藏" if is_hid else ""))
            nm.setStyleSheet(
                f"color:{th['text_muted']};font-size:13px;font-weight:600;"
                if is_hid else f"color:{th['text_bright']};font-size:13px;font-weight:600;"
            )
            sb = QLabel(p["home"])
            sb.setStyleSheet(f"color:{th['text_muted']};font-size:11px;")
            tv.addWidget(nm)
            tv.addWidget(sb)
            rh.addLayout(tv, 1)

            if not is_hid:
                b_pin = QPushButton("已固定" if is_pin else "置顶固定", objectName="toolBtn")
                b_pin.setCursor(Qt.PointingHandCursor)
                if is_pin:
                    b_pin.setStyleSheet(
                        f"color:{th['accent']};border:1px solid {th['accent_border']};"
                        f"background:{th['accent_soft']};border-radius:7px;padding:4px 9px;font-size:11px;font-weight:600;"
                    )
                b_pin.clicked.connect(lambda _=False, _pid=pid: self._toggle_pin(_pid))
                rh.addWidget(b_pin)

            if is_custom:
                b_ed = QPushButton("编辑", objectName="toolBtn")
                b_ed.setCursor(Qt.PointingHandCursor)
                b_ed.clicked.connect(lambda _=False, _pid=pid: self._edit_custom(_pid))
                b_del = QPushButton("删除", objectName="dangerBtn")
                b_del.setCursor(Qt.PointingHandCursor)
                b_del.clicked.connect(lambda _=False, _pid=pid: self._del_custom(_pid))
                rh.addWidget(b_ed)
                rh.addWidget(b_del)
            else:
                b_vis = QPushButton("恢复显示" if is_hid else "隐藏", objectName="toolBtn")
                b_vis.setCursor(Qt.PointingHandCursor)
                b_vis.clicked.connect(lambda _=False, _pid=pid: self._toggle_hide(_pid))
                rh.addWidget(b_vis)

            self.list_lay.addWidget(card)
        self.list_lay.addStretch(1)

    def _toggle_pin(self, pid: str):
        self.mw.toggle_pin_platform(pid)
        self._rebuild_rows()

    def _toggle_hide(self, pid: str):
        self.mw.toggle_hide_platform(pid)
        self._rebuild_rows()

    def _edit_custom(self, pid: str):
        if self.mw.edit_custom_platform_dialog(pid):
            self._rebuild_rows()

    def _del_custom(self, pid: str):
        if self.mw.delete_custom_platform(pid):
            self._rebuild_rows()

    def _on_add(self):
        if self.mw.add_custom_platform_dialog():
            self._rebuild_rows()

    def _on_reset_hidden(self):
        self.mw.hidden_platforms.clear()
        self.mw._on_platforms_changed()
        self._rebuild_rows()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("融媒台 · 多平台矩阵发布工作台")
        self.setWindowIcon(icons.brand_icon())
        self.resize(1600, 980)
        self.setMinimumSize(1140, 680)

        # 检测系统 Edge WebView2 全编码内核可用性
        self.wv2_available, self.wv2_info = detect_webview2_runtime()

        # 状态与数据分析存储
        self.state = self._load_state()
        self.accounts = self.state["accounts"]
        self.custom_platforms = self.state.setdefault("custom_platforms", [])
        self.pinned_platforms = self.state.setdefault("pinned_platforms", [])
        self.hidden_platforms = self.state.setdefault("hidden_platforms", [])
        icons.register_custom_platforms(self.custom_platforms)

        self.cur_acc = self.state["last_account"]
        self.cur_pid = self.state["last_platform"]
        if not any(p["id"] == self.cur_pid for p in self._active_platforms()):
            self.cur_pid = self._active_platforms()[0]["id"]
        self.in_dashboard = bool(self.state.get("last_view") == "dashboard")
        self.region_filter = self.state.get("region_filter", "all")  # all | domestic | overseas
        self.theme_id = self.state.get("theme", DEFAULT_THEME)
        if self.theme_id not in THEMES:
            self.theme_id = DEFAULT_THEME
        self.sidebar_collapsed = bool(self.state.get("sidebar_collapsed", False))

        # 引擎选择（默认在 Windows 优先启用 Edge WebView2 全编码内核）
        saved_engine = self.state.get("engine", "")
        if saved_engine == "qtwebengine":
            self.engine = "qtwebengine"
        elif saved_engine == "webview2" and self.wv2_available:
            self.engine = "webview2"
        else:
            self.engine = "webview2" if self.wv2_available else "qtwebengine"

        self.known_logged_qt = self.state.setdefault("known_logged", {})
        self.known_logged_wv2 = self.state.setdefault("known_logged_wv2", {})
        # 首次升级到 Edge WebView2 时，保留侧栏已登录标记（点开对应平台会自动无感迁移旧内核 Cookie）
        if not self.known_logged_wv2 and self.known_logged_qt:
            for _aid, _pids in self.known_logged_qt.items():
                if isinstance(_pids, list) and _pids:
                    self.known_logged_wv2[_aid] = list(_pids)

        self.analytics = AnalyticsStore(DATA_DIR, seed_bili_baseline=(DATA_DIR == BASE))

        # 运行时缓存，按 (acc_id, pid) 完全隔离
        self.views = {}          # (acc_id, pid) -> WebView2View | PlatformView
        self.profiles = {}       # (acc_id, pid) -> QWebEngineProfile (仅 QtWebEngine 使用)
        self.cookie_names = {}   # (acc_id, pid) -> set[str]
        self.loading_state = {}  # (acc_id, pid) -> bool
        self.platform_rows = {}  # pid -> dict of row widgets
        self.platform_items = {} # pid -> QListWidgetItem
        self.visible_pids = []   # 当前侧栏过滤显示的 pid 顺序
        self.side_acc_btns = {}
        self.top_acc_pills = {}
        self._sync_timers = []
        self._video_fullscreen = False
        self._pre_fs_maximized = False

        self._build_ui()
        self._setup_shortcuts()
        self._update_engine_badge()
        self.apply_theme(self.theme_id, save=False)
        self._apply_sidebar_collapsed(self.sidebar_collapsed, save=False)
        self._rebuild_account_controls()

        if self.in_dashboard:
            QTimer.singleShot(80, self.open_dashboard)
        else:
            QTimer.singleShot(80, lambda: self.select_platform(self.cur_pid))

    def showEvent(self, event):
        super().showEvent(event)
        set_windows_titlebar_dark(int(self.winId()), get_theme(self.theme_id)["is_dark"])

    def moveEvent(self, event):
        super().moveEvent(event)
        v = self._current_view()
        if v:
            v.notify_parent_moved()

    def closeEvent(self, event):
        for v in list(self.views.values()):
            try:
                v.close_view()
            except Exception:
                pass
        super().closeEvent(event)

    @property
    def known_logged(self) -> dict:
        return self.known_logged_wv2 if self.engine == "webview2" else self.known_logged_qt

    # ============================================================ 状态持久化 & 迁移
    def _load_state(self) -> dict:
        default_acc = {
            "id": "acc_1",
            "name": "账号 1",
            "color": ACCOUNT_COLORS[0][0],
            "legacy": True,
        }
        data = {}
        try:
            if STATE_FILE.exists():
                data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}

        if "accounts" not in data or not isinstance(data.get("accounts"), list) or not data["accounts"]:
            last_pid = data.get("last", PLATFORMS[0]["id"])
            if not any(p["id"] == last_pid for p in PLATFORMS):
                last_pid = PLATFORMS[0]["id"]
            return {
                "version": 5,
                "last_view": "platform",
                "last_platform": last_pid,
                "last_account": "acc_1",
                "region_filter": "all",
                "sidebar_collapsed": False,
                "accounts": [default_acc],
                "known_logged": {},
                "known_logged_wv2": {},
                "custom_platforms": [],
                "pinned_platforms": [],
                "hidden_platforms": [],
            }

        accounts = data["accounts"]
        acc_ids = {a["id"] for a in accounts}
        last_acc = data.get("last_account", accounts[0]["id"])
        if last_acc not in acc_ids:
            last_acc = accounts[0]["id"]
        custom_plats = data.get("custom_platforms", [])
        if not isinstance(custom_plats, list):
            custom_plats = []
        all_ids = {p["id"] for p in PLATFORMS} | {p.get("id") for p in custom_plats if isinstance(p, dict)}
        last_pid = data.get("last_platform", PLATFORMS[0]["id"])
        if last_pid not in all_ids:
            last_pid = PLATFORMS[0]["id"]

        data["version"] = 5
        data.setdefault("last_view", "platform")
        data.setdefault("region_filter", "all")
        data["last_account"] = last_acc
        data["last_platform"] = last_pid
        data.setdefault("sidebar_collapsed", False)
        data.setdefault("known_logged", {})
        data.setdefault("known_logged_wv2", {})
        data["custom_platforms"] = custom_plats
        data.setdefault("pinned_platforms", [])
        data.setdefault("hidden_platforms", [])
        return data

    def _save_state(self):
        self.state["version"] = 5
        self.state["accounts"] = self.accounts
        self.state["last_view"] = "dashboard" if self.in_dashboard else "platform"
        self.state["last_account"] = self.cur_acc
        self.state["last_platform"] = self.cur_pid
        self.state["region_filter"] = self.region_filter
        self.state["theme"] = self.theme_id
        self.state["engine"] = self.engine
        self.state["sidebar_collapsed"] = self.sidebar_collapsed
        self.state["known_logged"] = self.known_logged_qt
        self.state["known_logged_wv2"] = self.known_logged_wv2
        self.state["custom_platforms"] = self.custom_platforms
        self.state["pinned_platforms"] = self.pinned_platforms
        self.state["hidden_platforms"] = self.hidden_platforms
        try:
            STATE_FILE.write_text(
                json.dumps(self.state, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _all_platforms(self) -> list:
        return list(PLATFORMS) + list(self.custom_platforms)

    def _active_platforms(self) -> list:
        hidden = set(self.hidden_platforms)
        all_vis = [p for p in self._all_platforms() if p["id"] not in hidden]
        if not all_vis:
            all_vis = [PLATFORMS[0]]
        pmap = {p["id"]: p for p in all_vis}
        ordered = []
        seen = set()
        for pid in self.pinned_platforms:
            if pid in pmap and pid not in seen:
                ordered.append(pmap[pid])
                seen.add(pid)
        for p in all_vis:
            if p["id"] not in seen:
                ordered.append(p)
                seen.add(p["id"])
        return ordered

    def _p(self, pid: str) -> dict:
        for p in self._all_platforms():
            if p["id"] == pid:
                return p
        return PLATFORMS[0]

    def _acc(self, acc_id: str) -> dict:
        return next(a for a in self.accounts if a["id"] == acc_id)

    def _profile_dir(self, acc_id: str, pid: str) -> Path:
        acc = self._acc(acc_id)
        if acc.get("legacy"):
            return PROF_DIR / pid
        return PROF_DIR / acc_id / pid

    def _wv2_profile_dir(self, acc_id: str, pid: str) -> Path:
        return WV2_PROF_DIR / acc_id / pid

    def _profile_storage_name(self, acc_id: str, pid: str) -> str:
        acc = self._acc(acc_id)
        if acc.get("legacy"):
            return pid
        return f"{acc_id}__{pid}"

    # ============================================================ UI 搭建
    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        # ==================== 左侧栏 ====================
        self.sidebar = QWidget(objectName="sidebar")
        self.sidebar.setFixedWidth(252)
        sv = QVBoxLayout(self.sidebar)
        sv.setContentsMargins(12, 14, 12, 12)
        sv.setSpacing(10)

        # 1. 品牌头部
        brand = QWidget(objectName="brandCard")
        bh = QHBoxLayout(brand)
        bh.setContentsMargins(2, 0, 0, 2)
        bh.setSpacing(10)

        self.brand_logo = QLabel()
        self.brand_logo.setFixedSize(40, 40)
        self.brand_logo.setPixmap(icons.brand_pixmap(40))
        self.brand_logo.setAlignment(Qt.AlignCenter)

        self.brand_text_wrap = QWidget()
        bt = QVBoxLayout(self.brand_text_wrap)
        bt.setContentsMargins(0, 0, 0, 0)
        bt.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(6)
        title_row.addWidget(QLabel("融媒台", objectName="brandName"))
        title_row.addWidget(QLabel("STUDIO", objectName="brandBadge"))
        title_row.addStretch(1)
        bt.addLayout(title_row)
        bt.addWidget(QLabel("全球多平台矩阵发布台", objectName="brandSub"))

        self.collapse_btn = QPushButton(objectName="collapseBtn")
        self.collapse_btn.setFixedSize(28, 28)
        self.collapse_btn.setCursor(Qt.PointingHandCursor)
        self.collapse_btn.setToolTip("收起 / 展开侧栏 (Ctrl+B)")
        self.collapse_btn.clicked.connect(self.toggle_sidebar)

        bh.addWidget(self.brand_logo)
        bh.addWidget(self.brand_text_wrap, 1)
        bh.addWidget(self.collapse_btn)
        sv.addWidget(brand)

        # 2. 侧栏账号矩阵面板
        self.account_panel = QWidget(objectName="accountPanel")
        apv = QVBoxLayout(self.account_panel)
        apv.setContentsMargins(10, 8, 10, 8)
        apv.setSpacing(6)
        self.account_panel_layout = apv

        self.acc_panel_hdr = QWidget()
        aph = QHBoxLayout(self.acc_panel_hdr)
        aph.setContentsMargins(2, 0, 0, 0)
        aph.setSpacing(6)
        acc_ico = QLabel()
        acc_ico.setPixmap(icons.ui_icon("users", "#64748B", 13).pixmap(13, 13))
        aph.addWidget(acc_ico)
        aph.addWidget(QLabel("账号矩阵", objectName="sectionLabel"))
        self.acc_count_badge = QLabel("1", objectName="sectionCount")
        aph.addWidget(self.acc_count_badge)
        aph.addStretch(1)
        self.side_add_acc_btn = QPushButton("添加", objectName="accountMiniAdd")
        self.side_add_acc_btn.setIcon(icons.ui_icon("plus", "#60A5FA", 12))
        self.side_add_acc_btn.setIconSize(QSize(12, 12))
        self.side_add_acc_btn.setCursor(Qt.PointingHandCursor)
        self.side_add_acc_btn.setToolTip("添加账号 2 / 账号 3 等独立账号")
        self.side_add_acc_btn.clicked.connect(self.add_account_dialog)
        aph.addWidget(self.side_add_acc_btn)
        apv.addWidget(self.acc_panel_hdr)

        self.side_acc_list_wrap = QWidget()
        self.side_acc_layout = QVBoxLayout(self.side_acc_list_wrap)
        self.side_acc_layout.setContentsMargins(0, 0, 0, 0)
        self.side_acc_layout.setSpacing(3)
        apv.addWidget(self.side_acc_list_wrap)

        self.compact_acc_btn = QPushButton()
        self.compact_acc_btn.setFixedSize(40, 36)
        self.compact_acc_btn.setCursor(Qt.PointingHandCursor)
        self.compact_acc_btn.clicked.connect(self._show_compact_account_menu)
        self.compact_acc_btn.hide()
        apv.addWidget(self.compact_acc_btn, 0, Qt.AlignCenter)
        sv.addWidget(self.account_panel)

        # 3. 总体数据汇总与选题中心入口钮（视觉焦点高权重）
        self.btn_overview = QPushButton("数据汇总与选题", objectName="navOverviewBtn")
        self.btn_overview.setIcon(icons.ui_icon("chart", "#FF7A45", 17))
        self.btn_overview.setIconSize(QSize(17, 17))
        self.btn_overview.setFixedHeight(42)
        self.btn_overview.setCursor(Qt.PointingHandCursor)
        self.btn_overview.setToolTip("全平台数据汇总、流量诊断与选题参考库 (Ctrl+D)")
        self.btn_overview.clicked.connect(self.open_dashboard)
        sv.addWidget(self.btn_overview)

        # 4. 创作平台分组切换（全部 / 国内 / 海外）
        self.plat_hdr = QWidget()
        ph = QHBoxLayout(self.plat_hdr)
        ph.setContentsMargins(2, 2, 2, 0)
        ph.setSpacing(4)
        self.region_btns = {}
        for rkey, rlbl in [("all", "全部 12"), ("domestic", "国内 8"), ("overseas", "海外 4")]:
            rb = QPushButton(rlbl, objectName="regionTab")
            rb.setCursor(Qt.PointingHandCursor)
            rb.clicked.connect(lambda _=False, rk=rkey: self.set_region_filter(rk))
            self.region_btns[rkey] = rb
            ph.addWidget(rb)
        ph.addStretch(1)
        self.plat_logged_badge = QLabel("0/12", objectName="sectionCount")
        self.plat_logged_badge.setToolTip("当前账号已登录平台数")
        ph.addWidget(self.plat_logged_badge)
        sv.addWidget(self.plat_hdr)

        # 5. 平台列表（支持右键置顶固定 / 隐藏 / 编辑删除）
        self.platform_list = QListWidget(objectName="platformList")
        self.platform_list.setSpacing(2)
        self.platform_list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.platform_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.platform_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.platform_list.customContextMenuRequested.connect(self._open_platform_context_menu)
        self.platform_list.currentRowChanged.connect(self.on_platform_row)
        self._populate_platform_list()
        sv.addWidget(self.platform_list, 1)

        # 5.5 添加自定义平台 & 自由管理入口条
        self.plat_manage_bar = QWidget()
        pmh = QHBoxLayout(self.plat_manage_bar)
        pmh.setContentsMargins(0, 0, 0, 0)
        pmh.setSpacing(6)
        self.btn_add_platform = QPushButton("添加平台", objectName="platAddBtn")
        self.btn_add_platform.setIcon(icons.ui_icon("plus", "#FF7A45", 13))
        self.btn_add_platform.setIconSize(QSize(13, 13))
        self.btn_add_platform.setCursor(Qt.PointingHandCursor)
        self.btn_add_platform.setToolTip("自由添加搜狐号、头条号或任意自媒体后台（不强制固定）")
        self.btn_add_platform.clicked.connect(self.add_custom_platform_dialog)

        self.btn_mgr_platform = QPushButton("管理", objectName="platMgrBtn")
        self.btn_mgr_platform.setIcon(icons.ui_icon("sliders", "#94A3B8", 13))
        self.btn_mgr_platform.setIconSize(QSize(13, 13))
        self.btn_mgr_platform.setCursor(Qt.PointingHandCursor)
        self.btn_mgr_platform.setToolTip("置顶固定常用平台、隐藏内置平台或管理自定义平台")
        self.btn_mgr_platform.clicked.connect(self.open_platform_manager)
        pmh.addWidget(self.btn_add_platform, 1)
        pmh.addWidget(self.btn_mgr_platform)
        sv.addWidget(self.plat_manage_bar)

        # 6. 侧栏底部创意主题切换与隐私卡
        self.sidebar_footer = QWidget(objectName="sidebarFooter")
        fv = QVBoxLayout(self.sidebar_footer)
        fv.setContentsMargins(10, 8, 10, 8)
        fv.setSpacing(6)

        th_row = QHBoxLayout()
        th_row.setContentsMargins(0, 0, 0, 0)
        th_row.setSpacing(6)
        self.theme_name_lbl = QLabel("落日暗房", objectName="sectionLabel")
        th_row.addWidget(self.theme_name_lbl)
        th_row.addStretch(1)

        self.theme_btns = {}
        for tid in THEME_ORDER:
            th = THEMES[tid]
            tb = QPushButton()
            tb.setFixedSize(18, 18)
            tb.setCursor(Qt.PointingHandCursor)
            tb.setToolTip(f"切换配色：{th['name']} ({th['en']})")
            tb.clicked.connect(lambda _=False, _tid=tid: self.apply_theme(_tid, save=True))
            self.theme_btns[tid] = tb
            th_row.addWidget(tb)
        fv.addLayout(th_row)

        fh = QHBoxLayout()
        fh.setContentsMargins(0, 0, 0, 0)
        fh.setSpacing(6)
        self.shield_lbl = QLabel()
        self.shield_lbl.setPixmap(icons.ui_icon("shield", "#10B981", 13).pixmap(13, 13))
        ftxt = QLabel("本地隔离 · 海外跟随系统代理", objectName="sidebarFooterText")
        fh.addWidget(self.shield_lbl, 0, Qt.AlignVCenter)
        fh.addWidget(ftxt, 1)
        fv.addLayout(fh)
        sv.addWidget(self.sidebar_footer)

        # ==================== 右侧工作区 ====================
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)

        # 顶部工作栏
        self.topbar = QWidget(objectName="topbar")
        self.topbar.setFixedHeight(54)
        th = QHBoxLayout(self.topbar)
        th.setContentsMargins(14, 0, 14, 0)
        th.setSpacing(8)

        # 浏览器导航组
        self.nav_wrap = QWidget()
        nh = QHBoxLayout(self.nav_wrap)
        nh.setContentsMargins(0, 0, 0, 0)
        nh.setSpacing(4)

        self.btn_back = QPushButton(objectName="navIconBtn")
        self.btn_back.setFixedSize(30, 30)
        self.btn_back.setIcon(icons.ui_icon("back", "#CBD5E1", 16))
        self.btn_back.setIconSize(QSize(16, 16))
        self.btn_back.setCursor(Qt.PointingHandCursor)
        self.btn_back.setToolTip("后退 (Alt+←)")
        self.btn_back.clicked.connect(self.do_back)

        self.btn_forward = QPushButton(objectName="navIconBtn")
        self.btn_forward.setFixedSize(30, 30)
        self.btn_forward.setIcon(icons.ui_icon("forward", "#CBD5E1", 16))
        self.btn_forward.setIconSize(QSize(16, 16))
        self.btn_forward.setCursor(Qt.PointingHandCursor)
        self.btn_forward.setToolTip("前进 (Alt+→)")
        self.btn_forward.clicked.connect(self.do_forward)

        self.btn_reload = QPushButton(objectName="navIconBtn")
        self.btn_reload.setFixedSize(30, 30)
        self.btn_reload.setIcon(icons.ui_icon("reload", "#CBD5E1", 15))
        self.btn_reload.setIconSize(QSize(15, 15))
        self.btn_reload.setCursor(Qt.PointingHandCursor)
        self.btn_reload.setToolTip("刷新当前页 (F5 / Ctrl+R)")
        self.btn_reload.clicked.connect(self.do_reload_or_stop)

        div1 = QFrame(objectName="vDivider")
        div1.setFixedSize(1, 20)

        nh.addWidget(self.btn_back)
        nh.addWidget(self.btn_forward)
        nh.addWidget(self.btn_reload)
        nh.addSpacing(4)
        nh.addWidget(div1)
        th.addWidget(self.nav_wrap)

        # 当前视图图标 + 名称 + 登录徽章
        self.cur_icon_lbl = QLabel()
        self.cur_icon_lbl.setFixedSize(24, 24)
        self.cur_name_lbl = QLabel("—", objectName="curPlatformName")
        self.login_badge = QLabel("○ 未登录", objectName="loginBadge")
        self.login_badge.setFixedHeight(24)
        self.login_badge.setAlignment(Qt.AlignCenter)
        self.login_badge.setProperty("logged", "false")

        th.addWidget(self.cur_icon_lbl)
        th.addWidget(self.cur_name_lbl)
        th.addWidget(self.login_badge)
        th.addSpacing(6)

        # 顶部账号快切胶囊条
        self.acc_pill_bar = QWidget(objectName="accountPillBar")
        self.acc_pill_bar.setFixedHeight(34)
        self.acc_pill_layout = QHBoxLayout(self.acc_pill_bar)
        self.acc_pill_layout.setContentsMargins(4, 3, 4, 3)
        self.acc_pill_layout.setSpacing(3)
        th.addWidget(self.acc_pill_bar)

        th.addStretch(1)

        # 右侧平台操作区
        self.plat_actions_wrap = QWidget()
        pah = QHBoxLayout(self.plat_actions_wrap)
        pah.setContentsMargins(0, 0, 0, 0)
        pah.setSpacing(8)

        self.btn_sync_quick = QPushButton("抓取数据", objectName="toolBtn")
        self.btn_sync_quick.setIcon(icons.ui_icon("sync", "#60A5FA", 13))
        self.btn_sync_quick.setIconSize(QSize(13, 13))
        self.btn_sync_quick.setCursor(Qt.PointingHandCursor)
        self.btn_sync_quick.setToolTip("读取当前页面流量数据并汇总到「数据汇总与选题」")
        self.btn_sync_quick.clicked.connect(self.sync_current_platform_only)

        self.btn_import_cookie = QPushButton("导入登录", objectName="toolBtn")
        self.btn_import_cookie.setIcon(icons.ui_icon("key", "#F59E0B", 13))
        self.btn_import_cookie.setIconSize(QSize(13, 13))
        self.btn_import_cookie.setCursor(Qt.PointingHandCursor)
        self.btn_import_cookie.setToolTip("从 Chrome/Edge 导入 Cookie，将外部 Google/海外登录态同步到融媒台内置窗口")
        self.btn_import_cookie.clicked.connect(self.do_import_cookies)

        self.btn_home = QPushButton("首页", objectName="toolBtn")
        self.btn_home.setIcon(icons.ui_icon("home", "#CBD5E1", 14))
        self.btn_home.setIconSize(QSize(14, 14))
        self.btn_home.setCursor(Qt.PointingHandCursor)
        self.btn_home.clicked.connect(lambda: self.goto("home"))

        self.btn_pub = QPushButton("去发布", objectName="publishBtn")
        self.btn_pub.setIcon(icons.ui_icon("publish", "#FFFFFF", 14))
        self.btn_pub.setIconSize(QSize(14, 14))
        self.btn_pub.setCursor(Qt.PointingHandCursor)
        self.btn_pub.clicked.connect(lambda: self.goto("publish"))

        self.btn_out = QPushButton("外部打开", objectName="toolBtn")
        self.btn_out.setIcon(icons.ui_icon("external", "#CBD5E1", 14))
        self.btn_out.setIconSize(QSize(14, 14))
        self.btn_out.setCursor(Qt.PointingHandCursor)
        self.btn_out.setToolTip("海外平台使用「独立 Chrome 隔离窗口」打开（保留多账号隔离），国内平台用默认浏览器打开")
        self.btn_out.clicked.connect(self.do_external)

        self.btn_logout = QPushButton("清除登录", objectName="dangerBtn")
        self.btn_logout.setIcon(icons.ui_icon("logout", "#FDA4AF", 14))
        self.btn_logout.setIconSize(QSize(14, 14))
        self.btn_logout.setCursor(Qt.PointingHandCursor)
        self.btn_logout.clicked.connect(self.do_logout)

        for b in (self.btn_sync_quick, self.btn_import_cookie, self.btn_home, self.btn_pub, self.btn_out, self.btn_logout):
            pah.addWidget(b)
        th.addWidget(self.plat_actions_wrap)
        rv.addWidget(self.topbar)

        # 极细 2px 加载进度条
        self.load_bar = QProgressBar(objectName="loadBar")
        self.load_bar.setFixedHeight(2)
        self.load_bar.setTextVisible(False)
        self.load_bar.setRange(0, 100)
        self.load_bar.setValue(0)
        rv.addWidget(self.load_bar)

        # 海外未登录辅助提示条（登录成功后自动隐藏）
        self.overseas_banner = QWidget(objectName="overseasBanner")
        self.overseas_banner.setFixedHeight(38)
        obh = QHBoxLayout(self.overseas_banner)
        obh.setContentsMargins(14, 0, 14, 0)
        obh.setSpacing(10)
        ob_ico = QLabel()
        ob_ico.setPixmap(icons.ui_icon("globe", "#60A5FA", 15).pixmap(15, 15))
        ob_txt = QLabel(
            "海外/Google 登录提示：系统浏览器与内置窗口不自动共享登录态。可点右侧「导入 Cookie」同步到内置窗口，或用「独立 Chrome」隔离账号操作。",
            objectName="overseasBannerText",
        )
        btn_ob_imp = QPushButton("导入 Cookie 同步", objectName="miniPrimaryBtn")
        btn_ob_imp.setCursor(Qt.PointingHandCursor)
        btn_ob_imp.clicked.connect(self.do_import_cookies)
        btn_ob_chr = QPushButton("独立 Chrome 打开", objectName="miniLinkBtn")
        btn_ob_chr.setCursor(Qt.PointingHandCursor)
        btn_ob_chr.clicked.connect(self.do_open_isolated_chrome)
        obh.addWidget(ob_ico)
        obh.addWidget(ob_txt, 1)
        obh.addWidget(btn_ob_imp)
        obh.addWidget(btn_ob_chr)
        self.overseas_banner.hide()
        rv.addWidget(self.overseas_banner)

        # Edge WebView2 升级迁移提示条（检测到旧内核有登录态且新内核尚未登录时显示）
        self.wv2_migrate_banner = QWidget(objectName="overseasBanner")
        self.wv2_migrate_banner.setFixedHeight(38)
        mbh = QHBoxLayout(self.wv2_migrate_banner)
        mbh.setContentsMargins(14, 0, 14, 0)
        mbh.setSpacing(10)
        mb_ico = QLabel()
        mb_ico.setPixmap(icons.ui_icon("key", "#34D399", 15).pixmap(15, 15))
        mb_txt = QLabel(
            "已升级 Edge WebView2 全编码内核（原有旧版登录态 100% 保留在本地）。点右侧可一键迁移当前平台登录态，或随时切回旧内核。",
            objectName="overseasBannerText",
        )
        self.btn_mb_migrate = QPushButton("一键迁移旧登录态", objectName="miniPrimaryBtn")
        self.btn_mb_migrate.setCursor(Qt.PointingHandCursor)
        self.btn_mb_migrate.clicked.connect(self.migrate_legacy_cookies_for_current)
        btn_mb_qt = QPushButton("切回旧内核 (QtWebEngine)", objectName="miniLinkBtn")
        btn_mb_qt.setCursor(Qt.PointingHandCursor)
        btn_mb_qt.clicked.connect(lambda: self.switch_engine("qtwebengine"))
        mbh.addWidget(mb_ico)
        mbh.addWidget(mb_txt, 1)
        mbh.addWidget(self.btn_mb_migrate)
        mbh.addWidget(btn_mb_qt)
        self.wv2_migrate_banner.hide()
        rv.addWidget(self.wv2_migrate_banner)

        # 主内容栈（包含内置 Dashboard + 所有平台 WebEngineView）
        self.stack = QStackedWidget(objectName="mainStack")
        self.dashboard = DashboardWidget(self.analytics, self._active_platforms(), self)
        self.dashboard.request_sync.connect(self.sync_current_account_data)
        self.dashboard.request_jump_platform.connect(self._jump_from_dashboard)
        self.stack.addWidget(self.dashboard)
        rv.addWidget(self.stack, 1)

        # 底部状态栏
        self.statusbar = QWidget(objectName="statusbar")
        self.statusbar.setFixedHeight(28)
        sh = QHBoxLayout(self.statusbar)
        sh.setContentsMargins(12, 0, 12, 0)
        sh.setSpacing(8)

        self.status_acc_dot = QLabel()
        self.status_acc_dot.setFixedSize(8, 8)
        self.status_acc_lbl = QLabel("账号 1 ·", objectName="statusMeta")

        self.url_copy_btn = QPushButton("就绪", objectName="urlCopyBtn")
        self.url_copy_btn.setCursor(Qt.PointingHandCursor)
        self.url_copy_btn.setToolTip("点击复制当前页面链接")
        self.url_copy_btn.clicked.connect(self.copy_current_url)

        self.engine_btn = QPushButton("● Edge WebView2", objectName="engineBtn")
        self.engine_btn.setCursor(Qt.PointingHandCursor)
        self.engine_btn.setToolTip("切换渲染内核或查看音视频编解码诊断（解决播放器不兼容）")
        self.engine_btn.clicked.connect(self._show_engine_menu)

        self.zoom_btn = QPushButton("100%", objectName="zoomBtn")
        self.zoom_btn.setCursor(Qt.PointingHandCursor)
        self.zoom_btn.setToolTip("点击重置页面缩放 (Ctrl+0)")
        self.zoom_btn.clicked.connect(self.reset_zoom)

        self.shortcut_hint = QLabel("Ctrl+D 数据选题 · Ctrl+1~9 切平台 · Alt+1~9 切账号", objectName="statusMeta")

        sh.addWidget(self.status_acc_dot)
        sh.addWidget(self.status_acc_lbl)
        sh.addWidget(self.url_copy_btn, 1)
        sh.addWidget(self.engine_btn)
        sh.addWidget(self.zoom_btn)
        sh.addWidget(self.shortcut_hint)
        rv.addWidget(self.statusbar)

        h.addWidget(self.sidebar)
        h.addWidget(right, 1)

        # 主题实时热切换
    def apply_theme(self, theme_id: str, save: bool = True):
        if theme_id not in THEMES:
            theme_id = DEFAULT_THEME
        self.theme_id = theme_id
        t = get_theme(theme_id)

        app = QApplication.instance()
        if app:
            app.setStyleSheet(build_qss(theme_id))
        if self.isVisible():
            set_windows_titlebar_dark(int(self.winId()), t["is_dark"])

        # 更新侧栏主题指示名与 4 枚渐变色球
        self.theme_name_lbl.setText(f"主题 · {t['name']}")
        ring_col = t["text_bright"]
        for tid, tb in self.theme_btns.items():
            c1, c2 = THEMES[tid]["swatch"]
            bd = f"2px solid {ring_col}" if tid == theme_id else "1px solid rgba(128,128,128,0.35)"
            tb.setStyleSheet(
                f"QPushButton{{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {c1},stop:1 {c2});"
                f"border:{bd};border-radius:9px;}}"
                f"QPushButton:hover{{border:2px solid {ring_col};}}"
            )

        # 动态适配工具栏与侧栏图标着色（兼容浅色抹茶宣纸主题）
        ic = t["text"]
        im = t["text_sub"]
        self.btn_overview.setIcon(icons.ui_icon("chart", t["accent"], 16))
        self.side_add_acc_btn.setIcon(icons.ui_icon("plus", t["accent"], 12))
        self.btn_add_platform.setIcon(icons.ui_icon("plus", t["accent"], 13))
        self.btn_mgr_platform.setIcon(icons.ui_icon("sliders", im, 13))
        self.collapse_btn.setIcon(
            icons.ui_icon("sidebar_expand" if self.sidebar_collapsed else "sidebar_collapse", im, 16)
        )
        self.btn_back.setIcon(icons.ui_icon("back", ic, 16))
        self.btn_forward.setIcon(icons.ui_icon("forward", ic, 16))
        self.btn_reload.setIcon(icons.ui_icon("reload", ic, 15))
        self.btn_sync_quick.setIcon(icons.ui_icon("sync", t["accent"], 13))
        self.btn_import_cookie.setIcon(icons.ui_icon("key", t["badge_fg"], 13))
        self.btn_home.setIcon(icons.ui_icon("home", ic, 14))
        self.btn_out.setIcon(icons.ui_icon("external", ic, 14))
        self.btn_logout.setIcon(icons.ui_icon("logout", t["danger_fg"], 14))
        self.shield_lbl.setPixmap(icons.ui_icon("shield", t["logged_fg"], 13).pixmap(13, 13))

        # 同步刷新平台列表、账号条与数据工作台
        for pid, r in self.platform_rows.items():
            is_sel = (not self.in_dashboard) and (pid == self.cur_pid)
            r["name"].setStyleSheet(
                f"color:{t['text_bright']};font-size:13px;font-weight:700;"
                if is_sel else f"color:{t['text']};font-size:13px;font-weight:500;"
            )
            r["sub"].setStyleSheet(f"color:{t['text_muted']};font-size:11px;")
            if "ov" in r and r["ov"]:
                r["ov"].setStyleSheet(
                    f"background:{t['overseas_bg']};color:{t['overseas_fg']};"
                    "border-radius:4px;padding:0px 4px;font-size:9px;font-weight:700;"
                )

        if self.in_dashboard:
            self.cur_icon_lbl.setPixmap(icons.ui_icon("chart", t["accent"], 22).pixmap(22, 22))
        self.dashboard.set_theme(theme_id)
        self._rebuild_account_controls()
        self.refresh_all_for_current_account()
        if save:
            self._save_state()

    def set_region_filter(self, region: str):
        self.region_filter = region
        self._populate_platform_list()
        self._apply_sidebar_collapsed(self.sidebar_collapsed, save=False)
        self.refresh_all_for_current_account()
        if not self.in_dashboard and self.cur_pid in self.visible_pids:
            self.platform_list.blockSignals(True)
            self.platform_list.setCurrentRow(self.visible_pids.index(self.cur_pid))
            self.platform_list.blockSignals(False)
        self._save_state()

    def _populate_platform_list(self):
        active = self._active_platforms()
        dom_cnt = sum(1 for p in active if p.get("region") != "overseas")
        ov_cnt = sum(1 for p in active if p.get("region") == "overseas")
        self.region_btns["all"].setText(f"全部 {len(active)}")
        self.region_btns["domestic"].setText(f"国内 {dom_cnt}")
        self.region_btns["overseas"].setText(f"海外 {ov_cnt}")

        for rkey, rb in self.region_btns.items():
            rb.setProperty("active", "true" if rkey == self.region_filter else "false")
            rb.style().unpolish(rb)
            rb.style().polish(rb)

        self.platform_list.blockSignals(True)
        self.platform_list.clear()
        self.platform_rows.clear()
        self.platform_items.clear()
        self.visible_pids.clear()

        pinned_set = set(self.pinned_platforms)
        t = get_theme(self.theme_id)

        for p in active:
            if self.region_filter != "all" and p.get("region") != self.region_filter:
                continue
            pid = p["id"]
            is_pin = pid in pinned_set
            self.visible_pids.append(pid)

            item = QListWidgetItem()
            item.setSizeHint(QSize(222, 40))
            tip_parts = [f"{p['name']} · {p['sub']}"]
            if is_pin:
                tip_parts.append("已置顶固定")
            if p.get("custom"):
                tip_parts.append("自定义平台")
            if p.get("region") == "overseas":
                tip_parts.append("海外平台")
            tip_parts.append("右键可固定/隐藏/编辑")
            item.setToolTip(" · ".join(tip_parts))

            row = QWidget()
            rh = QHBoxLayout(row)
            rh.setContentsMargins(8, 3, 10, 3)
            rh.setSpacing(9)

            accent = QLabel()
            accent.setFixedSize(3, 18)
            accent.setStyleSheet("background:transparent;border-radius:2px;")

            ico = QLabel()
            ico.setFixedSize(24, 24)
            ico.setPixmap(icons.platform_pixmap(pid, 24))
            ico.setAlignment(Qt.AlignCenter)

            txt_wrap = QWidget()
            tv = QVBoxLayout(txt_wrap)
            tv.setContentsMargins(0, 0, 0, 0)
            tv.setSpacing(1)

            name_row = QHBoxLayout()
            name_row.setContentsMargins(0, 0, 0, 0)
            name_row.setSpacing(5)
            nm = QLabel(p["name"])
            nm.setStyleSheet(f"color:{t['text']};font-size:13px;font-weight:600;")
            name_row.addWidget(nm)
            if is_pin:
                pin_ico = QLabel()
                pin_ico.setFixedSize(11, 11)
                pin_ico.setPixmap(icons.ui_icon("pin", t["accent"], 11).pixmap(11, 11))
                name_row.addWidget(pin_ico)
            ov = None
            if p.get("region") == "overseas":
                ov = QLabel("海外")
                ov.setStyleSheet(
                    f"background:{t['overseas_bg']};color:{t['overseas_fg']};"
                    "border-radius:4px;padding:0px 4px;font-size:9px;font-weight:700;"
                )
                name_row.addWidget(ov)
            name_row.addStretch(1)

            sb = QLabel(p["sub"])
            sb.setStyleSheet(f"color:{t['text_muted']};font-size:11px;")
            tv.addLayout(name_row)
            tv.addWidget(sb)

            dot = QLabel()
            dot.setFixedSize(8, 8)
            dot.setStyleSheet(f"background:{t['border_strong']};border-radius:4px;")

            rh.addWidget(accent)
            rh.addWidget(ico)
            rh.addWidget(txt_wrap, 1)
            rh.addWidget(dot)
            row.setAttribute(Qt.WA_TransparentForMouseEvents)

            self.platform_list.addItem(item)
            self.platform_list.setItemWidget(item, row)
            self.platform_items[pid] = item
            self.platform_rows[pid] = {
                "widget": row,
                "layout": rh,
                "accent": accent,
                "icon": ico,
                "text_wrap": txt_wrap,
                "name": nm,
                "ov": ov,
                "sub": sb,
                "dot": dot,
            }
        self.platform_list.blockSignals(False)

    # ============================================================ 自定义平台 & 自由固定/隐藏管理
    def _on_platforms_changed(self, select_pid: str = None):
        icons.register_custom_platforms(self.custom_platforms)
        active = self._active_platforms()
        active_ids = {p["id"] for p in active}
        self.dashboard.set_platforms(active)
        self._populate_platform_list()
        self._apply_sidebar_collapsed(self.sidebar_collapsed, save=False)
        self._rebuild_account_controls()
        self._save_state()

        if select_pid and select_pid in active_ids:
            self.select_platform(select_pid)
        elif (not self.in_dashboard) and self.cur_pid not in active_ids:
            self.select_platform(active[0]["id"])
        else:
            if not self.in_dashboard and self.cur_pid in self.visible_pids:
                self.platform_list.blockSignals(True)
                self.platform_list.setCurrentRow(self.visible_pids.index(self.cur_pid))
                self.platform_list.blockSignals(False)
            self.refresh_all_for_current_account()
            if self.in_dashboard:
                self.dashboard.refresh(self.cur_acc, self.accounts)

    def add_custom_platform_dialog(self) -> bool:
        th = get_theme(self.theme_id)
        dlg = PlatformConfigDialog(None, is_dark=th["is_dark"], parent=self)
        if dlg.exec() != QDialog.Accepted:
            return False
        existing_ids = {p["id"] for p in self._all_platforms()}
        new_p = dlg.result_platform(existing_ids)
        self.custom_platforms.append(new_p)
        if self.region_filter != "all" and new_p["region"] != self.region_filter:
            self.region_filter = "all"
        self._on_platforms_changed(select_pid=new_p["id"])
        self._update_url_display(f"✓ 已添加自定义平台「{new_p['name']}」（右键可随时置顶固定或编辑）")
        return True

    def edit_custom_platform_dialog(self, pid: str) -> bool:
        target = next((p for p in self.custom_platforms if p["id"] == pid), None)
        if not target:
            return False
        th = get_theme(self.theme_id)
        dlg = PlatformConfigDialog(target, is_dark=th["is_dark"], parent=self)
        if dlg.exec() != QDialog.Accepted:
            return False
        updated = dlg.result_platform(set())
        old_home = target.get("home")
        target.update(updated)
        self._on_platforms_changed()
        if (not self.in_dashboard) and self.cur_pid == pid:
            self.cur_icon_lbl.setPixmap(icons.platform_pixmap(pid, 24))
            self.cur_name_lbl.setText(target["name"])
            if old_home != target["home"]:
                v = self.views.get((self.cur_acc, pid))
                if v:
                    v.load_url(target["home"])
        return True

    def delete_custom_platform(self, pid: str) -> bool:
        target = next((p for p in self.custom_platforms if p["id"] == pid), None)
        if not target:
            return False
        r = QMessageBox.question(
            self,
            "删除自定义平台",
            f"确定删除自定义平台「{target['name']}」及其本地登录数据？\n此操作不会影响其他平台。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if r != QMessageBox.Yes:
            return False

        # 关闭并清理该平台在所有账号下的视图与本地隔离目录
        for key in [k for k in list(self.views.keys()) if k[1] == pid]:
            v = self.views.pop(key, None)
            if v:
                self.stack.removeWidget(v)
                v.close_view()
                v.deleteLater()
            prof = self.profiles.pop(key, None)
            if prof:
                prof.deleteLater()
            self.cookie_names.pop(key, None)
            self.loading_state.pop(key, None)

        self.custom_platforms = [p for p in self.custom_platforms if p["id"] != pid]
        if pid in self.pinned_platforms:
            self.pinned_platforms.remove(pid)
        for store_map in (self.known_logged_qt, self.known_logged_wv2):
            for lst in store_map.values():
                if pid in lst:
                    lst.remove(pid)

        for acc in self.accounts:
            for d in (self._profile_dir(acc["id"], pid), self._wv2_profile_dir(acc["id"], pid)):
                if d.exists():
                    QTimer.singleShot(700, lambda _d=d: shutil.rmtree(_d, ignore_errors=True))

        self._on_platforms_changed()
        return True

    def toggle_pin_platform(self, pid: str):
        if pid in self.pinned_platforms:
            self.pinned_platforms.remove(pid)
        else:
            self.pinned_platforms.append(pid)
        self._on_platforms_changed()

    def toggle_hide_platform(self, pid: str):
        if pid in self.hidden_platforms:
            self.hidden_platforms.remove(pid)
        else:
            if len(self._active_platforms()) <= 1:
                QMessageBox.information(self, "无法隐藏", "至少需要保留 1 个可见平台。")
                return
            self.hidden_platforms.append(pid)
            if pid in self.pinned_platforms:
                self.pinned_platforms.remove(pid)
        self._on_platforms_changed()

    def open_platform_manager(self):
        PlatformManageDialog(self).exec()

    def _open_platform_context_menu(self, pos: QPoint):
        item = self.platform_list.itemAt(pos)
        menu = QMenu(self)
        th = get_theme(self.theme_id)
        if item is not None:
            row = self.platform_list.row(item)
            if 0 <= row < len(self.visible_pids):
                pid = self.visible_pids[row]
                p = self._p(pid)
                is_pin = pid in self.pinned_platforms
                act_pin = menu.addAction(
                    icons.ui_icon("pin", th["accent"] if is_pin else th["text_sub"], 14),
                    "取消置顶固定" if is_pin else f"置顶固定「{p['name']}」",
                )
                act_pin.triggered.connect(lambda: self.toggle_pin_platform(pid))

                if p.get("custom"):
                    act_ed = menu.addAction(icons.ui_icon("edit", th["text_sub"], 14), "编辑平台配置...")
                    act_ed.triggered.connect(lambda: self.edit_custom_platform_dialog(pid))
                    act_del = menu.addAction(icons.ui_icon("trash", th["danger_fg"], 14), f"删除「{p['name']}」...")
                    act_del.triggered.connect(lambda: self.delete_custom_platform(pid))
                else:
                    act_hid = menu.addAction(icons.ui_icon("eye_off", th["text_muted"], 14), f"隐藏「{p['name']}」")
                    act_hid.triggered.connect(lambda: self.toggle_hide_platform(pid))
                menu.addSeparator()

        act_add = menu.addAction(icons.ui_icon("plus", th["accent"], 14), "添加自定义平台...")
        act_add.triggered.connect(self.add_custom_platform_dialog)
        act_mgr = menu.addAction(icons.ui_icon("sliders", th["text_sub"], 14), "管理 / 固定 / 恢复平台...")
        act_mgr.triggered.connect(self.open_platform_manager)
        menu.exec(self.platform_list.mapToGlobal(pos))

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("F5"), self, activated=self.do_reload_or_stop)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.do_reload_or_stop)
        QShortcut(QKeySequence("Alt+Left"), self, activated=self.do_back)
        QShortcut(QKeySequence("Alt+Right"), self, activated=self.do_forward)
        QShortcut(QKeySequence("Ctrl+B"), self, activated=self.toggle_sidebar)
        QShortcut(QKeySequence("Ctrl+D"), self, activated=self.open_dashboard)
        QShortcut(QKeySequence("Ctrl+0"), self, activated=self.reset_zoom)
        QShortcut(QKeySequence("Ctrl+="), self, activated=lambda: self.adjust_zoom(0.1))
        QShortcut(QKeySequence("Ctrl+-"), self, activated=lambda: self.adjust_zoom(-0.1))
        QShortcut(QKeySequence("Escape"), self, activated=self._exit_video_fullscreen_shortcut)

        for i in range(9):
            QShortcut(
                QKeySequence(f"Ctrl+{i + 1}"),
                self,
                activated=lambda _i=i: self._select_visible_platform(_i),
            )
            QShortcut(
                QKeySequence(f"Alt+{i + 1}"),
                self,
                activated=lambda _i=i: self._switch_account_by_index(_i),
            )

    def _select_visible_platform(self, idx: int):
        if 0 <= idx < len(self.visible_pids):
            self.select_platform(self.visible_pids[idx])

    # ============================================================ 侧栏折叠
    def toggle_sidebar(self):
        self._apply_sidebar_collapsed(not self.sidebar_collapsed, save=True)

    def _apply_sidebar_collapsed(self, collapsed: bool, save: bool = True):
        self.sidebar_collapsed = collapsed
        self.sidebar.setFixedWidth(70 if collapsed else 252)
        self.brand_text_wrap.setVisible(not collapsed)
        self.acc_panel_hdr.setVisible(not collapsed)
        self.side_acc_list_wrap.setVisible(not collapsed)
        self.compact_acc_btn.setVisible(collapsed)
        self.plat_hdr.setVisible(not collapsed)
        self.plat_manage_bar.setVisible(not collapsed)
        self.sidebar_footer.setVisible(not collapsed)
        self.brand_logo.setVisible(not collapsed)

        self.btn_overview.setText("" if collapsed else "数据汇总与选题")
        self.account_panel_layout.setContentsMargins(
            3 if collapsed else 10, 5 if collapsed else 8,
            3 if collapsed else 10, 5 if collapsed else 8,
        )
        self.collapse_btn.setIcon(
            icons.ui_icon("sidebar_expand" if collapsed else "sidebar_collapse", "#94A3B8", 16)
        )
        self.collapse_btn.setIconSize(QSize(16, 16))

        for pid, r in self.platform_rows.items():
            r["text_wrap"].setVisible(not collapsed)
            r["accent"].setVisible(not collapsed)
            r["dot"].setVisible(not collapsed)
            r["layout"].setContentsMargins(6 if collapsed else 8, 4, 6 if collapsed else 10, 4)
            self.platform_items[pid].setSizeHint(QSize(44 if collapsed else 222, 42 if collapsed else 44))

        self._update_compact_account_btn()
        if save:
            self._save_state()

    def _update_compact_account_btn(self):
        acc = self._acc(self.cur_acc)
        idx = self.accounts.index(acc) + 1
        c = acc["color"]
        self.compact_acc_btn.setText(f"{idx}")
        self.compact_acc_btn.setToolTip(f"当前账号：{acc['name']}（点击切换或添加账号）")
        self.compact_acc_btn.setStyleSheet(
            f"background:{c};color:#FFFFFF;border:none;border-radius:10px;"
            "font-size:14px;font-weight:700;"
        )

    def _show_compact_account_menu(self):
        menu = QMenu(self)
        for acc in self.accounts:
            act = menu.addAction(f"{'● ' if acc['id'] == self.cur_acc else '○ '}{acc['name']}")
            act.triggered.connect(lambda _=False, aid=acc["id"]: self.switch_account(aid))
        menu.addSeparator()
        add_act = menu.addAction(icons.ui_icon("plus", "#60A5FA", 14), "添加新账号...")
        add_act.triggered.connect(self.add_account_dialog)
        menu.exec(self.compact_acc_btn.mapToGlobal(QPoint(44, 0)))

    # ============================================================ 账号矩阵 UI 与管理
    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _rebuild_account_controls(self):
        self._clear_layout(self.side_acc_layout)
        self._clear_layout(self.acc_pill_layout)
        self.side_acc_btns.clear()
        self.top_acc_pills.clear()

        self.acc_count_badge.setText(str(len(self.accounts)))

        for idx, acc in enumerate(self.accounts):
            aid = acc["id"]
            is_cur = (aid == self.cur_acc)

            sbtn = QPushButton(objectName="sideAccBtn")
            sbtn.setProperty("active", "true" if is_cur else "false")
            sbtn.setCursor(Qt.PointingHandCursor)
            sbtn.setContextMenuPolicy(Qt.CustomContextMenu)
            sbtn.customContextMenuRequested.connect(
                lambda pos, _aid=aid, _b=sbtn: self._open_account_menu(_aid, _b.mapToGlobal(pos))
            )
            sbtn.clicked.connect(lambda _=False, _aid=aid: self.switch_account(_aid))
            sbtn.setToolTip(f"切换到 {acc['name']}（Alt+{idx + 1}）· 右键可重命名或删除")

            slay = QHBoxLayout(sbtn)
            slay.setContentsMargins(8, 0, 8, 0)
            slay.setSpacing(8)
            badge_dot = QLabel()
            badge_dot.setFixedSize(9, 9)
            badge_dot.setStyleSheet(f"background:{acc['color']};border-radius:4px;")
            th = get_theme(self.theme_id)
            name_lbl = QLabel(acc["name"])
            name_lbl.setStyleSheet(
                f"color:{th['text_bright']};font-size:12px;font-weight:600;"
                if is_cur else f"color:{th['text_sub']};font-size:12px;font-weight:500;"
            )
            cnt_lbl = QLabel(f"{self._logged_count_for_account(aid)}/{len(self._active_platforms())}")
            cnt_lbl.setStyleSheet(f"color:{th['text_muted']};font-size:11px;")
            more_btn = QPushButton()
            more_btn.setFixedSize(20, 20)
            more_btn.setIcon(icons.ui_icon("more", th["text_muted"], 13))
            more_btn.setStyleSheet(
                "QPushButton{background:transparent;border:none;border-radius:5px;}"
                f"QPushButton:hover{{background:{th['hover_bg']};}}"
            )
            more_btn.setCursor(Qt.PointingHandCursor)
            more_btn.clicked.connect(
                lambda _=False, _aid=aid, _mb=more_btn: self._open_account_menu(
                    _aid, _mb.mapToGlobal(QPoint(0, _mb.height() + 2))
                )
            )

            slay.addWidget(badge_dot)
            slay.addWidget(name_lbl, 1)
            slay.addWidget(cnt_lbl)
            slay.addWidget(more_btn)
            sbtn.setFixedHeight(30)

            self.side_acc_layout.addWidget(sbtn)
            self.side_acc_btns[aid] = {"btn": sbtn, "count": cnt_lbl, "name": name_lbl}

            pill = QPushButton(objectName="accPill")
            pill.setProperty("active", "true" if is_cur else "false")
            pill.setCursor(Qt.PointingHandCursor)
            pill.setContextMenuPolicy(Qt.CustomContextMenu)
            pill.customContextMenuRequested.connect(
                lambda pos, _aid=aid, _b=pill: self._open_account_menu(_aid, _b.mapToGlobal(pos))
            )
            pill.clicked.connect(lambda _=False, _aid=aid: self.switch_account(_aid))
            pill.setToolTip(f"{acc['name']}（Alt+{idx + 1}）· 右键可编辑/删除")

            self._style_top_pill(pill, acc, is_cur)
            self.acc_pill_layout.addWidget(pill)
            self.top_acc_pills[aid] = pill

        th = get_theme(self.theme_id)
        add_pill = QPushButton("添加账号" if len(self.accounts) < 3 else "", objectName="accAddPill")
        add_pill.setIcon(icons.ui_icon("plus", th["accent"], 13))
        add_pill.setIconSize(QSize(13, 13))
        add_pill.setCursor(Qt.PointingHandCursor)
        add_pill.setToolTip("添加账号 2 / 账号 3 等独立登录空间")
        add_pill.clicked.connect(self.add_account_dialog)
        self.acc_pill_layout.addWidget(add_pill)

        self._update_compact_account_btn()
        self._refresh_status_account()

    def _style_top_pill(self, pill: QPushButton, acc: dict, is_cur: bool):
        th = get_theme(self.theme_id)
        logged_here = (not self.in_dashboard) and self.is_logged(acc["id"], self.cur_pid)
        dot_char = "●" if (logged_here or self.in_dashboard and is_cur) else "○"
        pill.setText(f"{dot_char} {acc['name']}")
        if is_cur:
            pill.setStyleSheet(
                f"QPushButton#accPill{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {th['selected_bg_l']},stop:1 {th['selected_bg_r']});"
                f"color:{th['text_bright']};"
                f"border:1px solid {acc['color']};border-radius:7px;"
                "padding:4px 10px;font-size:12px;font-weight:600;}"
            )
        else:
            pill.setStyleSheet("")
            pill.setProperty("active", "false")
            pill.style().unpolish(pill)
            pill.style().polish(pill)

    def _next_account_defaults(self):
        used_nums = set()
        for a in self.accounts:
            m = re.search(r"(\d+)$", a["name"].strip())
            if m:
                used_nums.add(int(m.group(1)))
        n = 1
        while n in used_nums:
            n += 1
        used_colors = {a["color"] for a in self.accounts}
        next_color = next(
            (c for c, _ in ACCOUNT_COLORS if c not in used_colors),
            ACCOUNT_COLORS[(n - 1) % len(ACCOUNT_COLORS)][0],
        )
        return f"账号 {n}", next_color

    def add_account_dialog(self):
        default_name, default_color = self._next_account_defaults()
        dlg = AccountDialog("添加新账号", default_name, default_color, "创建并切换", self)
        if dlg.exec() != QDialog.Accepted:
            return
        name, color = dlg.result_data()
        existing_ids = {a["id"] for a in self.accounts}
        k = 2
        while f"acc_{k}" in existing_ids:
            k += 1
        new_id = f"acc_{k}"
        self.accounts.append({
            "id": new_id,
            "name": name,
            "color": color,
            "legacy": False,
        })
        self.known_logged.setdefault(new_id, [])
        self._save_state()
        self.switch_account(new_id)

    def edit_account_dialog(self, acc_id: str):
        acc = self._acc(acc_id)
        dlg = AccountDialog("编辑账号", acc["name"], acc["color"], "保存修改", self)
        if dlg.exec() != QDialog.Accepted:
            return
        name, color = dlg.result_data()
        acc["name"] = name
        acc["color"] = color
        self._save_state()
        self._rebuild_account_controls()
        if self.in_dashboard:
            self.dashboard.refresh(self.cur_acc, self.accounts)

    def _open_account_menu(self, acc_id: str, global_pos: QPoint):
        acc = self._acc(acc_id)
        menu = QMenu(self)

        act_switch = menu.addAction(icons.ui_icon("user", "#93C5FD", 14), f"切换到「{acc['name']}」")
        act_switch.setEnabled(acc_id != self.cur_acc)
        act_switch.triggered.connect(lambda: self.switch_account(acc_id))

        act_edit = menu.addAction(icons.ui_icon("edit", "#CBD5E1", 14), "重命名 / 更换颜色...")
        act_edit.triggered.connect(lambda: self.edit_account_dialog(acc_id))

        act_add = menu.addAction(icons.ui_icon("plus", "#60A5FA", 14), "添加新账号...")
        act_add.triggered.connect(self.add_account_dialog)

        menu.addSeparator()

        act_del = menu.addAction(icons.ui_icon("trash", "#FDA4AF", 14), f"删除「{acc['name']}」...")
        if len(self.accounts) <= 1 or acc.get("legacy"):
            act_del.setEnabled(False)
            if acc.get("legacy"):
                act_del.setText("主账号不可删除（可重命名或清除登录）")
        else:
            act_del.triggered.connect(lambda: self.delete_account(acc_id))

        menu.exec(global_pos)

    def delete_account(self, acc_id: str):
        acc = self._acc(acc_id)
        if len(self.accounts) <= 1 or acc.get("legacy"):
            return
        r = QMessageBox.question(
            self,
            "删除账号",
            f"确定删除「{acc['name']}」及其所有平台的本地登录数据？\n"
            "此操作仅影响该账号，不会影响其他账号。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if r != QMessageBox.Yes:
            return

        if self.cur_acc == acc_id:
            self.cur_acc = next(a["id"] for a in self.accounts if a["id"] != acc_id)

        keys_to_drop = [k for k in list(self.views.keys()) if k[0] == acc_id]
        for key in keys_to_drop:
            v = self.views.pop(key, None)
            if v:
                self.stack.removeWidget(v)
                v.close_view()
                v.deleteLater()
            prof = self.profiles.pop(key, None)
            if prof:
                prof.deleteLater()
            self.cookie_names.pop(key, None)
            self.loading_state.pop(key, None)

        self.accounts = [a for a in self.accounts if a["id"] != acc_id]
        self.known_logged_qt.pop(acc_id, None)
        self.known_logged_wv2.pop(acc_id, None)
        self._save_state()

        for acc_dir in (PROF_DIR / acc_id, WV2_PROF_DIR / acc_id):
            if acc_dir.exists():
                QTimer.singleShot(800, lambda d=acc_dir: shutil.rmtree(d, ignore_errors=True))

        self._rebuild_account_controls()
        if self.in_dashboard:
            self.open_dashboard()
        else:
            self.select(self.cur_acc, self.cur_pid)

    def _switch_account_by_index(self, idx: int):
        if 0 <= idx < len(self.accounts):
            self.switch_account(self.accounts[idx]["id"])

    def switch_account(self, acc_id: str):
        if not any(a["id"] == acc_id for a in self.accounts):
            return
        self.cur_acc = acc_id
        self._rebuild_account_controls()
        if self.in_dashboard:
            self.open_dashboard()
        else:
            self.select(self.cur_acc, self.cur_pid)

    # ============================================================ 数据汇总与选题中心
    def open_dashboard(self):
        self.in_dashboard = True
        self.stack.setCurrentWidget(self.dashboard)
        self.dashboard.refresh(self.cur_acc, self.accounts)

        self.btn_overview.setProperty("active", "true")
        self.btn_overview.style().unpolish(self.btn_overview)
        self.btn_overview.style().polish(self.btn_overview)

        self.platform_list.blockSignals(True)
        self.platform_list.clearSelection()
        self.platform_list.setCurrentRow(-1)
        self.platform_list.blockSignals(False)

        th = get_theme(self.theme_id)
        for r in self.platform_rows.values():
            r["accent"].setStyleSheet("background:transparent;border-radius:2px;")
            r["name"].setStyleSheet(f"color:{th['text']};font-size:13px;font-weight:500;")

        self.nav_wrap.setVisible(False)
        self.plat_actions_wrap.setVisible(False)
        self.login_badge.setVisible(False)
        self.overseas_banner.setVisible(False)
        self.wv2_migrate_banner.setVisible(False)
        self.load_bar.setValue(0)
        self.cur_icon_lbl.setPixmap(icons.ui_icon("chart", th["accent"], 22).pixmap(22, 22))
        self.cur_name_lbl.setText("数据汇总与选题中心")
        self._update_url_display("本地数据中心 · 支持一键同步实时流量与选题管理")
        self.zoom_btn.setText("—")
        self._refresh_status_account()
        self.refresh_all_for_current_account()
        self._save_state()

    def _jump_from_dashboard(self, pid: str, mode: str):
        if self.region_filter != "all" and self._p(pid).get("region") != self.region_filter:
            self.set_region_filter("all")
        self.select_platform(pid)
        if mode == "publish":
            QTimer.singleShot(120, lambda: self.goto("publish"))

    # ============================================================ 内核切换、编解码诊断与视频全屏
    def _update_engine_badge(self):
        if self.engine == "webview2":
            ver = self.wv2_info.get("version", "")
            short_ver = ver.split(".")[0] if ver else ""
            lbl = f"● Edge WebView2{(' ' + short_ver) if short_ver else ''} · 全编码 ▾"
            self.engine_btn.setText(lbl)
            self.engine_btn.setProperty("engine", "webview2")
        else:
            self.engine_btn.setText("○ QtWebEngine · 兼容模式 ▾")
            self.engine_btn.setProperty("engine", "qtwebengine")
        self.engine_btn.style().unpolish(self.engine_btn)
        self.engine_btn.style().polish(self.engine_btn)

    def _show_engine_menu(self):
        menu = QMenu(self)
        ver = self.wv2_info.get("version", "")
        wv2_lbl = (
            f"{'✓ ' if self.engine == 'webview2' else '   '}Edge WebView2 全编码内核（推荐 · H.264/HEVC/AAC"
            + (f" · Edge {ver}" if ver else "")
            + "）"
        )
        act_wv2 = menu.addAction(wv2_lbl)
        act_wv2.setEnabled(self.wv2_available)
        if not self.wv2_available:
            act_wv2.setText("Edge WebView2 不可用（未检测到 Windows EdgeWebView2 运行时）")
        else:
            act_wv2.triggered.connect(lambda: self.switch_engine("webview2"))

        qt_lbl = f"{'✓ ' if self.engine == 'qtwebengine' else '   '}QtWebEngine 兼容内核（保留旧版登录态，仅 VP9/AV1）"
        act_qt = menu.addAction(qt_lbl)
        act_qt.triggered.connect(lambda: self.switch_engine("qtwebengine"))

        menu.addSeparator()
        if self.engine == "webview2" and (not self.in_dashboard) and self._has_legacy_qt_profile(self.cur_acc, self.cur_pid):
            act_mig = menu.addAction(f"从旧内核迁移「{self._p(self.cur_pid)['name']}」登录态...")
            act_mig.triggered.connect(self.migrate_legacy_cookies_for_current)
        act_diag = menu.addAction("查看播放器编解码实时诊断...")
        act_diag.triggered.connect(self.open_codec_diag)

        pos = self.engine_btn.mapToGlobal(QPoint(0, -menu.sizeHint().height() - 4))
        menu.exec(pos)

    def switch_engine(self, new_engine: str):
        if new_engine == self.engine:
            return
        if new_engine == "webview2" and not self.wv2_available:
            QMessageBox.warning(self, "未检测到 WebView2", "当前系统未检测到 Microsoft Edge WebView2 运行时。")
            return

        if self._video_fullscreen:
            self._on_fullscreen_changed(False)

        # 平滑关闭当前引擎的所有视图（保留各自磁盘上的登录目录互不干扰）
        for key in list(self.views.keys()):
            v = self.views.pop(key, None)
            if v:
                self.stack.removeWidget(v)
                v.close_view()
                v.deleteLater()
            prof = self.profiles.pop(key, None)
            if prof:
                prof.deleteLater()
            self.cookie_names.pop(key, None)
            self.loading_state.pop(key, None)

        self.engine = new_engine
        self._update_engine_badge()
        self._save_state()
        self._rebuild_account_controls()

        if self.in_dashboard:
            self.open_dashboard()
        else:
            self.select(self.cur_acc, self.cur_pid)
            tip = (
                "已切换至 Edge WebView2 全编码内核（支持 H.264 / HEVC / AAC / 硬解播放）"
                if new_engine == "webview2"
                else "已切换至 QtWebEngine 兼容内核（已恢复旧版 _profiles 登录态）"
            )
            self._update_url_display(tip)

    def open_codec_diag(self):
        v = self._current_view()
        if not v:
            CodecDiagDialog(self.engine, self.wv2_info, {}, self).exec()
            return

        def on_res(raw):
            data = {}
            if isinstance(raw, str):
                try:
                    data = json.loads(raw)
                except Exception:
                    data = {}
            elif isinstance(raw, dict):
                data = raw
            CodecDiagDialog(self.engine, self.wv2_info, data, self).exec()

        v.run_js(CODEC_DIAG_JS, on_res)

    def _has_legacy_qt_profile(self, acc_id: str, pid: str) -> bool:
        pdir = self._profile_dir(acc_id, pid)
        return (pdir / "Cookies").exists() or (pdir / "Network" / "Cookies").exists()

    def _read_legacy_qt_cookies(self, acc_id: str, pid: str) -> list:
        """读取融媒台旧版 QtWebEngine 保存在本软件 _profiles/ 目录中的 Cookie（只读，不修改旧库）。"""
        pdir = self._profile_dir(acc_id, pid)
        db_path = pdir / "Cookies"
        if not db_path.exists():
            db_path = pdir / "Network" / "Cookies"
        if not db_path.exists():
            return []

        items = []
        now = time.time()
        try:
            uri = f"file:{db_path.as_posix()}?mode=ro"
            con = sqlite3.connect(uri, uri=True, timeout=2.0)
            try:
                cur = con.execute(
                    "SELECT host_key, name, value, path, expires_utc, is_secure, is_httponly "
                    "FROM cookies WHERE value IS NOT NULL AND value != ''"
                )
                for host_key, name, value, path, expires_utc, is_secure, is_httponly in cur.fetchall():
                    if not name:
                        continue
                    exp_ts = 0
                    if expires_utc and int(expires_utc) > 0:
                        ts = int(int(expires_utc) // 1_000_000 - 11644473600)
                        if ts > 0 and ts < now:
                            continue  # 跳过已过期 Cookie
                        exp_ts = max(0, ts)
                    items.append({
                        "name": str(name),
                        "value": str(value),
                        "domain": str(host_key or ""),
                        "path": str(path or "/"),
                        "secure": bool(is_secure),
                        "httpOnly": bool(is_httponly),
                        "expires": exp_ts,
                    })
            finally:
                con.close()
        except Exception:
            return []
        return items

    def migrate_legacy_cookies_for_current(self):
        """将旧版 QtWebEngine 的同平台登录 Cookie 一键迁移到 Edge WebView2 并刷新页面。"""
        if self.in_dashboard or self.engine != "webview2":
            return
        acc_id, pid = self.cur_acc, self.cur_pid
        p = self._p(pid)
        acc = self._acc(acc_id)
        if not self._has_legacy_qt_profile(acc_id, pid):
            self._update_url_display(f"未在旧内核目录找到「{acc['name']} · {p['name']}」的登录数据")
            return

        collected = self._read_legacy_qt_cookies(acc_id, pid)
        if not collected:
            self._update_url_display(f"旧内核中未找到「{p['name']}」的有效登录 Cookie，请直接扫码登录")
            return

        v = self.ensure_view(acc_id, pid)
        host = QUrl(p["home"]).host()
        parts = host.split(".")
        default_domain = "." + ".".join(parts[-2:]) if len(parts) >= 2 else host
        count = v.import_cookies(collected, default_domain)
        key = (acc_id, pid)
        for item in collected:
            if item.get("name"):
                self.cookie_names.setdefault(key, set()).add(item["name"])

        marker = self._wv2_profile_dir(acc_id, pid) / ".migrated_from_qt"
        try:
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("1", encoding="utf-8")
        except Exception:
            pass

        self._update_url_display(f"✓ 已从旧内核迁移 {count} 条 Cookie 到 Edge WebView2，正在刷新「{p['name']}」...")
        QTimer.singleShot(250, lambda _v=v, _u=p["home"]: _v.load_url(_u))
        QTimer.singleShot(1200, lambda _a=acc_id, _p=pid: self.refresh_state(_a, _p))

    def _on_fullscreen_changed(self, is_fs: bool):
        if is_fs == self._video_fullscreen:
            return
        self._video_fullscreen = is_fs
        if is_fs:
            self._pre_fs_maximized = self.isMaximized()
            self.sidebar.hide()
            self.topbar.hide()
            self.load_bar.hide()
            self.overseas_banner.hide()
            self.wv2_migrate_banner.hide()
            self.statusbar.hide()
            self.showFullScreen()
        else:
            if self._pre_fs_maximized:
                self.showMaximized()
            else:
                self.showNormal()
            self.sidebar.show()
            self.topbar.show()
            self.load_bar.show()
            self.statusbar.show()
            self.refresh_state(self.cur_acc, self.cur_pid)

    def _exit_video_fullscreen_shortcut(self):
        if not self._video_fullscreen:
            return
        v = self._current_view()
        if v:
            v.exit_fullscreen()
        self._on_fullscreen_changed(False)

    # ============================================================ 实时数据同步（In-Page JS）
    def sync_current_platform_only(self):
        if self.in_dashboard:
            self.sync_current_account_data()
            return
        self._run_js_sync_for(self.cur_acc, self.cur_pid, notify_status=True)

    def sync_current_account_data(self):
        """同步当前账号下已打开及历史已登录的平台（自动唤醒 B站 / 小红书 / 抖音等官方接口平台）。"""
        acc_id = self.cur_acc
        open_targets = [pid for (aid, pid) in self.views.keys() if aid == acc_id and self.is_logged(aid, pid)]
        known = list(self.known_logged.get(acc_id, []))
        # 支持后台官方接口 / 微前端自动同步的核心平台：如果历史已登录但尚未在本次会话打开，自动静默拉起同步
        auto_boot = []
        for pid in ("bilibili", "xiaohongshu", "douyin", "kuaishou", "channels"):
            if pid in open_targets:
                continue
            has_prof = (
                (self._wv2_profile_dir(acc_id, pid) / "EBWebView").exists()
                if self.engine == "webview2"
                else (self._profile_dir(acc_id, pid) / "Cookies").exists()
            )
            if has_prof and (pid in known or pid == "bilibili"):
                self.ensure_view(acc_id, pid)
                auto_boot.append(pid)

        total_count = len(open_targets) + len(auto_boot)
        if total_count == 0:
            self.dashboard.set_sync_status("请先打开任意已登录平台（如 B站 / 小红书 / 抖音 / 视频号 / 快手 / YouTube），再点击同步")
            return

        batch = {"ok": [], "total": total_count}
        self.dashboard.set_sync_status(f"正在同步 {total_count} 个平台...")
        for pid in open_targets:
            self._run_js_sync_for(acc_id, pid, notify_status=True, batch=batch)
        if auto_boot:
            QTimer.singleShot(
                4500,
                lambda _pids=auto_boot, _b=batch: [
                    self._run_js_sync_for(acc_id, p, notify_status=True, batch=_b) for p in _pids
                ],
            )

    def _run_js_sync_for(self, acc_id: str, pid: str, notify_status: bool = False, batch: dict = None):
        v = self.views.get((acc_id, pid))
        if not v:
            return
        js = get_sync_js(pid)
        v.run_js(js)

        attempts = {"n": 0}
        timer = QTimer(self)

        def poll():
            attempts["n"] += 1

            def on_val(raw):
                if raw:
                    timer.stop()
                    if timer in self._sync_timers:
                        self._sync_timers.remove(timer)
                    try:
                        parsed = json.loads(raw) if isinstance(raw, str) else (raw if isinstance(raw, dict) else {})
                    except Exception:
                        parsed = {}
                    if parsed.get("ok"):
                        parsed["source"] = "auto"
                        parsed.pop("ok", None)
                        parsed.pop("platform", None)
                        parsed = sanitize_auto_metric(parsed)
                        # 若清洗后所有核心数值全为 0，视为未采到有效指标，避免写入空记录
                        has_any = any(int(parsed.get(k, 0) or 0) > 0 for k in ("views", "fans", "likes", "favs", "comments", "shares"))
                        pname = self._p(pid)["name"]
                        if has_any:
                            self.analytics.update_metric(acc_id, pid, parsed)
                            self.dashboard.refresh(self.cur_acc, self.accounts)
                            if batch is not None:
                                if pname not in batch["ok"]:
                                    batch["ok"].append(pname)
                                msg = f"✓ 已同步 {'、'.join(batch['ok'])}（共 {len(batch['ok'])} 个平台）"
                            else:
                                msg = f"✓ 已同步 {pname}（播放 {parsed.get('views', 0):,} / 粉丝 {parsed.get('fans', 0):,}）"
                            self.dashboard.set_sync_status(msg)
                            if notify_status and not self.in_dashboard:
                                self._update_url_display(msg)
                        elif notify_status and batch is None:
                            self.dashboard.set_sync_status(f"{pname} 未读到有效数据（请打开创作者首页后再试）")
                    else:
                        if notify_status and (batch is None or not batch["ok"]):
                            self.dashboard.set_sync_status(
                                f"{self._p(pid)['name']} 未读取到数据（请确认已进入创作者首页，或点「录入/校准」）"
                            )
                elif attempts["n"] >= 34:
                    timer.stop()
                    if timer in self._sync_timers:
                        self._sync_timers.remove(timer)

            v.run_js("window.__rmt_sync_res", on_val)

        timer.timeout.connect(poll)
        self._sync_timers.append(timer)
        timer.start(350)

    # ============================================================ 平台切换与双内核视图管理
    def on_platform_row(self, row: int):
        if row < 0 or row >= len(self.visible_pids):
            return
        self.select(self.cur_acc, self.visible_pids[row])

    def select_platform(self, pid: str):
        if pid not in self.visible_pids:
            self.set_region_filter("all")
        idx = self.visible_pids.index(pid)
        self.platform_list.blockSignals(True)
        self.platform_list.setCurrentRow(idx)
        self.platform_list.blockSignals(False)
        self.select(self.cur_acc, pid)

    def ensure_view(self, acc_id: str, pid: str):
        key = (acc_id, pid)
        if key in self.views:
            return self.views[key]

        p = self._p(pid)
        self.cookie_names[key] = set()
        self.loading_state[key] = False

        if self.engine == "webview2" and self.wv2_available:
            udir = self._wv2_profile_dir(acc_id, pid)
            view = WebView2View(udir, initial_url=p["home"], parent=self)
            # 首次升级到 Edge WebView2 时，自动把旧版 QtWebEngine 登录 Cookie 无感同步过来（仅执行一次）
            marker = udir / ".migrated_from_qt"
            if (not marker.exists()) and self._has_legacy_qt_profile(acc_id, pid):
                legacy_cookies = self._read_legacy_qt_cookies(acc_id, pid)
                if legacy_cookies:
                    host = QUrl(p["home"]).host()
                    parts = host.split(".")
                    default_domain = "." + ".".join(parts[-2:]) if len(parts) >= 2 else host
                    view.import_cookies(legacy_cookies, default_domain)
                    for item in legacy_cookies:
                        if item.get("name"):
                            self.cookie_names[key].add(item["name"])
                    try:
                        marker.write_text("1", encoding="utf-8")
                    except Exception:
                        pass
            view.urlChangedStr.connect(lambda u, _k=key: self._on_url(_k, u))
            view.loadStarted.connect(lambda _k=key: self._on_load_started(_k))
            view.loadProgress.connect(lambda prog, _k=key: self._on_load_progress(_k, prog))
            view.loadFinished.connect(lambda ok, _k=key: self._on_load_finished(_k, ok))
            view.fullScreenChanged.connect(self._on_fullscreen_changed)
            view.cookiesUpdated.connect(lambda names, _k=key: self._on_cookies_batch(_k, names))
            view.zoomChanged.connect(lambda _z, _k=key: self._on_zoom_changed(_k))
            view.initFailed.connect(lambda err, _k=key: self._on_wv2_init_failed(_k, err))
            self.stack.addWidget(view)
            self.views[key] = view
            return view

        return self._create_qt_view(acc_id, pid)

    def _create_qt_view(self, acc_id: str, pid: str) -> PlatformView:
        key = (acc_id, pid)
        p = self._p(pid)
        pdir = self._profile_dir(acc_id, pid)
        pdir.mkdir(parents=True, exist_ok=True)

        prof = QWebEngineProfile(self._profile_storage_name(acc_id, pid), self)
        prof.setPersistentStoragePath(str(pdir))
        prof.setCachePath(str(pdir / "cache"))
        # 保留当前真实 Chromium 版本号，仅剔除 QtWebEngine 标识，避免版本不一致触发安全拦截
        clean_ua = re.sub(r"\s*QtWebEngine/\S+", "", prof.httpUserAgent()) or UA
        prof.setHttpUserAgent(clean_ua)
        try:
            prof.setPersistentCookiesPolicy(QWebEngineProfile.ForcePersistentCookies)
        except Exception:
            pass
        self.profiles[key] = prof
        self.cookie_names[key] = set()
        self.loading_state[key] = False

        store = prof.cookieStore()
        store.cookieAdded.connect(lambda c, _k=key: self._on_cookie(_k, c))
        store.loadAllCookies()

        view = PlatformView(prof, self)
        view.urlChangedStr.connect(lambda u, _k=key: self._on_url(_k, u))
        view.loadStarted.connect(lambda _k=key: self._on_load_started(_k))
        view.loadProgress.connect(lambda prog, _k=key: self._on_load_progress(_k, prog))
        view.loadFinished.connect(lambda ok, _k=key: self._on_load_finished(_k, ok))
        view.fullScreenChanged.connect(self._on_fullscreen_changed)
        view.zoomChanged.connect(lambda _z, _k=key: self._on_zoom_changed(_k))
        view.load_url(p["home"])

        self.stack.addWidget(view)
        self.views[key] = view
        return view

    def _on_wv2_init_failed(self, key, err: str):
        # 若 WebView2 意外初始化失败，自动无感降级到 QtWebEngine，确保工作台始终可用
        old = self.views.pop(key, None)
        if old:
            self.stack.removeWidget(old)
            old.close_view()
            old.deleteLater()
        self.wv2_available = False
        self.engine = "qtwebengine"
        self._update_engine_badge()
        v = self._create_qt_view(key[0], key[1])
        if (not self.in_dashboard) and key == (self.cur_acc, self.cur_pid):
            self.stack.setCurrentWidget(v)
            self._update_url_display(f"Edge WebView2 初始化失败（{err}），已自动切换 QtWebEngine")

    def _on_cookie(self, key, cookie):
        try:
            name = bytes(cookie.name()).decode("utf-8", "ignore")
            self.cookie_names.setdefault(key, set()).add(name)
        except Exception:
            pass

    def _on_cookies_batch(self, key, names: set):
        if isinstance(names, set):
            self.cookie_names.setdefault(key, set()).update(names)
            self.refresh_state(key[0], key[1])

    def _on_zoom_changed(self, key):
        if (not self.in_dashboard) and key == (self.cur_acc, self.cur_pid):
            self._update_zoom_label()

    def _on_url(self, key, url_str: str):
        if (not self.in_dashboard) and key == (self.cur_acc, self.cur_pid):
            self._update_url_display(url_str)
            self._update_nav_buttons()
        self.refresh_state(key[0], key[1])

    def _on_load_started(self, key):
        self.loading_state[key] = True
        if (not self.in_dashboard) and key == (self.cur_acc, self.cur_pid):
            self.load_bar.setValue(12)
            self._update_reload_icon()

    def _on_load_progress(self, key, prog: int):
        if (not self.in_dashboard) and key == (self.cur_acc, self.cur_pid):
            self.load_bar.setValue(max(8, prog))

    def _on_load_finished(self, key, _ok: bool):
        self.loading_state[key] = False
        if (not self.in_dashboard) and key == (self.cur_acc, self.cur_pid):
            self.load_bar.setValue(0)
            self._update_reload_icon()
            self._update_nav_buttons()
        self.refresh_state(key[0], key[1])

    def select(self, acc_id: str, pid: str):
        p = self._p(pid)
        self.in_dashboard = False
        self.cur_acc = acc_id
        self.cur_pid = pid

        self.btn_overview.setProperty("active", "false")
        self.btn_overview.style().unpolish(self.btn_overview)
        self.btn_overview.style().polish(self.btn_overview)

        self.nav_wrap.setVisible(True)
        self.plat_actions_wrap.setVisible(True)
        self.login_badge.setVisible(True)

        view = self.ensure_view(acc_id, pid)
        self.stack.setCurrentWidget(view)

        self.cur_icon_lbl.setPixmap(icons.platform_pixmap(pid, 24))
        self.cur_name_lbl.setText(p["name"])
        self.load_bar.setStyleSheet(
            f"QProgressBar#loadBar{{background:#0D1119;border:none;}}"
            f"QProgressBar#loadBar::chunk{{background:{p['color']};}}"
        )

        th = get_theme(self.theme_id)
        for opid, r in self.platform_rows.items():
            if opid == pid:
                r["accent"].setStyleSheet(f"background:{p['color']};border-radius:2px;")
                r["name"].setStyleSheet(f"color:{th['text_bright']};font-size:13px;font-weight:700;")
            else:
                r["accent"].setStyleSheet("background:transparent;border-radius:2px;")
                r["name"].setStyleSheet(f"color:{th['text']};font-size:13px;font-weight:500;")

        cur_url = view.current_url_str() or p["home"]
        self._update_url_display(cur_url)
        self._update_nav_buttons()
        self._update_reload_icon()
        self._update_zoom_label()
        self._refresh_status_account()
        self.refresh_all_for_current_account()
        self._save_state()

    # ============================================================ 登录状态判定与刷新
    def is_logged(self, acc_id: str, pid: str) -> bool:
        p = self._p(pid)
        key = (acc_id, pid)
        if key in self.views:
            names = self.cookie_names.get(key, set())
            if any(n in names for n in p["cookies"]):
                return True
            if self.loading_state.get(key, True):
                return pid in self.known_logged.get(acc_id, [])
            v = self.views[key]
            u = v.current_url_str()
            if not u or u == "about:blank":
                return False
            login_hints = list(p["login"]) + ["passport.", "/login", "/signin", "oauth", "accounts.google.com"]
            if any(k in u.lower() for k in login_hints):
                return False
            if p["cookies"]:
                return False
            # 自定义平台未配置固定 Cookie 名时：必须存在常见登录态 Cookie 且当前非登录页
            if not names:
                return False
            auth_hints = (
                "session", "sess", "token", "auth", "sid", "uid", "user",
                "login", "passport", "ppinf", "sso", "ticket", "jwt", "remember", "account",
            )
            return any(any(h in n.lower() for h in auth_hints) for n in names)
        return pid in self.known_logged.get(acc_id, [])

    def _record_logged_cache(self, acc_id: str, pid: str, ok: bool):
        lst = self.known_logged.setdefault(acc_id, [])
        changed = False
        if ok and pid not in lst:
            lst.append(pid)
            changed = True
        elif not ok and pid in lst:
            lst.remove(pid)
            changed = True
        if changed:
            self._save_state()

    def _logged_count_for_account(self, acc_id: str) -> int:
        return sum(1 for p in self._active_platforms() if self.is_logged(acc_id, p["id"]))

    def refresh_state(self, acc_id: str, pid: str):
        ok = self.is_logged(acc_id, pid)
        if (acc_id, pid) in self.views:
            self._record_logged_cache(acc_id, pid, ok)

        total_active = len(self._active_platforms())
        if acc_id == self.cur_acc:
            th = get_theme(self.theme_id)
            row = self.platform_rows.get(pid)
            if row:
                row["dot"].setStyleSheet(
                    f"background:{th['logged_fg']};border-radius:4px;"
                    if ok else f"background:{th['border_strong']};border-radius:4px;"
                )
            self.plat_logged_badge.setText(
                f"{self._logged_count_for_account(self.cur_acc)}/{total_active}"
            )

        if acc_id in self.side_acc_btns:
            self.side_acc_btns[acc_id]["count"].setText(
                f"{self._logged_count_for_account(acc_id)}/{total_active}"
            )

        if (not self.in_dashboard) and pid == self.cur_pid and acc_id in self.top_acc_pills:
            self._style_top_pill(self.top_acc_pills[acc_id], self._acc(acc_id), acc_id == self.cur_acc)

        if (not self.in_dashboard) and acc_id == self.cur_acc and pid == self.cur_pid:
            self.login_badge.setText("● 已登录" if ok else "○ 未登录")
            self.login_badge.setProperty("logged", "true" if ok else "false")
            self.login_badge.style().unpolish(self.login_badge)
            self.login_badge.style().polish(self.login_badge)
            is_overseas = (self._p(pid).get("region") == "overseas")
            self.btn_import_cookie.setVisible(is_overseas or bool(self._p(pid).get("custom")))
            show_mig = (
                self.engine == "webview2"
                and (not ok)
                and self._has_legacy_qt_profile(acc_id, pid)
            )
            self.wv2_migrate_banner.setVisible(show_mig)
            self.overseas_banner.setVisible(is_overseas and (not ok) and (not show_mig))

    def refresh_all_for_current_account(self):
        for p in self._active_platforms():
            self.refresh_state(self.cur_acc, p["id"])
        for acc in self.accounts:
            if acc["id"] in self.top_acc_pills:
                self._style_top_pill(
                    self.top_acc_pills[acc["id"]],
                    acc,
                    acc["id"] == self.cur_acc,
                )

    def refresh_loaded_views(self):
        for (acc_id, pid) in list(self.views.keys()):
            self.refresh_state(acc_id, pid)

    # ============================================================ 顶部与底部辅助更新
    def _current_view(self):
        if self.in_dashboard:
            return None
        return self.views.get((self.cur_acc, self.cur_pid))

    def _update_nav_buttons(self):
        v = self._current_view()
        if not v:
            self.btn_back.setEnabled(False)
            self.btn_forward.setEnabled(False)
            return
        self.btn_back.setEnabled(v.can_go_back())
        self.btn_forward.setEnabled(v.can_go_forward())

    def _update_reload_icon(self):
        th = get_theme(self.theme_id)
        loading = self.loading_state.get((self.cur_acc, self.cur_pid), False)
        self.btn_reload.setIcon(
            icons.ui_icon("stop" if loading else "reload", th["text_bright"] if loading else th["text"], 15)
        )
        self.btn_reload.setToolTip("停止加载" if loading else "刷新当前页 (F5 / Ctrl+R)")

    def _update_url_display(self, url_str: str):
        self._last_url = url_str
        shown = url_str if len(url_str) <= 95 else url_str[:92] + "..."
        self.url_copy_btn.setText(shown)

    def _refresh_status_account(self):
        acc = self._acc(self.cur_acc)
        self.status_acc_dot.setStyleSheet(f"background:{acc['color']};border-radius:4px;")
        self.status_acc_lbl.setText(f"{acc['name']} ·")

    def _update_zoom_label(self):
        v = self._current_view()
        if not v:
            self.zoom_btn.setText("—")
            return
        pct = int(round(v.get_zoom() * 100))
        self.zoom_btn.setText(f"{pct}%")

    # ============================================================ 工具栏动作
    def goto(self, kind: str):
        v = self._current_view()
        if not v:
            return
        v.load_url(self._p(self.cur_pid)[kind])

    def do_back(self):
        v = self._current_view()
        if v and v.can_go_back():
            v.back()

    def do_forward(self):
        v = self._current_view()
        if v and v.can_go_forward():
            v.forward()

    def do_reload_or_stop(self):
        v = self._current_view()
        if not v:
            return
        if self.loading_state.get((self.cur_acc, self.cur_pid), False):
            v.stop()
        else:
            v.reload()

    def do_external(self):
        v = self._current_view()
        if not v:
            return
        # 海外平台优先使用“独立账号隔离 Chrome 窗口”，避免与系统默认浏览器串号
        if self._p(self.cur_pid).get("region") == "overseas":
            self.do_open_isolated_chrome()
            return
        u = v.current_url_str()
        if u:
            QDesktopServices.openUrl(QUrl(u))

    def do_open_isolated_chrome(self):
        """使用本机真实 Chrome/Edge 打开当前海外平台，并为每个 (账号, 平台) 分配独立 user-data-dir。"""
        if self.in_dashboard:
            return
        exe = find_system_chromium()
        p = self._p(self.cur_pid)
        v = self._current_view()
        url = (v.current_url_str() if v else "") or p["home"]
        if not exe:
            QDesktopServices.openUrl(QUrl(url))
            return
        ext_dir = PROF_DIR / "_ext_chrome" / self.cur_acc / self.cur_pid
        ext_dir.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.Popen([
                exe,
                f"--user-data-dir={ext_dir}",
                f"--app={p['home']}",
                "--no-first-run",
                "--no-default-browser-check",
            ])
            acc = self._acc(self.cur_acc)
            self._update_url_display(f"已用独立隔离 Chrome 打开「{acc['name']} · {p['name']}」")
        except Exception:
            QDesktopServices.openUrl(QUrl(url))

    def do_import_cookies(self):
        """将外部 Chrome/Edge 导出的 Cookie 注入当前账号的内置平台空间并刷新（双内核通用）。"""
        if self.in_dashboard:
            return
        p = self._p(self.cur_pid)
        acc = self._acc(self.cur_acc)
        host = QUrl(p["home"]).host()
        parts = host.split(".")
        default_domain = "." + ".".join(parts[-2:]) if len(parts) >= 2 else host

        dlg = CookieImportDialog(p["name"], acc["name"], default_domain, self)
        if dlg.exec() != QDialog.Accepted:
            return

        key = (self.cur_acc, self.cur_pid)
        v = self.ensure_view(self.cur_acc, self.cur_pid)
        count = v.import_cookies(dlg.parsed, default_domain)
        for item in dlg.parsed:
            if item.get("name"):
                self.cookie_names.setdefault(key, set()).add(item["name"])

        self._update_url_display(f"✓ 已为「{acc['name']} · {p['name']}」导入 {count} 条 Cookie，正在刷新...")
        QTimer.singleShot(450, lambda _v=v, _u=p["home"]: _v.load_url(_u))
        QTimer.singleShot(1200, lambda _a=self.cur_acc, _p=self.cur_pid: self.refresh_state(_a, _p))

    def copy_current_url(self):
        url = getattr(self, "_last_url", "")
        if not url:
            return
        QApplication.clipboard().setText(url)
        self.url_copy_btn.setText("✓ 已复制链接到剪贴板")
        QTimer.singleShot(1600, lambda u=url: self._update_url_display(u))

    def adjust_zoom(self, delta: float):
        v = self._current_view()
        if not v:
            return
        nf = max(0.5, min(2.0, round(v.get_zoom() + delta, 2)))
        v.set_zoom(nf)
        self._update_zoom_label()

    def reset_zoom(self):
        v = self._current_view()
        if not v:
            return
        v.set_zoom(1.0)
        self._update_zoom_label()

    def do_logout(self):
        if self.in_dashboard:
            return
        p = self._p(self.cur_pid)
        acc = self._acc(self.cur_acc)
        r = QMessageBox.question(
            self,
            "清除登录状态",
            f"清除「{acc['name']}」在「{p['name']}」的登录状态？\n"
            "仅影响当前账号的该平台，下次需要重新登录。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if r != QMessageBox.Yes:
            return
        key = (self.cur_acc, self.cur_pid)
        v = self.views.get(key)
        if v:
            v.clear_all_cookies()
        self.cookie_names[key] = set()
        self._record_logged_cache(self.cur_acc, self.cur_pid, False)
        if v:
            v.load_url(p["home"])
        self.refresh_state(self.cur_acc, self.cur_pid)
        self._update_url_display(f"已清除 {acc['name']} · {p['name']} 的登录态")


def main():
    set_windows_app_id()
    QNetworkProxyFactory.setUseSystemConfiguration(True)
    app = QApplication(sys.argv)
    app.setApplicationName("融媒台")
    app.setStyleSheet(build_qss(DEFAULT_THEME))

    if not (ASSETS_DIR / "rongmeitai.ico").exists():
        icons.export_brand_assets(ASSETS_DIR)
    app.setWindowIcon(icons.brand_icon())

    w = MainWindow()
    w.show()

    t = QTimer()
    t.timeout.connect(w.refresh_loaded_views)
    t.start(2500)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
