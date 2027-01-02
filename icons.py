# -*- coding: utf-8 -*-
"""融媒台 · 品牌 Logo、平台矢量图标与 UI 图标库
全部采用纯 SVG 矢量绘制，任意 DPI 缩放均保持锐利清晰，并支持导出 PNG / 多尺寸 ICO。
"""
import struct
from pathlib import Path
from PySide6.QtCore import Qt, QByteArray, QBuffer, QIODevice, QRectF, QSize
from PySide6.QtGui import QIcon, QImage, QPixmap, QPainter, QColor, QLinearGradient, QFont, QPainterPath
from PySide6.QtSvg import QSvgRenderer

# ============================================================ 品牌主 Logo (128x128)
BRAND_LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#1E2949"/>
      <stop offset="52%" stop-color="#12182B"/>
      <stop offset="100%" stop-color="#0A0E19"/>
    </linearGradient>
    <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#60A5FA" stop-opacity="0.65"/>
      <stop offset="50%" stop-color="#22D3EE" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#F43F5E" stop-opacity="0.45"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="48%" r="44%">
      <stop offset="0%" stop-color="#3B82F6" stop-opacity="0.34"/>
      <stop offset="65%" stop-color="#06B6D4" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#06B6D4" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="arcBlue" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#60A5FA"/>
      <stop offset="100%" stop-color="#2563EB"/>
    </linearGradient>
    <linearGradient id="arcCyan" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#22D3EE"/>
      <stop offset="100%" stop-color="#0284C7"/>
    </linearGradient>
    <linearGradient id="arcRose" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FB7185"/>
      <stop offset="100%" stop-color="#E11D48"/>
    </linearGradient>
    <linearGradient id="core" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#DBEAFE"/>
    </linearGradient>
  </defs>

  <!-- 底座圆角方标 -->
  <rect x="6" y="6" width="116" height="116" rx="28" fill="url(#bg)"/>
  <rect x="7" y="7" width="114" height="114" rx="27" fill="none" stroke="url(#rim)" stroke-width="2"/>
  <circle cx="64" cy="62" r="52" fill="url(#glow)"/>

  <!-- 轨道细环 -->
  <circle cx="64" cy="64" r="37" fill="none" stroke="#93C5FD" stroke-opacity="0.14" stroke-width="1.6"/>

  <!-- 三路汇聚流光弧（代表多平台融媒汇聚） -->
  <!-- 左上 · 蓝流 -->
  <path d="M 33 52 C 33 34, 48 25, 64 27 C 54 34, 48 44, 50 56 Z" fill="url(#arcBlue)" opacity="0.95"/>
  <!-- 右上 · 青流 -->
  <path d="M 73 27 C 90 31, 99 46, 95 64 C 89 53, 81 46, 69 47 Z" fill="url(#arcCyan)" opacity="0.95"/>
  <!-- 下方 · 玫红流 -->
  <path d="M 92 75 C 86 92, 69 101, 51 96 C 63 90, 71 82, 72 69 Z" fill="url(#arcRose)" opacity="0.95"/>
  <!-- 左下衔接 · 靛青流 -->
  <path d="M 42 92 C 30 82, 26 67, 32 54 C 37 64, 45 71, 56 72 Z" fill="url(#arcBlue)" opacity="0.58"/>

  <!-- 三个外圈节点光点 -->
  <circle cx="34" cy="45" r="4.5" fill="#93C5FD"/>
  <circle cx="93" cy="46" r="4.5" fill="#67E8F9"/>
  <circle cx="65" cy="98" r="4.5" fill="#FDA4AF"/>

  <!-- 中心发布棱镜核心 -->
  <rect x="43" y="43" width="42" height="42" rx="13" fill="#0F172A" fill-opacity="0.88" stroke="#60A5FA" stroke-opacity="0.55" stroke-width="1.8"/>
  <!-- 中心播放/分发三角 -->
  <path d="M 58 54.5 L 74.5 64 L 58 73.5 Z" fill="url(#core)" stroke="url(#core)" stroke-width="2.2" stroke-linejoin="round"/>
