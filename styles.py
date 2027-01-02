# -*- coding: utf-8 -*-
"""融媒台 · 创意设计主题系统（4 套去 AI 味精选配色 + 细腻渐变规范）
默认主题：落日暗房（Sunset Studio）— 暖炭黑 × 焦糖橘玫渐变 × 暖米白字
支持一键实时热切换：落日暗房 / 霓虹胶片 / 抹茶宣纸(浅色) / 工业橘钛
"""

ACCOUNT_COLORS = [
    ("#FF6B35", "落日橘"),
    ("#10B981", "松针绿"),
    ("#F59E0B", "琥珀金"),
    ("#F72585", "霓虹玫"),
    ("#A855F7", "紫罗兰"),
    ("#06B6D4", "冰川青"),
]

THEMES = {
    "sunset": {
        "id": "sunset",
        "name": "落日暗房",
        "en": "Sunset Studio",
        "is_dark": True,
        "swatch": ("#FF6B35", "#F72585"),
        # Surfaces
        "win_bg": "#110E13",
        "side_bg_top": "#1D151D",
        "side_bg_mid": "#151118",
        "side_bg_bot": "#120F16",
        "topbar_bg_l": "#19141C",
        "topbar_bg_r": "#151119",
        "card_bg": "#1B1620",
        "card_bg_alt": "#151119",
        "row_bg": "#15111A",
        "row_hover": "#231B29",
        "hover_bg": "#241D2A",
        "selected_bg_l": "#32202B",
        "selected_bg_r": "#1F1826",
        "pill_bar_bg": "#120E15",
        "input_bg": "#130F17",
        "footer_bg": "#16121A",
        "banner_bg_l": "#2A1824",
        "banner_bg_r": "#1B1624",
        # Borders
        "border": "#2C2332",
        "border_strong": "#423349",
        "border_active": "#FF6B35",
        # Text
        "text": "#F6EFE9",
        "text_bright": "#FFFBF7",
        "text_sub": "#A899A5",
        "text_muted": "#726470",
        # Gradients & Accents
        "cta_l": "#FF6B35",
        "cta_r": "#F72585",
        "cta_hover_l": "#FF814E",
        "cta_hover_r": "#FF4298",
        "accent": "#FF7A45",
        "accent_soft": "rgba(255, 107, 53, 0.16)",
        "accent_border": "rgba(255, 107, 53, 0.42)",
        "badge_bg": "rgba(245, 183, 89, 0.16)",
        "badge_fg": "#F5B759",
        "badge_bd": "rgba(245, 183, 89, 0.36)",
        "overview_l": "#331C28",
        "overview_r": "#1D1628",
        "kpi_accents": ("#FF6B35", "#F72585", "#F5B759", "#38BDF8"),
        "overseas_bg": "rgba(245, 183, 89, 0.16)",
        "overseas_fg": "#F5B759",
        "logged_bg": "rgba(52, 211, 153, 0.14)",
        "logged_fg": "#34D399",
        "logged_bd": "rgba(52, 211, 153, 0.34)",
        "danger_bg": "rgba(244, 63, 94, 0.12)",
        "danger_fg": "#FDA4AF",
        "danger_bd": "rgba(244, 63, 94, 0.30)",
    },
    "cyber_mist": {
        "id": "cyber_mist",
        "name": "霓虹胶片",
        "en": "Tokyo Cyber-Mist",
        "is_dark": True,
        "swatch": ("#9B5DE5", "#00F5D4"),
        "win_bg": "#0D0B16",
        "side_bg_top": "#19132E",
        "side_bg_mid": "#120F21",
        "side_bg_bot": "#0E1520",
        "topbar_bg_l": "#151126",
        "topbar_bg_r": "#111622",
        "card_bg": "#161327",
        "card_bg_alt": "#110F1E",
        "row_bg": "#121020",
        "row_hover": "#1E1936",
        "hover_bg": "#1F1A36",
        "selected_bg_l": "#2B1E47",
        "selected_bg_r": "#152130",
        "pill_bar_bg": "#0E0C18",
        "input_bg": "#0E0C1A",
        "footer_bg": "#131122",
        "banner_bg_l": "#23173D",
        "banner_bg_r": "#11242B",
        "border": "#262040",
        "border_strong": "#3B3160",
        "border_active": "#00F5D4",
        "text": "#EDE9FE",
        "text_bright": "#FFFFFF",
        "text_sub": "#9C92BD",
        "text_muted": "#675F86",
        "cta_l": "#9B5DE5",
        "cta_r": "#F15BB5",
        "cta_hover_l": "#AD75EE",
        "cta_hover_r": "#F777C4",
        "accent": "#00F5D4",
        "accent_soft": "rgba(0, 245, 212, 0.14)",
        "accent_border": "rgba(0, 245, 212, 0.38)",
        "badge_bg": "rgba(0, 245, 212, 0.14)",
        "badge_fg": "#00F5D4",
        "badge_bd": "rgba(0, 245, 212, 0.35)",
        "overview_l": "#2B1B4A",
        "overview_r": "#112A32",
        "kpi_accents": ("#00F5D4", "#F15BB5", "#9B5DE5", "#FEE440"),
        "overseas_bg": "rgba(0, 245, 212, 0.15)",
        "overseas_fg": "#00F5D4",
        "logged_bg": "rgba(0, 245, 212, 0.14)",
        "logged_fg": "#00F5D4",
        "logged_bd": "rgba(0, 245, 212, 0.32)",
        "danger_bg": "rgba(241, 91, 181, 0.14)",
        "danger_fg": "#F9A8D4",
        "danger_bd": "rgba(241, 91, 181, 0.32)",
    },
    "matcha": {
        "id": "matcha",
        "name": "抹茶宣纸",
        "en": "Editorial Matcha",
        "is_dark": False,
        "swatch": ("#2D7A5E", "#E85D2A"),
        "win_bg": "#F3EFE6",
        "side_bg_top": "#EAE4D7",
        "side_bg_mid": "#EFEAE0",
        "side_bg_bot": "#E8E2D4",
        "topbar_bg_l": "#F7F4EC",
        "topbar_bg_r": "#F1ECE2",
        "card_bg": "#FCFBF7",
        "card_bg_alt": "#F5F1E8",
        "row_bg": "#F7F4EC",
        "row_hover": "#ECE6D9",
        "hover_bg": "#E5DEC9",
        "selected_bg_l": "#DCECE4",
        "selected_bg_r": "#F2EDE1",
        "pill_bar_bg": "#EAE4D8",
        "input_bg": "#FFFFFF",
        "footer_bg": "#ECE6DA",
        "banner_bg_l": "#E4EFE9",
        "banner_bg_r": "#F6E9E0",
        "border": "#DDD5C5",
        "border_strong": "#C8BEA9",
        "border_active": "#246B52",
        "text": "#23211C",
        "text_bright": "#141310",
        "text_sub": "#665F52",
        "text_muted": "#8F8778",
        "cta_l": "#236B52",
        "cta_r": "#348C6A",
        "cta_hover_l": "#2B7E61",
        "cta_hover_r": "#3FA17B",
        "accent": "#E85D2A",
        "accent_soft": "rgba(35, 107, 82, 0.12)",
        "accent_border": "rgba(35, 107, 82, 0.38)",
        "badge_bg": "rgba(232, 93, 42, 0.13)",
        "badge_fg": "#C94718",
        "badge_bd": "rgba(232, 93, 42, 0.34)",
        "overview_l": "#D8EAE1",
        "overview_r": "#F4E7DA",
        "kpi_accents": ("#236B52", "#E85D2A", "#C58B1B", "#2B6CB0"),
        "overseas_bg": "rgba(232, 93, 42, 0.13)",
        "overseas_fg": "#C94718",
        "logged_bg": "rgba(35, 107, 82, 0.14)",
        "logged_fg": "#1B5E46",
        "logged_bd": "rgba(35, 107, 82, 0.35)",
        "danger_bg": "rgba(220, 38, 38, 0.10)",
        "danger_fg": "#B91C1C",
        "danger_bd": "rgba(220, 38, 38, 0.28)",
    },
    "titanium_orange": {
        "id": "titanium_orange",
        "name": "工业橘钛",
        "en": "Dieter Industrial",
        "is_dark": True,
        "swatch": ("#FF4F00", "#A1A1AA"),
        "win_bg": "#121315",
        "side_bg_top": "#1C1D20",
        "side_bg_mid": "#17181B",
        "side_bg_bot": "#141518",
        "topbar_bg_l": "#1B1C1F",
        "topbar_bg_r": "#16171A",
        "card_bg": "#1B1C20",
        "card_bg_alt": "#151619",
        "row_bg": "#15161A",
        "row_hover": "#222429",
        "hover_bg": "#24262C",
        "selected_bg_l": "#2F221C",
        "selected_bg_r": "#1C1D21",
        "pill_bar_bg": "#111215",
        "input_bg": "#111215",
        "footer_bg": "#16171A",
        "banner_bg_l": "#2A1B14",
        "banner_bg_r": "#1C1D20",
        "border": "#2A2C32",
        "border_strong": "#3F424A",
        "border_active": "#FF4F00",
        "text": "#E7E7EA",
        "text_bright": "#FFFFFF",
        "text_sub": "#95979F",
        "text_muted": "#676972",
        "cta_l": "#FF4F00",
        "cta_r": "#FF841F",
        "cta_hover_l": "#FF641E",
        "cta_hover_r": "#FF9840",
        "accent": "#FF5C14",
        "accent_soft": "rgba(255, 79, 0, 0.16)",
        "accent_border": "rgba(255, 79, 0, 0.42)",
        "badge_bg": "rgba(255, 79, 0, 0.16)",
        "badge_fg": "#FF7838",
        "badge_bd": "rgba(255, 79, 0, 0.36)",
        "overview_l": "#2E1E16",
        "overview_r": "#1D1E22",
        "kpi_accents": ("#FF4F00", "#2EE6A6", "#FACC15", "#A1A1AA"),
        "overseas_bg": "rgba(46, 230, 166, 0.15)",
        "overseas_fg": "#2EE6A6",
        "logged_bg": "rgba(46, 230, 166, 0.14)",
        "logged_fg": "#2EE6A6",
        "logged_bd": "rgba(46, 230, 166, 0.32)",
        "danger_bg": "rgba(239, 68, 68, 0.14)",
        "danger_fg": "#FCA5A5",
        "danger_bd": "rgba(239, 68, 68, 0.30)",
    },
}

