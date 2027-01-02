# -*- coding: utf-8 -*-
"""融媒台 · Windows 原生 Microsoft Edge WebView2 嵌入视图（零第三方依赖）
通过纯 Python ctypes + COM 直接嵌入系统内置 Edge WebView2 Runtime：
- 完整支持 H.264 (AVC) / H.265 (HEVC) / AAC / VP9 / AV1 / Widevine DRM / GPU 硬件解码
- 按 (账号, 平台) 分配完全独立的 userDataFolder，彻底隔离登录态
- 支持 CookieManager 读写/导入/清除、JS 执行（数据抓取）、缩放、全屏视频、OAuth 弹窗
"""
import ctypes
from ctypes import (
    wintypes, POINTER, c_void_p, c_int, c_long, c_ulong, c_uint,
    c_int64, c_wchar_p, c_double, c_bool, byref, cast, Structure, WINFUNCTYPE
)
import json
import os
import platform
import struct
import sys
import time
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel

HRESULT = c_long
_OLE_INITIALIZED = False
_RUNTIME_CACHE = None


class GUID(Structure):
    _fields_ = [
        ("Data1", c_ulong),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", wintypes.BYTE * 8),
    ]

    @classmethod
    def from_str(cls, s: str) -> "GUID":
        s = s.strip("{}").replace("-", "")
        d1 = int(s[0:8], 16)
        d2 = int(s[8:12], 16)
        d3 = int(s[12:16], 16)
        d4 = (wintypes.BYTE * 8)(*[int(s[16 + i * 2:18 + i * 2], 16) for i in range(8)])
        return cls(d1, d2, d3, d4)


class RECT(Structure):
    _fields_ = [
        ("left", c_long),
        ("top", c_long),
        ("right", c_long),
        ("bottom", c_long),
    ]


IID_ICoreWebView2_2 = GUID.from_str("{9E8F0CF8-E670-4B5E-B2BC-73E061E3184C}")

if sys.platform == "win32":
    _ole32 = ctypes.windll.ole32
    _ole32.CoTaskMemFree.argtypes = [c_void_p]
    _ole32.CoTaskMemFree.restype = None
    _user32 = ctypes.windll.user32
else:
    _ole32 = None
    _user32 = None


def _ensure_ole_init():
    global _OLE_INITIALIZED
    if sys.platform == "win32" and not _OLE_INITIALIZED:
        try:
            _ole32.OleInitialize(None)
        except Exception:
            pass
        _OLE_INITIALIZED = True


def _read_and_free_wstr(ptr_val) -> str:
    if not ptr_val:
        return ""
    try:
        return ctypes.wstring_at(ptr_val)
    finally:
        if _ole32 is not None:
            _ole32.CoTaskMemFree(ptr_val)


def _vcall(obj_ptr, index: int, restype, *argtypes):
    vtbl = cast(obj_ptr, POINTER(POINTER(c_void_p))).contents
    fn = WINFUNCTYPE(restype, c_void_p, *argtypes)(vtbl[index])
    return lambda *args: fn(obj_ptr, *args)


def _com_release(ptr):
    if ptr:
        try:
            _vcall(ptr, 2, c_ulong)()
        except Exception:
            pass


class _COMHandler:
    """最小化 COM 回调对象（IUnknown + Invoke），供 WebView2 异步事件与完成回调使用。"""

    def __init__(self, invoke_argtypes, py_callback):
        self._ref = 1
        self._py_cb = py_callback

        qi_type = WINFUNCTYPE(HRESULT, c_void_p, POINTER(GUID), POINTER(c_void_p))
        ar_type = WINFUNCTYPE(c_ulong, c_void_p)
        rl_type = WINFUNCTYPE(c_ulong, c_void_p)
        in_type = WINFUNCTYPE(HRESULT, c_void_p, *invoke_argtypes)

        def _qi(this, riid, ppv):
            ppv[0] = this
            self._ref += 1
            return 0

        def _ar(this):
            self._ref += 1
            return self._ref

        def _rl(this):
            self._ref -= 1
            return self._ref

        def _inv(this, *args):
            try:
                self._py_cb(*args)
            except Exception:
                pass
            return 0

        self._f_qi = qi_type(_qi)
        self._f_ar = ar_type(_ar)
        self._f_rl = rl_type(_rl)
        self._f_in = in_type(_inv)
        self._vtbl = (c_void_p * 4)(
            cast(self._f_qi, c_void_p),
            cast(self._f_ar, c_void_p),
            cast(self._f_rl, c_void_p),
            cast(self._f_in, c_void_p),
        )
        self._vptr = c_void_p(ctypes.addressof(self._vtbl))
        self.ptr = ctypes.addressof(self._vptr)