</svg>"""


# ============================================================ 8 大平台专属图标 (32x32)
PLATFORM_SVGS = {
    "bilibili": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#2BC4F3"/>
          <stop offset="100%" stop-color="#0095D9"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <!-- 天线 -->
      <path d="M11.2 7.5 L14 10.6 M20.8 7.5 L18 10.6" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round"/>
      <!-- 小电视机框 -->
      <rect x="6.5" y="10.5" width="19" height="14" rx="3.8" fill="none" stroke="#FFFFFF" stroke-width="2.2"/>
      <!-- 眼睛 -->
      <path d="M11.4 16.4 L13.4 17.4 L11.4 18.4" fill="none" stroke="#FFFFFF" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M20.6 16.4 L18.6 17.4 L20.6 18.4" fill="none" stroke="#FFFFFF" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- 嘴巴 -->
      <path d="M14.2 20.6 Q16 21.8 17.8 20.6" fill="none" stroke="#FFFFFF" stroke-width="1.5" stroke-linecap="round"/>
    </svg>""",

    "xiaohongshu": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FF415B"/>
          <stop offset="100%" stop-color="#E31837"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <!-- 翻开的精致笔记书本 -->
      <path d="M8 10.5 C8 9.4 9 8.8 10.2 9.2 L15.5 11 L15.5 23.2 L9.8 21.4 C8.7 21 8 20.2 8 19.1 Z" fill="#FFFFFF" opacity="0.96"/>
      <path d="M24 10.5 C24 9.4 23 8.8 21.8 9.2 L16.5 11 L16.5 23.2 L22.2 21.4 C23.3 21 24 20.2 24 19.1 Z" fill="#FFFFFF" opacity="0.82"/>
      <!-- 右上角小星标 -->
      <path d="M22.2 6.8 L22.9 8.5 L24.6 9.2 L22.9 9.9 L22.2 11.6 L21.5 9.9 L19.8 9.2 L21.5 8.5 Z" fill="#FFE4E6"/>
    </svg>""",

    "douyin": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#222638"/>
          <stop offset="100%" stop-color="#10121B"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)" stroke="#333952" stroke-width="1"/>
      <!-- 青色偏移音符 -->
      <path d="M17.2 7.2 V19.6 A4.2 4.2 0 1 1 13.8 15.5 V18.3 A1.6 1.6 0 1 0 14.9 19.8 V7.2 H17.2 C17.7 9.6 19.5 11.2 22.1 11.5 V14.1 C20.1 14 18.4 13.3 17.2 12.1 Z" fill="#25F4EE" transform="translate(-1.1, -0.7)"/>
      <!-- 玫红偏移音符 -->
      <path d="M17.2 7.2 V19.6 A4.2 4.2 0 1 1 13.8 15.5 V18.3 A1.6 1.6 0 1 0 14.9 19.8 V7.2 H17.2 C17.7 9.6 19.5 11.2 22.1 11.5 V14.1 C20.1 14 18.4 13.3 17.2 12.1 Z" fill="#FE2C55" transform="translate(1.1, 0.7)"/>
      <!-- 纯白核心音符 -->
      <path d="M17.2 7.2 V19.6 A4.2 4.2 0 1 1 13.8 15.5 V18.3 A1.6 1.6 0 1 0 14.9 19.8 V7.2 H17.2 C17.7 9.6 19.5 11.2 22.1 11.5 V14.1 C20.1 14 18.4 13.3 17.2 12.1 Z" fill="#FFFFFF"/>
    </svg>""",

    "channels": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FFB247"/>
          <stop offset="100%" stop-color="#F07C10"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <!-- 视频号特征飘带回环 -->
      <path d="M10.5 11.2 C7.4 13.6 7.4 18.4 10.5 20.8 C13.2 22.9 16.5 20.6 18.2 17.4 C19.8 14.4 22 12.8 23.6 14.2 C25.2 15.6 24.8 19.2 22.3 20.6 C20.4 21.7 18.2 20.8 16.9 19.2" fill="none" stroke="#FFFFFF" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M10.5 11.2 C13.2 9.1 16.1 11.2 17.5 14" fill="none" stroke="#FFFFFF" stroke-width="2.7" stroke-linecap="round"/>
      <circle cx="12.6" cy="16" r="1.9" fill="#FFFFFF"/>
    </svg>""",

    "mp": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#1ED773"/>
          <stop offset="100%" stop-color="#07A952"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <!-- 主气泡 -->
      <ellipse cx="13.5" cy="14.2" rx="6.8" ry="5.6" fill="#FFFFFF"/>
      <path d="M9.6 18.4 L8.4 21.2 L11.8 19.5 Z" fill="#FFFFFF"/>
      <!-- 次气泡 -->
      <ellipse cx="19.6" cy="19" rx="5.4" ry="4.4" fill="#D1FAE5"/>
      <path d="M22.2 22.4 L23.8 24.4 L20.8 23.2 Z" fill="#D1FAE5"/>
      <!-- 气泡眼点 -->
      <circle cx="11.3" cy="13.8" r="1.05" fill="#07A952"/>
      <circle cx="15.7" cy="13.8" r="1.05" fill="#07A952"/>
      <circle cx="18" cy="18.8" r="0.85" fill="#07A952"/>
      <circle cx="21.2" cy="18.8" r="0.85" fill="#07A952"/>
    </svg>""",

    "weibo": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#F52E44"/>
          <stop offset="100%" stop-color="#C81026"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <!-- 信号波 -->
      <path d="M18.6 9.2 A5.5 5.5 0 0 1 23.6 14.2" fill="none" stroke="#FFD166" stroke-width="1.9" stroke-linecap="round"/>
      <path d="M18.8 6.4 A8.4 8.4 0 0 1 26.2 13.8" fill="none" stroke="#FFD166" stroke-width="1.9" stroke-linecap="round"/>
      <!-- 眼睛主体 -->
      <ellipse cx="14.8" cy="18.6" rx="7.8" ry="5.5" fill="#FFFFFF"/>
      <circle cx="14.2" cy="19.1" r="3.1" fill="#1F2430"/>
      <circle cx="13.1" cy="17.9" r="1.1" fill="#FFFFFF"/>
    </svg>""",

    "kuaishou": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FF6D1F"/>
          <stop offset="100%" stop-color="#E64100"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <!-- 双胶片轮 -->
      <circle cx="11.2" cy="11.4" r="3.1" fill="#FFFFFF"/>
      <circle cx="18.2" cy="11.4" r="3.1" fill="#FFFFFF"/>
      <circle cx="11.2" cy="11.4" r="1.1" fill="#E64100"/>
      <circle cx="18.2" cy="11.4" r="1.1" fill="#E64100"/>
      <!-- 机身 -->
      <rect x="7.8" y="15.2" width="12.2" height="8.6" rx="2.4" fill="#FFFFFF"/>
      <!-- 镜头 -->
      <path d="M20.6 17.6 L24.6 15.6 V23.4 L20.6 21.4 Z" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="1" stroke-linejoin="round"/>
    </svg>""",

    "zhihu": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#1E7FFF"/>
          <stop offset="100%" stop-color="#0052D9"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <!-- 几何化 “知” 字标 -->
      <path d="M10.4 9.2 L8.4 13.8 M9.7 12.2 H15.8 M8.2 16.5 H16.2 M12.8 12.4 C12.8 17.8 11.4 20.9 8.4 23.2 M13 18.6 L16.1 22.1" fill="none" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="18.4" y="11.4" width="5.4" height="10.2" rx="1.4" fill="none" stroke="#FFFFFF" stroke-width="2.1"/>
    </svg>""",

    "youtube": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FF2E2E"/>
          <stop offset="100%" stop-color="#CC0000"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <rect x="5.5" y="9.2" width="21" height="13.6" rx="4.2" fill="#FFFFFF"/>
      <path d="M13.8 12.8 L20.2 16 L13.8 19.2 Z" fill="#E00000"/>
    </svg>""",

    "x": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#202534"/>
          <stop offset="100%" stop-color="#0B0D14"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)" stroke="#384158" stroke-width="1"/>
      <path d="M9 8.5 H12.8 L16.6 14 L21.2 8.5 H23.5 L17.6 15.4 L23.8 23.5 H20 L15.8 17.6 L10.8 23.5 H8.5 L14.8 16.2 Z" fill="#FFFFFF"/>
    </svg>""",

    "tiktok": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#141C2B"/>
          <stop offset="100%" stop-color="#090D16"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)" stroke="#25F4EE" stroke-opacity="0.55" stroke-width="1.2"/>
      <path d="M17.2 7.2 V19.6 A4.2 4.2 0 1 1 13.8 15.5 V18.3 A1.6 1.6 0 1 0 14.9 19.8 V7.2 H17.2 C17.7 9.6 19.5 11.2 22.1 11.5 V14.1 C20.1 14 18.4 13.3 17.2 12.1 Z" fill="#25F4EE" transform="translate(-1.2, -0.7)"/>
      <path d="M17.2 7.2 V19.6 A4.2 4.2 0 1 1 13.8 15.5 V18.3 A1.6 1.6 0 1 0 14.9 19.8 V7.2 H17.2 C17.7 9.6 19.5 11.2 22.1 11.5 V14.1 C20.1 14 18.4 13.3 17.2 12.1 Z" fill="#FE2C55" transform="translate(1.2, 0.7)"/>
      <path d="M17.2 7.2 V19.6 A4.2 4.2 0 1 1 13.8 15.5 V18.3 A1.6 1.6 0 1 0 14.9 19.8 V7.2 H17.2 C17.7 9.6 19.5 11.2 22.1 11.5 V14.1 C20.1 14 18.4 13.3 17.2 12.1 Z" fill="#FFFFFF"/>
      <circle cx="25.5" cy="6.5" r="2.6" fill="#25F4EE"/>
    </svg>""",

    "instagram": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <defs>
        <linearGradient id="g" x1="0" y1="1" x2="1" y2="0">
          <stop offset="0%" stop-color="#FEDA75"/>
          <stop offset="28%" stop-color="#FA7E1E"/>
          <stop offset="56%" stop-color="#D62976"/>
          <stop offset="82%" stop-color="#962FBF"/>
          <stop offset="100%" stop-color="#4F5BD5"/>
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#g)"/>
      <rect x="7.5" y="7.5" width="17" height="17" rx="4.8" fill="none" stroke="#FFFFFF" stroke-width="2.1"/>
      <circle cx="16" cy="16" r="4.1" fill="none" stroke="#FFFFFF" stroke-width="2.1"/>
      <circle cx="20.7" cy="11.3" r="1.25" fill="#FFFFFF"/>
    </svg>""",
}


# ============================================================ UI 线性图标 (24x24)
UI_SVGS = {
    "back": '<path d="M15 18l-6-6 6-6"/>',
    "forward": '<path d="M9 18l6-6-6-6"/>',
    "reload": '<path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/>',
    "stop": '<path d="M18 6L6 18M6 6l12 12"/>',
    "home": '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.8V20a1 1 0 0 0 1 1h4.5v-6h3v6H18a1 1 0 0 0 1-1V9.8"/>',
    "publish": '<path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/>',
    "external": '<path d="M14 4h6v6"/><path d="M10 14L20 4"/><path d="M20 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h5"/>',
    "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    "trash": '<path d="M3 6h18"/><path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>',
    "sidebar_collapse": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/><path d="M15 10l-2 2 2 2"/>',
    "sidebar_expand": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/><path d="M13 10l2 2-2 2"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
    "copy": '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "more": '<circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none"/><circle cx="6" cy="12" r="1.4" fill="currentColor" stroke="none"/><circle cx="18" cy="12" r="1.4" fill="currentColor" stroke="none"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 16l4-5 4 3 5-7"/>',
    "bulb": '<path d="M9 18h6"/><path d="M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/>',
    "sync": '<path d="M21 12a9 9 0 0 0-15.5-6.36L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 15.5 6.36L21 16"/><path d="M16 16h5v5"/>',
    "sparkles": '<path d="M12 3l1.8 4.8L19 9.5l-5.2 1.7L12 16l-1.8-4.8L5 9.5l5.2-1.7z"/><path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9z"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none"/>',
    "arrow_right": '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/>',
    "flame": '<path d="M12 2c.5 3.5-2 5.5-2 8.5a4 4 0 0 0 8 0c0-2.5-1.5-4.5-2.5-6-.5 1.8-1.5 2.5-2.5 2.5 1-2 .5-4-1-5z"/><path d="M8.5 13.5A5.5 5.5 0 1 0 18 14"/>',
    "key": '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M11 12l9-9"/><path d="M16 7l3 3"/><path d="M18.5 4.5l2.5 2.5"/>',
    "pin": '<path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 1 1 0 0 0 1-1V4a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v1a1 1 0 0 0 1 1 1 1 0 0 1 1 1z"/>',
    "sliders": '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
    "eye_off": '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/>',
}

_CUSTOM_PLATFORM_META = {}


def register_custom_platforms(platforms: list):
    """登记自定义平台的名称与品牌色，供全应用 platform_pixmap() 自动渲染矢量首字图标。"""
    _CUSTOM_PLATFORM_META.clear()
    for p in platforms:
        pid = p.get("id", "")
        if pid and pid not in PLATFORM_SVGS:
            _CUSTOM_PLATFORM_META[pid] = {
                "name": p.get("name", pid),
                "color": p.get("color", "#FF6B35"),
            }


def custom_platform_pixmap(name: str, color: str = "#FF6B35", size: int = 26, dpr: float = 2.0) -> QPixmap:
    """为用户自定义平台（如搜狐号/头条号/Reddit 等）动态渲染高分圆角渐变首字徽标。"""
    px_size = max(1, int(round(size * dpr)))
    pm = QPixmap(px_size, px_size)
    pm.fill(Qt.transparent)

    base = QColor(color) if QColor(color).isValid() else QColor("#FF6B35")
    c_light = base.lighter(118)
    c_dark = base.darker(122)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)

    margin = px_size * (1.0 / 32.0)
    rect = QRectF(margin, margin, px_size - 2 * margin, px_size - 2 * margin)
    radius = px_size * (8.0 / 32.0)

    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0.0, c_light)
    grad.setColorAt(1.0, c_dark)
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    p.fillPath(path, grad)

    # 柔和顶部高光边
    p.setPen(QColor(255, 255, 255, 48))
    p.drawPath(path)

    # 居中首字（中文取首字，英文取首字母大写）
    ch = (name or "?").strip()[:1].upper() or "?"
    font = QFont("Microsoft YaHei UI")
    font.setBold(True)
    font.setPixelSize(max(10, int(round(px_size * (0.50 if ord(ch) > 127 else 0.56)))))
    p.setFont(font)
    p.setPen(QColor("#FFFFFF"))
    p.drawText(rect, Qt.AlignCenter, ch)
    p.end()

    pm.setDevicePixelRatio(dpr)
    return pm


def render_svg_pixmap(svg_str: str, size: int, dpr: float = 2.0) -> QPixmap:
    """将 SVG 字符串高质量渲染为支持高分屏的 QPixmap。"""
    px_size = max(1, int(round(size * dpr)))
    pm = QPixmap(px_size, px_size)
    pm.fill(Qt.transparent)
    renderer = QSvgRenderer(QByteArray(svg_str.encode("utf-8")))
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
    renderer.render(painter, QRectF(0, 0, px_size, px_size))
    painter.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def brand_pixmap(size: int = 38) -> QPixmap:
    return render_svg_pixmap(BRAND_LOGO_SVG, size, dpr=2.0)


def brand_icon() -> QIcon:
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(render_svg_pixmap(BRAND_LOGO_SVG, sz, dpr=1.0))
    return icon


def platform_pixmap(pid: str, size: int = 26) -> QPixmap:
    svg = PLATFORM_SVGS.get(pid)
    if svg:
        return render_svg_pixmap(svg, size, dpr=2.0)
    meta = _CUSTOM_PLATFORM_META.get(pid)
    if meta:
        return custom_platform_pixmap(meta["name"], meta["color"], size=size, dpr=2.0)
    return render_svg_pixmap(BRAND_LOGO_SVG, size, dpr=2.0)


def ui_icon(name: str, color: str = "#CBD5E1", size: int = 16, stroke_width: float = 1.9) -> QIcon:
    body = UI_SVGS.get(name, "")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    ).replace("currentColor", color)
    icon = QIcon()
    icon.addPixmap(render_svg_pixmap(svg, size, dpr=2.0))
    return icon


def _render_svg_image(svg_str: str, size: int) -> QImage:
    """将 SVG 精确渲染为非预乘 ARGB32 QImage（确保透明边缘干净无黑边）。"""
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    renderer = QSvgRenderer(QByteArray(svg_str.encode("utf-8")))
    painter = QPainter(img)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return img


def _build_windows_ico_bytes(svg_str: str) -> bytes:
    """生成 100% 符合 Windows Explorer / Shell32 规范的多尺寸 ICO：
    - 16 / 24 / 32 / 48 / 64 / 128px：标准 32-bit BGRA BMP-DIB（含 XOR 与 AND 掩码，planes=1）
    - 256px：高分 PNG 帧（planes=1, bpp=32）
    """
    sizes = [16, 24, 32, 48, 64, 128, 256]
    entries = []

    for s in sizes:
        img = _render_svg_image(svg_str, s)
        if s >= 256:
            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            img.save(buf, "PNG")
            blob = bytes(buf.data())
            buf.close()
        else:
            # 构造 32-bit BGRA bottom-up DIB + 1-bit AND mask
            and_row_stride = ((s + 31) // 32) * 4
            xor_rows = bytearray()
            and_rows = bytearray()
            for y in range(s - 1, -1, -1):
                and_row = bytearray(and_row_stride)
                for x in range(s):
                    px = img.pixel(x, y)
                    a = (px >> 24) & 0xFF
                    r = (px >> 16) & 0xFF
                    g = (px >> 8) & 0xFF
                    b = px & 0xFF
                    xor_rows.extend((b, g, r, a))
                    if a == 0:
                        and_row[x >> 3] |= (0x80 >> (x & 7))
                and_rows.extend(and_row)

            dib_hdr = struct.pack(
                "<IiiHHIIiiII",
                40,                          # biSize
                s,                           # biWidth
                s * 2,                       # biHeight (XOR + AND)
                1,                           # biPlanes
                32,                          # biBitCount
                0,                           # biCompression (BI_RGB)
                len(xor_rows) + len(and_rows),
                0, 0, 0, 0,
            )
            blob = dib_hdr + bytes(xor_rows) + bytes(and_rows)

        entries.append((s, blob))

    header = struct.pack("<HHH", 0, 1, len(entries))
    offset = 6 + 16 * len(entries)
    dir_bytes = bytearray()
    data_bytes = bytearray()
    for s, blob in entries:
        w = 0 if s >= 256 else s
        h = 0 if s >= 256 else s
        dir_bytes.extend(struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(blob), offset))
        data_bytes.extend(blob)
        offset += len(blob)

    return header + bytes(dir_bytes) + bytes(data_bytes)


def export_brand_assets(assets_dir: Path) -> Path:
    """导出 logo.svg、logo.png (512px) 与标准 Windows 多尺寸 ICO。"""
    assets_dir.mkdir(parents=True, exist_ok=True)
    svg_path = assets_dir / "logo.svg"
    png_path = assets_dir / "logo.png"
    ico_path = assets_dir / "rongmeitai.ico"
    legacy_ico = assets_dir / "app.ico"

    svg_path.write_text(BRAND_LOGO_SVG, encoding="utf-8")

    # 导出 512px 高清 PNG
    pm512 = render_svg_pixmap(BRAND_LOGO_SVG, 512, dpr=1.0)
    pm512.save(str(png_path), "PNG")

    ico_bytes = _build_windows_ico_bytes(BRAND_LOGO_SVG)
    ico_path.write_bytes(ico_bytes)
    legacy_ico.write_bytes(ico_bytes)
    # 同步一份到纯英文路径，避免 Windows 快捷方式对中文图标路径解析异常
    try:
        local_app = Path.home() / "AppData" / "Local" / "RongMeiTai"
        local_app.mkdir(parents=True, exist_ok=True)
        (local_app / "rongmeitai.ico").write_bytes(ico_bytes)
    except Exception:
        pass
    return ico_path