THEME_ORDER = ["sunset", "cyber_mist", "matcha", "titanium_orange"]
DEFAULT_THEME = "sunset"


def get_theme(theme_id: str) -> dict:
    return THEMES.get(theme_id, THEMES[DEFAULT_THEME])


def build_qss(theme_id: str = DEFAULT_THEME) -> str:
    t = get_theme(theme_id)
    return f"""
/* ==================== 全局基调 ({t['name']}) ==================== */
QMainWindow {{
    background: {t['win_bg']};
}}
QWidget {{
    color: {t['text']};
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 13px;
}}
QToolTip {{
    background: {t['card_bg']};
    color: {t['text_bright']};
    border: 1px solid {t['border_strong']};
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 12px;
}}

/* ==================== 左侧栏（氛围渐变） ==================== */
#sidebar {{
    background: qlineargradient(x1:0, y1:0, x2:0.35, y2:1,
        stop:0 {t['side_bg_top']}, stop:0.45 {t['side_bg_mid']}, stop:1 {t['side_bg_bot']});
    border-right: 1px solid {t['border']};
}}
#brandCard {{
    background: transparent;
}}
#brandName {{
    font-size: 18px;
    font-weight: 800;
    color: {t['text_bright']};
    letter-spacing: 0.8px;
}}
#brandBadge {{
    background: {t['badge_bg']};
    color: {t['badge_fg']};
    border: 1px solid {t['badge_bd']};
    border-radius: 5px;
    padding: 1px 6px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.8px;
}}
#brandSub {{
    font-size: 11px;
    color: {t['text_muted']};
}}
#collapseBtn {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 4px;
}}
#collapseBtn:hover {{
    background: {t['hover_bg']};
    border-color: {t['border_strong']};
}}

/* 侧栏分组标题 */
#sectionLabel {{
    color: {t['text_muted']};
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
}}
#sectionCount {{
    background: {t['pill_bar_bg']};
    color: {t['text_sub']};
    border: 1px solid {t['border']};
    border-radius: 9px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 600;
}}

/* 侧栏账号矩阵面板 */
#accountPanel {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['card_bg']}, stop:1 {t['card_bg_alt']});
    border: 1px solid {t['border']};
    border-radius: 13px;
}}
#accountMiniAdd {{
    background: {t['accent_soft']};
    color: {t['accent']};
    border: 1px solid {t['accent_border']};
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}}
#accountMiniAdd:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['cta_l']}, stop:1 {t['cta_r']});
    border-color: transparent;
    color: #FFFFFF;
}}
QPushButton#sideAccBtn {{
    background: transparent;
    color: {t['text_sub']};
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 5px 8px;
    text-align: left;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#sideAccBtn:hover {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
}}
QPushButton#sideAccBtn[active="true"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['selected_bg_l']}, stop:1 {t['selected_bg_r']});
    color: {t['text_bright']};
    border: 1px solid {t['border_strong']};
    font-weight: 600;
}}

/* 数据汇总与选题特色入口卡 */
QPushButton#navOverviewBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['card_bg']}, stop:1 {t['card_bg_alt']});
    color: {t['text']};
    border: 1px solid {t['border']};
    border-radius: 11px;
    padding: 8px 12px;
    text-align: left;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton#navOverviewBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['overview_l']}, stop:1 {t['overview_r']});
    border-color: {t['border_strong']};
    color: {t['text_bright']};
}}
QPushButton#navOverviewBtn[active="true"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['overview_l']}, stop:1 {t['overview_r']});
    color: {t['text_bright']};
    border: 1px solid {t['border_active']};
}}

QPushButton#regionTab {{
    background: transparent;
    color: {t['text_muted']};
    border: none;
    border-radius: 7px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}}
QPushButton#regionTab:hover {{
    color: {t['text']};
    background: {t['hover_bg']};
}}
QPushButton#regionTab[active="true"] {{
    background: {t['selected_bg_l']};
    color: {t['text_bright']};
}}

/* 侧栏平台列表 */
QListWidget#platformList {{
    background: transparent;
    border: none;
    outline: none;
}}
QListWidget#platformList::item {{
    border-radius: 10px;
    margin: 2px 0px;
    padding: 0px;
    border: 1px solid transparent;
}}
QListWidget#platformList::item:hover {{
    background: {t['hover_bg']};
}}
QListWidget#platformList::item:selected {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['selected_bg_l']}, stop:1 {t['selected_bg_r']});
    border: 1px solid {t['border_strong']};
}}

/* 侧栏底部主题与隐私栏 */
QPushButton#platAddBtn {{
    background: transparent;
    color: {t['text_sub']};
    border: 1px dashed {t['border_strong']};
    border-radius: 8px;
    padding: 5px 8px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#platAddBtn:hover {{
    background: {t['accent_soft']};
    color: {t['text_bright']};
    border-color: {t['accent']};
}}
QPushButton#platMgrBtn {{
    background: transparent;
    color: {t['text_muted']};
    border: 1px solid {t['border']};
    border-radius: 8px;
    padding: 5px 8px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#platMgrBtn:hover {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
    border-color: {t['border_strong']};
}}
QPushButton#presetChip {{
    background: {t['pill_bar_bg']};
    color: {t['text']};
    border: 1px solid {t['border']};
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#presetChip:hover {{
    background: {t['selected_bg_l']};
    border-color: {t['accent']};
    color: {t['text_bright']};
}}
#sidebarFooter {{
    background: {t['footer_bg']};
    border: 1px solid {t['border']};
    border-radius: 11px;
}}
#sidebarFooterText {{
    color: {t['text_muted']};
    font-size: 11px;
}}

/* ==================== 顶部工作栏 ==================== */
#topbar {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['topbar_bg_l']}, stop:1 {t['topbar_bg_r']});
    border-bottom: 1px solid {t['border']};
}}
#vDivider {{
    background: {t['border_strong']};
}}
#curPlatformName {{
    font-size: 16px;
    font-weight: 800;
    color: {t['text_bright']};
}}
#loginBadge {{
    border-radius: 12px;
    padding: 0px 10px;
    font-size: 11px;
    font-weight: 600;
}}
#loginBadge[logged="true"] {{
    background: {t['logged_bg']};
    color: {t['logged_fg']};
    border: 1px solid {t['logged_bd']};
}}
#loginBadge[logged="false"] {{
    background: {t['pill_bar_bg']};
    color: {t['text_muted']};
    border: 1px solid {t['border']};
}}

/* 顶部账号快切胶囊条 */
#accountPillBar {{
    background: {t['pill_bar_bg']};
    border: 1px solid {t['border']};
    border-radius: 10px;
}}
QPushButton#accPill {{
    background: transparent;
    color: {t['text_sub']};
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#accPill:hover {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
}}
QPushButton#accPill[active="true"] {{
    background: {t['selected_bg_l']};
    color: {t['text_bright']};
    border: 1px solid {t['border_active']};
    font-weight: 600;
}}
QPushButton#accAddPill {{
    background: transparent;
    color: {t['accent']};
    border: 1px dashed {t['accent_border']};
    border-radius: 7px;
    padding: 4px 9px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#accAddPill:hover {{
    background: {t['accent_soft']};
    border-color: {t['accent']};
}}

/* 顶部按钮家族 */
QPushButton#navIconBtn {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 5px;
}}
QPushButton#navIconBtn:hover {{
    background: {t['hover_bg']};
    border-color: {t['border_strong']};
}}
QPushButton#navIconBtn:disabled {{
    opacity: 0.35;
}}

/* 次级工具按钮：低干扰幽灵态，突出主按钮与当前标题 */
QPushButton#toolBtn {{
    background: transparent;
    color: {t['text_sub']};
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#toolBtn:hover {{
    background: {t['hover_bg']};
    border-color: {t['border']};
    color: {t['text_bright']};
}}

/* 主行动按钮：创意双色渐变 CTA（视觉第一焦点） */
QPushButton#publishBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['cta_l']}, stop:1 {t['cta_r']});
    color: #FFFFFF;
    border: none;
    border-radius: 9px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#publishBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['cta_hover_l']}, stop:1 {t['cta_hover_r']});
}}

QPushButton#dangerBtn {{
    background: transparent;
    color: {t['danger_fg']};
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 6px 9px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#dangerBtn:hover {{
    background: {t['danger_bg']};
    border-color: {t['danger_bd']};
}}

/* 极细渐变加载进度条与海外提示条 */
QProgressBar#loadBar {{
    background: {t['win_bg']};
    border: none;
}}
QProgressBar#loadBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['cta_l']}, stop:1 {t['cta_r']});
}}
#overseasBanner {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['banner_bg_l']}, stop:1 {t['banner_bg_r']});
    border-bottom: 1px solid {t['border_strong']};
}}
#overseasBannerText {{
    color: {t['text']};
    font-size: 12px;
}}

/* ==================== 底部状态栏 ==================== */
#statusbar {{
    background: {t['footer_bg']};
    border-top: 1px solid {t['border']};
}}
QPushButton#urlCopyBtn {{
    background: transparent;
    color: {t['text_sub']};
    border: none;
    border-radius: 5px;
    padding: 2px 6px;
    text-align: left;
    font-size: 11px;
}}
QPushButton#urlCopyBtn:hover {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
}}
#statusMeta {{
    color: {t['text_muted']};
    font-size: 11px;
}}
QPushButton#zoomBtn {{
    background: transparent;
    color: {t['text_muted']};
    border: none;
    border-radius: 4px;
    padding: 1px 6px;
    font-size: 11px;
}}
QPushButton#zoomBtn:hover {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
}}
QPushButton#engineBtn {{
    background: {t['logged_bg']};
    color: {t['logged_fg']};
    border: 1px solid {t['logged_bd']};
    border-radius: 5px;
    padding: 1px 8px;
    font-size: 11px;
    font-weight: 600;
}}
QPushButton#engineBtn:hover {{
    border-color: {t['accent']};
    color: {t['text_bright']};
}}
QPushButton#engineBtn[engine="qtwebengine"] {{
    background: {t['badge_bg']};
    color: {t['badge_fg']};
    border: 1px solid {t['badge_bd']};
}}

/* ==================== 弹窗、输入与菜单 ==================== */
QMenu {{
    background: {t['card_bg']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: 10px;
    padding: 5px;
}}
QMenu::item {{
    padding: 7px 16px 7px 12px;
    border-radius: 6px;
    font-size: 12px;
}}
QMenu::item:selected {{
    background: {t['selected_bg_l']};
    color: {t['text_bright']};
}}
QMenu::item:disabled {{
    color: {t['text_muted']};
}}
QMenu::separator {{
    height: 1px;
    background: {t['border']};
    margin: 4px 8px;
}}

QDialog {{
    background: {t['card_bg']};
    color: {t['text']};
}}
QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background: {t['input_bg']};
    color: {t['text_bright']};
    border: 1px solid {t['border_strong']};
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 13px;
    selection-background-color: {t['cta_l']};
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {t['border_active']};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background: {t['card_bg']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    selection-background-color: {t['cta_l']};
    selection-color: #FFFFFF;
}}
QCheckBox {{
    color: {t['text']};
    font-size: 12px;
    spacing: 6px;
}}
QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border-radius: 4px;
    border: 1px solid {t['border_strong']};
    background: {t['input_bg']};
}}
QCheckBox::indicator:checked {{
    background: {t['cta_l']};
    border-color: {t['cta_l']};
}}
QMessageBox {{
    background: {t['card_bg']};
}}
QMessageBox QLabel {{
    color: {t['text']};
}}
QMessageBox QPushButton {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
    border: 1px solid {t['border_strong']};
    border-radius: 7px;
    padding: 6px 16px;
    min-width: 68px;
}}

/* ==================== 数据汇总与选题工作台 ==================== */
QStackedWidget#mainStack {{
    background: {t['win_bg']};
}}
QScrollArea#dashScroll, QWidget#ovBody, QWidget#topicsWrap, QWidget#topicsInner {{
    background: {t['win_bg']};
    border: none;
}}
#dashHeader {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['topbar_bg_l']}, stop:1 {t['topbar_bg_r']});
    border-bottom: 1px solid {t['border']};
}}
QPushButton#dashTabBtn {{
    background: transparent;
    color: {t['text_sub']};
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 7px 14px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton#dashTabBtn:hover {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
}}
QPushButton#dashTabBtn[active="true"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['overview_l']}, stop:1 {t['overview_r']});
    color: {t['text_bright']};
    border: 1px solid {t['border_active']};
}}
#dashSectionTitle {{
    color: {t['text_bright']};
    font-size: 14px;
    font-weight: 700;
}}
#kpiHeroCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['overview_l']}, stop:0.55 {t['card_bg']}, stop:1 {t['overview_r']});
    border: 1px solid {t['border_strong']};
    border-radius: 16px;
}}
#kpiCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['card_bg']}, stop:1 {t['card_bg_alt']});
    border: 1px solid {t['border']};
    border-radius: 14px;
}}
#viralHeroRow {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['overview_l']}, stop:1 {t['card_bg_alt']});
    border: 1px solid {t['border_active']};
    border-radius: 12px;
}}
QPushButton#quickPlatChip {{
    background: {t['row_bg']};
    color: {t['text_sub']};
    border: 1px solid {t['border']};
    border-radius: 9px;
    padding: 6px 10px;
    text-align: left;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#quickPlatChip:hover {{
    background: {t['hover_bg']};
    border-color: {t['border_strong']};
    color: {t['text_bright']};
}}
#dashCard {{
    background: {t['card_bg']};
    border: 1px solid {t['border']};
    border-radius: 14px;
}}
#dashCardTitle {{
    color: {t['text_bright']};
    font-size: 14px;
    font-weight: 700;
}}
#dashRow {{
    background: {t['row_bg']};
    border: 1px solid {t['border']};
    border-radius: 10px;
}}
#dashRow:hover {{
    border-color: {t['border_strong']};
    background: {t['row_hover']};
}}
#topicCard {{
    background: qlineargradient(x1:0, y1:0, x2:0.5, y2:1,
        stop:0 {t['card_bg']}, stop:1 {t['card_bg_alt']});
    border: 1px solid {t['border']};
    border-radius: 14px;
}}
#topicCard:hover {{
    border-color: {t['border_active']};
}}
QPushButton#filterChip {{
    background: {t['card_bg']};
    color: {t['text_sub']};
    border: 1px solid {t['border']};
    border-radius: 8px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#filterChip:hover {{
    background: {t['hover_bg']};
    color: {t['text_bright']};
}}
QPushButton#filterChip[active="true"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {t['overview_l']}, stop:1 {t['overview_r']});
    color: {t['text_bright']};
    border: 1px solid {t['border_active']};
}}
QPushButton#miniLinkBtn {{
    background: {t['hover_bg']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 600;
}}
QPushButton#miniLinkBtn:hover {{
    border-color: {t['border_active']};
    color: {t['text_bright']};
}}
QPushButton#miniPrimaryBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {t['cta_l']}, stop:1 {t['cta_r']});
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}}
QPushButton#miniPrimaryBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {t['cta_hover_l']}, stop:1 {t['cta_hover_r']});
}}
QPushButton#miniDangerBtn {{
    background: transparent;
    color: {t['text_muted']};
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 11px;
}}
QPushButton#miniDangerBtn:hover {{
    background: {t['danger_bg']};
    color: {t['danger_fg']};
}}

/* 精致细滚动条 */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 2px 0;
}}
QScrollBar::handle:vertical {{
    background: {t['border_strong']};
    border-radius: 3px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {t['accent']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 5px;
    margin: 0 2px;
}}
QScrollBar::handle:horizontal {{
    background: {t['border_strong']};
    border-radius: 2px;
    min-width: 24px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}
"""


# 兼容旧引用
MAIN_QSS = build_qss(DEFAULT_THEME)