def _py_arch_name() -> str:
    m = platform.machine().lower()
    if "arm" in m or "aarch64" in m:
        return "arm64"
    return "x64" if struct.calcsize("P") == 8 else "x86"


def _pe_arch_matches(dll_path: Path) -> bool:
    try:
        with open(dll_path, "rb") as f:
            hdr = f.read(512)
        if len(hdr) < 64 or hdr[:2] != b"MZ":
            return False
        pe_off = struct.unpack_from("<I", hdr, 0x3C)[0]
        with open(dll_path, "rb") as f:
            f.seek(pe_off + 4)
            machine = struct.unpack("<H", f.read(2))[0]
        arch = _py_arch_name()
        expected = {"x64": 0x8664, "x86": 0x014C, "arm64": 0xAA64}[arch]
        return machine == expected
    except Exception:
        return False


def _ver_tuple(ver_str: str):
    parts = []
    for seg in ver_str.split("."):
        try:
            parts.append(int(seg))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def detect_webview2_runtime(force_refresh: bool = False):
    """检测本机 Windows Edge WebView2 Runtime。
    返回 (available: bool, info: dict)。
    """
    global _RUNTIME_CACHE
    if _RUNTIME_CACHE is not None and not force_refresh:
        return _RUNTIME_CACHE

    if sys.platform != "win32":
        _RUNTIME_CACHE = (False, {})
        return _RUNTIME_CACHE

    arch = _py_arch_name()
    reg_ver = ""
    try:
        import winreg
        reg_paths = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"),
        ]
        for hive, sub in reg_paths:
            try:
                with winreg.OpenKey(hive, sub) as k:
                    pv, _ = winreg.QueryValueEx(k, "pv")
                    if pv and pv != "0.0.0.0":
                        reg_ver = str(pv)
                        break
            except OSError:
                continue
    except Exception:
        pass

    # 1. 优先直接定位系统已安装的 EdgeWebView2 Runtime 内的 EmbeddedBrowserWebView.dll（零外部 DLL 依赖）
    app_roots = [
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Microsoft" / "EdgeWebView" / "Application",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Microsoft" / "EdgeWebView" / "Application",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "EdgeWebView" / "Application",
    ]
    found_direct = []
    for root in app_roots:
        if not root.exists():
            continue
        try:
            for d in root.iterdir():
                if not d.is_dir() or not d.name[0].isdigit():
                    continue
                dll = d / "EBWebView" / arch / "EmbeddedBrowserWebView.dll"
                if dll.exists() and _pe_arch_matches(dll):
                    found_direct.append((_ver_tuple(d.name), d.name, str(dll)))
        except Exception:
            continue

    if found_direct:
        found_direct.sort(key=lambda x: x[0], reverse=True)
        _, ver_str, dll_path = found_direct[0]
        _RUNTIME_CACHE = (True, {
            "mode": "direct",
            "dll_path": dll_path,
            "version": ver_str or reg_ver,
            "arch": arch,
        })
        return _RUNTIME_CACHE

    # 2. 备选：查找兼容架构的 WebView2Loader.dll
    base_dir = Path(__file__).resolve().parent
    loader_candidates = [
        base_dir / "WebView2Loader.dll",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Microsoft Office" / "root" / "Office16" / "WebView2Loader.dll",
    ]
    for c in loader_candidates:
        if c.exists() and _pe_arch_matches(c):
            _RUNTIME_CACHE = (True, {
                "mode": "loader",
                "dll_path": str(c),
                "version": reg_ver or "WebView2",
                "arch": arch,
            })
            return _RUNTIME_CACHE

    _RUNTIME_CACHE = (False, {})
    return _RUNTIME_CACHE


_OAUTH_HINTS = (
    "accounts.google.com",
    "oauth",
    "passport.",
    "/login",
    "/signin",
    "open.weixin.qq.com",
    "api.weibo.com/oauth",
    "twitter.com/i/oauth",
    "x.com/i/oauth",
    "appleid.apple.com",
)


def _is_oauth_popup_url(url: str) -> bool:
    low = (url or "").lower()
    if not low or low.startswith("about:"):
        return True
    return any(h in low for h in _OAUTH_HINTS)


class WebView2View(QWidget):
    """原生 Microsoft Edge WebView2 视图组件，与 PlatformView 提供一致的接口与信号。"""

    urlChangedStr = Signal(str)
    loadStarted = Signal()
    loadProgress = Signal(int)
    loadFinished = Signal(bool)
    fullScreenChanged = Signal(bool)
    cookiesUpdated = Signal(object)  # set[str]
    zoomChanged = Signal(float)
    initFailed = Signal(str)

    def __init__(self, user_data_dir: Path, initial_url: str = "", parent=None):
        super().__init__(parent)
        self._user_data_dir = Path(user_data_dir)
        self._user_data_dir.mkdir(parents=True, exist_ok=True)
        self._pending_url = initial_url
        self._current_url = initial_url
        self._zoom = 1.0
        self._can_back = False
        self._can_forward = False
        self._is_ready = False
        self._is_closed = False
        self._is_fullscreen = False
        self._pending_js = []
        self._pending_cookies = []
        self._handlers = []  # 保持所有持久 COM 回调不被 GC 回收
        self._oneshot = set()  # 临时异步回调引用保活

        self._env = None
        self._ctrl = None
        self._wv = None
        self._wv2 = None
        self._cm = None
        self._browser_version = ""

        # 原生 HWND 容器配置
        self.setAttribute(Qt.WA_NativeWindow, True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("background:#110E13;")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self._placeholder = QLabel("正在启动 Edge WebView2 全编码内核...")
        self._placeholder.setAlignment(Qt.AlignCenter)
        self._placeholder.setStyleSheet("color:#8A7E8A;font-size:13px;background:transparent;")
        lay.addWidget(self._placeholder)

        # 延迟一个事件循环启动，确保 HWND 已完全创建
        QTimer.singleShot(20, self._init_webview2)

    # ------------------------------------------------------------ 初始化
    def _track_oneshot(self, handler: _COMHandler):
        self._oneshot.add(handler)
        return handler

    def _release_oneshot(self, handler: _COMHandler):
        self._oneshot.discard(handler)

    def _init_webview2(self):
        if self._is_closed:
            return
        ok, info = detect_webview2_runtime()
        if not ok:
            self._placeholder.setText("未检测到系统 Edge WebView2 运行时")
            self.initFailed.emit("WebView2 Runtime not found")
            return

        _ensure_ole_init()
        try:
            dll = ctypes.WinDLL(info["dll_path"])
        except Exception as e:
            self._placeholder.setText(f"加载 Edge WebView2 失败：{e}")
            self.initFailed.emit(str(e))
            return

        h_env = None

        def on_env(hr, env_ptr):
            self._release_oneshot(h_env)
            if self._is_closed:
                return
            if hr != 0 or not env_ptr:
                self._placeholder.setText(f"Edge WebView2 环境初始化失败 (0x{hr & 0xFFFFFFFF:08X})")
                self.initFailed.emit(f"Env init failed: 0x{hr & 0xFFFFFFFF:08X}")
                return
            _vcall(env_ptr, 1, c_ulong)()  # AddRef
            self._env = env_ptr

            try:
                ver_ptr = c_void_p()
                if _vcall(env_ptr, 5, HRESULT, POINTER(c_void_p))(byref(ver_ptr)) == 0:
                    self._browser_version = _read_and_free_wstr(ver_ptr.value)
            except Exception:
                pass

            self._create_controller()

        h_env = self._track_oneshot(_COMHandler([HRESULT, c_void_p], on_env))

        try:
            if info["mode"] == "direct":
                fn = dll.CreateWebViewEnvironmentWithOptionsInternal
                fn.argtypes = [c_bool, c_int, c_wchar_p, c_void_p, c_void_p]
                fn.restype = HRESULT
                hr = fn(True, 0, str(self._user_data_dir), None, h_env.ptr)
            else:
                fn = dll.CreateCoreWebView2EnvironmentWithOptions
                fn.argtypes = [c_wchar_p, c_wchar_p, c_void_p, c_void_p]
                fn.restype = HRESULT
                hr = fn(None, str(self._user_data_dir), None, h_env.ptr)
            if hr != 0:
                self._release_oneshot(h_env)
                self._placeholder.setText(f"启动 Edge WebView2 失败 (0x{hr & 0xFFFFFFFF:08X})")
                self.initFailed.emit(f"CreateEnvironment hr=0x{hr & 0xFFFFFFFF:08X}")
        except Exception as e:
            self._release_oneshot(h_env)
            self._placeholder.setText(f"启动 Edge WebView2 异常：{e}")
            self.initFailed.emit(str(e))

    def _create_controller(self):
        if self._is_closed or not self._env:
            return
        hwnd = int(self.winId())
        h_ctrl = None

        def on_ctrl(hr, ctrl_ptr):
            self._release_oneshot(h_ctrl)
            if self._is_closed:
                if ctrl_ptr:
                    try:
                        _vcall(ctrl_ptr, 24, HRESULT)()
                    except Exception:
                        pass
                return
            if hr != 0 or not ctrl_ptr:
                self._placeholder.setText(f"WebView2 控制器创建失败 (0x{hr & 0xFFFFFFFF:08X})")
                self.initFailed.emit(f"Controller failed: 0x{hr & 0xFFFFFFFF:08X}")
                return

            _vcall(ctrl_ptr, 1, c_ulong)()  # AddRef
            self._ctrl = ctrl_ptr

            wv_ptr = c_void_p()
            if _vcall(ctrl_ptr, 25, HRESULT, POINTER(c_void_p))(byref(wv_ptr)) != 0 or not wv_ptr.value:
                self.initFailed.emit("get_CoreWebView2 failed")
                return
            self._wv = wv_ptr.value

            # QueryInterface -> ICoreWebView2_2 -> CookieManager
            wv2_ptr = c_void_p()
            if _vcall(self._wv, 0, HRESULT, POINTER(GUID), POINTER(c_void_p))(
                byref(IID_ICoreWebView2_2), byref(wv2_ptr)
            ) == 0 and wv2_ptr.value:
                self._wv2 = wv2_ptr.value
                cm_ptr = c_void_p()
                if _vcall(self._wv2, 66, HRESULT, POINTER(c_void_p))(byref(cm_ptr)) == 0 and cm_ptr.value:
                    self._cm = cm_ptr.value

            self._bind_events()
            self._placeholder.hide()
            self._is_ready = True
            self._sync_bounds()
            self._set_visible(self.isVisible())

            if abs(self._zoom - 1.0) > 0.001:
                self.set_zoom(self._zoom)

            # 回放初始化前排队的 Cookie 导入与导航/JS 任务
            if self._pending_cookies:
                for items, dom in self._pending_cookies:
                    self.import_cookies(items, dom)
                self._pending_cookies.clear()

            if self._pending_url:
                u = self._pending_url
                self._pending_url = ""
                self.load_url(u)
                # 首次加载立即读取已有持久化 Cookie，更新登录绿点
                QTimer.singleShot(300, lambda _u=u: self.refresh_cookies(_u))

            if self._pending_js:
                queued = list(self._pending_js)
                self._pending_js.clear()
                for js, cb in queued:
                    self.run_js(js, cb)

        h_ctrl = self._track_oneshot(_COMHandler([HRESULT, c_void_p], on_ctrl))
        _vcall(self._env, 3, HRESULT, wintypes.HWND, c_void_p)(hwnd, h_ctrl.ptr)

    def _bind_events(self):
        wv = self._wv
        ctrl = self._ctrl
        tok = c_int64()

        def _add_wv_event(slot: int, cb):
            h = _COMHandler([c_void_p, c_void_p], cb)
            self._handlers.append(h)
            _vcall(wv, slot, HRESULT, c_void_p, POINTER(c_int64))(h.ptr, byref(tok))

        # 7: NavigationStarting
        def on_nav_start(_sender, _args):
            if self._is_closed:
                return
            self.loadStarted.emit()
            self.loadProgress.emit(18)

        # 9: ContentLoading
        def on_content_loading(_sender, _args):
            if self._is_closed:
                return
            self.loadProgress.emit(58)

        # 11: SourceChanged
        def on_source_changed(_sender, _args):
            if self._is_closed:
                return
            u = self._read_source()
            if u:
                self._current_url = u
                self.urlChangedStr.emit(u)
            self._refresh_history_flags()

        # 13: HistoryChanged
        def on_history_changed(_sender, _args):
            if self._is_closed:
                return
            self._refresh_history_flags()

        # 15: NavigationCompleted
        def on_nav_completed(_sender, _args):
            if self._is_closed:
                return
            u = self._read_source()
            if u:
                self._current_url = u
                self.urlChangedStr.emit(u)
            self._refresh_history_flags()
            self.loadProgress.emit(100)
            self.loadFinished.emit(True)
            if u and u.startswith("http"):
                self.refresh_cookies(u)

        # 44: NewWindowRequested
        def on_new_window(_sender, args_ptr):
            if self._is_closed or not args_ptr:
                return
            uri_ptr = c_void_p()
            if _vcall(args_ptr, 3, HRESULT, POINTER(c_void_p))(byref(uri_ptr)) == 0:
                uri = _read_and_free_wstr(uri_ptr.value)
            else:
                uri = ""
            # OAuth/登录弹窗放行给 WebView2 原生弹窗（自动共享同一 session 与 window.opener）；
            # 普通 target=_blank 链接直接在当前页打开，避免弹窗乱飞
            if uri and not _is_oauth_popup_url(uri):
                _vcall(args_ptr, 6, HRESULT, c_int)(1)  # put_Handled(TRUE)
                self.load_url(uri)

        # 52: ContainsFullScreenElementChanged
        def on_fullscreen_changed(_sender, _args):
            if self._is_closed:
                return
            fs = c_int(0)
            if _vcall(self._wv, 54, HRESULT, POINTER(c_int))(byref(fs)) == 0:
                is_fs = bool(fs.value)
                if is_fs != self._is_fullscreen:
                    self._is_fullscreen = is_fs
                    self.fullScreenChanged.emit(is_fs)

        _add_wv_event(7, on_nav_start)
        _add_wv_event(9, on_content_loading)
        _add_wv_event(11, on_source_changed)
        _add_wv_event(13, on_history_changed)
        _add_wv_event(15, on_nav_completed)
        _add_wv_event(44, on_new_window)
        _add_wv_event(52, on_fullscreen_changed)

        # Controller slot 9: add_ZoomFactorChanged
        def on_zoom_changed(_sender, _args):
            if self._is_closed or not self._ctrl:
                return
            zf = c_double(1.0)
            if _vcall(self._ctrl, 7, HRESULT, POINTER(c_double))(byref(zf)) == 0:
                self._zoom = round(float(zf.value), 2)
                self.zoomChanged.emit(self._zoom)

        h_zoom = _COMHandler([c_void_p, c_void_p], on_zoom_changed)
        self._handlers.append(h_zoom)
        _vcall(ctrl, 9, HRESULT, c_void_p, POINTER(c_int64))(h_zoom.ptr, byref(tok))

    # ------------------------------------------------------------ 内部同步辅助
    def _read_source(self) -> str:
        if not self._wv:
            return self._current_url
        src_ptr = c_void_p()
        if _vcall(self._wv, 4, HRESULT, POINTER(c_void_p))(byref(src_ptr)) == 0:
            return _read_and_free_wstr(src_ptr.value)
        return self._current_url

    def _refresh_history_flags(self):
        if not self._wv:
            return
        b = c_int(0)
        f = c_int(0)
        if _vcall(self._wv, 38, HRESULT, POINTER(c_int))(byref(b)) == 0:
            self._can_back = bool(b.value)
        if _vcall(self._wv, 39, HRESULT, POINTER(c_int))(byref(f)) == 0:
            self._can_forward = bool(f.value)

    def _sync_bounds(self):
        if not self._ctrl or self._is_closed:
            return
        try:
            rc = RECT()
            _user32.GetClientRect(int(self.winId()), byref(rc))
            if rc.right > 0 and rc.bottom > 0:
                _vcall(self._ctrl, 6, HRESULT, RECT)(rc)
        except Exception:
            pass

    def _set_visible(self, visible: bool):
        if not self._ctrl or self._is_closed:
            return
        try:
            _vcall(self._ctrl, 4, HRESULT, c_int)(1 if visible else 0)
        except Exception:
            pass

    # ------------------------------------------------------------ Qt 事件重写
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_bounds()

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_bounds()
        self._set_visible(True)
        # 延迟再对齐一次，避免首次切栈布局尚未完成导致尺寸偏差
        QTimer.singleShot(30, self._sync_bounds)

    def hideEvent(self, event):
        self._set_visible(False)
        super().hideEvent(event)

    def moveEvent(self, event):
        super().moveEvent(event)
        self.notify_parent_moved()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        if self._ctrl and not self._is_closed and self.isVisible():
            try:
                _vcall(self._ctrl, 12, HRESULT, c_int)(0)  # MoveFocus(PROGRAMMATIC)
            except Exception:
                pass

    def notify_parent_moved(self):
        if self._ctrl and not self._is_closed:
            try:
                _vcall(self._ctrl, 23, HRESULT)()  # NotifyParentWindowPositionChanged
            except Exception:
                pass

    # ------------------------------------------------------------ 统一对外接口
    def engine_name(self) -> str:
        return "webview2"

    def browser_version(self) -> str:
        return self._browser_version

    def load_url(self, url_str: str):
        if not url_str:
            return
        self._current_url = url_str
        if not self._is_ready or not self._wv:
            self._pending_url = url_str
            return
        _vcall(self._wv, 5, HRESULT, c_wchar_p)(url_str)

    def current_url_str(self) -> str:
        if self._is_ready and self._wv:
            u = self._read_source()
            if u and u != "about:blank":
                self._current_url = u
        return self._current_url

    def can_go_back(self) -> bool:
        return self._can_back

    def can_go_forward(self) -> bool:
        return self._can_forward

    def back(self):
        if self._is_ready and self._wv and self._can_back:
            _vcall(self._wv, 40, HRESULT)()

    def forward(self):
        if self._is_ready and self._wv and self._can_forward:
            _vcall(self._wv, 41, HRESULT)()

    def reload(self):
        if self._is_ready and self._wv:
            _vcall(self._wv, 31, HRESULT)()

    def stop(self):
        if self._is_ready and self._wv:
            _vcall(self._wv, 43, HRESULT)()

    def get_zoom(self) -> float:
        return self._zoom

    def set_zoom(self, factor: float):
        self._zoom = max(0.5, min(2.0, round(float(factor), 2)))
        if self._ctrl and not self._is_closed:
            _vcall(self._ctrl, 8, HRESULT, c_double)(self._zoom)

    def exit_fullscreen(self):
        if self._is_ready and self._wv:
            self.run_js("if (document.fullscreenElement) { document.exitFullscreen().catch(()=>{}); }")

    def run_js(self, script: str, callback=None):
        if not self._is_ready or not self._wv:
            self._pending_js.append((script, callback))
            return
        if callback is None:
            _vcall(self._wv, 29, HRESULT, c_wchar_p, c_void_p)(script, None)
            return

        h_js = None

        def on_done(hr, json_ptr):
            self._release_oneshot(h_js)
            if self._is_closed:
                return
            val = None
            if hr == 0 and json_ptr:
                try:
                    raw = ctypes.wstring_at(json_ptr)
                    val = json.loads(raw)
                except Exception:
                    val = None
            try:
                callback(val)
            except Exception:
                pass

        h_js = self._track_oneshot(_COMHandler([HRESULT, c_wchar_p], on_done))
        _vcall(self._wv, 29, HRESULT, c_wchar_p, c_void_p)(script, h_js.ptr)

    def refresh_cookies(self, url_hint: str = ""):
        if not self._cm or self._is_closed:
            return
        target = url_hint or self._current_url or ""
        if not target.startswith("http"):
            target = ""

        h_ck = None

        def on_got(hr, clist_ptr):
            self._release_oneshot(h_ck)
            if self._is_closed or hr != 0 or not clist_ptr:
                return
            names = set()
            try:
                cnt = c_uint(0)
                if _vcall(clist_ptr, 3, HRESULT, POINTER(c_uint))(byref(cnt)) == 0:
                    for i in range(cnt.value):
                        c_ptr = c_void_p()
                        if _vcall(clist_ptr, 4, HRESULT, c_uint, POINTER(c_void_p))(i, byref(c_ptr)) == 0 and c_ptr.value:
                            n_ptr = c_void_p()
                            if _vcall(c_ptr.value, 3, HRESULT, POINTER(c_void_p))(byref(n_ptr)) == 0:
                                nm = _read_and_free_wstr(n_ptr.value)
                                if nm:
                                    names.add(nm)
                            _com_release(c_ptr.value)
            except Exception:
                pass
            self.cookiesUpdated.emit(names)

        h_ck = self._track_oneshot(_COMHandler([HRESULT, c_void_p], on_got))
        _vcall(self._cm, 5, HRESULT, c_wchar_p, c_void_p)(target, h_ck.ptr)

    def import_cookies(self, items: list, default_domain: str) -> int:
        if not self._is_ready or not self._cm:
            self._pending_cookies.append((items, default_domain))
            return len(items)
        fallback_exp = float(time.time() + 180 * 86400)
        count = 0
        for item in items:
            name = item.get("name", "")
            val = item.get("value", "")
            if not name:
                continue
            dom = item.get("domain") or default_domain
            path = item.get("path") or "/"
            is_sec = bool(item.get("secure", True))
            if name.startswith("__Host-"):
                dom = dom.lstrip(".")
                path = "/"
                is_sec = True
            elif name.startswith("__Secure-"):
                is_sec = True
            ck_ptr = c_void_p()
            hr = _vcall(
                self._cm, 3, HRESULT, c_wchar_p, c_wchar_p, c_wchar_p, c_wchar_p, POINTER(c_void_p)
            )(name, val, dom, path, byref(ck_ptr))
            if hr == 0 and ck_ptr.value:
                try:
                    _vcall(ck_ptr.value, 15, HRESULT, c_int)(1 if is_sec else 0)
                    _vcall(ck_ptr.value, 11, HRESULT, c_int)(1 if item.get("httpOnly", False) else 0)
                    exp = item.get("expires")
                    _vcall(ck_ptr.value, 9, HRESULT, c_double)(
                        float(exp) if (exp and float(exp) > 0) else fallback_exp
                    )
                    if _vcall(self._cm, 6, HRESULT, c_void_p)(ck_ptr.value) == 0:
                        count += 1
                finally:
                    _com_release(ck_ptr.value)
        return count

    def clear_all_cookies(self):
        if self._cm and not self._is_closed:
            try:
                _vcall(self._cm, 10, HRESULT)()
            except Exception:
                pass

    def close_view(self):
        if self._is_closed:
            return
        self._is_closed = True
        if self._ctrl:
            try:
                _vcall(self._ctrl, 4, HRESULT, c_int)(0)  # put_IsVisible(FALSE)
                _vcall(self._ctrl, 24, HRESULT)()         # Close()
            except Exception:
                pass
        _com_release(self._cm)
        _com_release(self._wv2)
        _com_release(self._wv)
        _com_release(self._ctrl)
        _com_release(self._env)
        self._cm = self._wv2 = self._wv = self._ctrl = self._env = None
        self._handlers.clear()
        self._oneshot.clear()

    def closeEvent(self, event):
        self.close_view()
        super().closeEvent(event)
