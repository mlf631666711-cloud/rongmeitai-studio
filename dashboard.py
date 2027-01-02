# -*- coding: utf-8 -*-
"""融媒台 · 总体数据汇总、自动流量诊断与选题参考中心"""
import json
import re
import statistics
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QTimer, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QStackedWidget, QDialog, QLineEdit, QTextEdit,
    QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QMessageBox, QApplication,
    QSizePolicy
)

import icons
from styles import get_theme, DEFAULT_THEME

# ------------------------------------------------------------ 默认起步选题灵感
DEFAULT_TOPICS = [
    {
        "id": "t_blind_pk",
        "title": "不看名字你分得清吗？同一个苹果风产品大片，把 4 个顶级 AI 拉出来盲测 PK！",
        "tag": "盲测PK · 拉新破圈",
        "tag_color": "#3B82F6",
        "status": "idea",
        "platforms": ["bilibili", "douyin", "youtube"],
        "hook_3s": "第 1 秒四宫格同屏放 4 个最炸成品高光，大字打屏：「猜中哪个是 DeepSeek 算你赢！」",
        "comment_cta": "弹幕扣 1/2/3/4 投票押注，评论区置顶公布谜底与各模型优劣结论",
        "notes": "复用 1,442 播放同题 PK 公式，匿名盲测天然拉爆弹幕和评论率。",
        "created_at": "2026-12-26",
    },
    {
        "id": "t_apple_opensource",
        "title": "用 AI 10 分钟复刻万元级 Apple 发布会产品片？我翻车 3 次后把成功提示词开源了",
        "tag": "高收藏 · 开源交付",
        "tag_color": "#10B981",
        "status": "idea",
        "platforms": ["bilibili", "xiaohongshu", "youtube"],
        "hook_3s": "前 2 秒先亮最终商业级成片，第 3 秒切翻车画面形成强反差",
        "comment_cta": "置顶评论自取开源提示词，顺带投票下期复刻哪家大厂广告风格",
        "notes": "把「大测特测」升级为「万元商单挑战 + 翻车反差 + 开源模板」，保住 5%+ 收藏率同时扩播放。",
        "created_at": "2026-12-26",
    },
    {
        "id": "t_web_motion_tool",
        "title": "别再死磕 AE 了！我用 AI 搓了个网页产品动效工作台，一键导出 60fps 无缝转场宣传片",
        "tag": "硬核工具 · 精准涨粉",
        "tag_color": "#8B5CF6",
        "status": "idea",
        "platforms": ["bilibili", "douyin", "x", "youtube"],
        "hook_3s": "第 1 秒展示 60fps 霓虹卡片/无缝转场成片，第 3 秒揭示是一段网页代码一键渲染",
        "comment_cta": "评论区留言你最想做的动效类型，下期直接做进模板库",
        "notes": "直接盘活现有网页展示动画 / 无缝转场工程，同时适配 X 与 YouTube 英文配字幕同步出海。",
        "created_at": "2026-12-26",
    },
    {
        "id": "t_mg_debate",
        "title": "AI 做产品广告已经卷成这样，初级 MG / 剪辑师真要失业了？（实测 8 套风格成本公开）",
        "tag": "行业争议 · 冲评论池",
        "tag_color": "#F59E0B",
        "status": "idea",
        "platforms": ["bilibili", "zhihu", "x"],
        "hook_3s": "左屏标价 ¥5000 外包耗时 3 天，右屏标价 AI 20 分钟出片，直接对比质感细节",
        "comment_cta": "你觉得甲方能分出来吗？评论区说说设计师该怎么转型",
        "notes": "二次盘活《八大产品宣传风格 Demo》高收藏素材，用行业真账本撬动高评论率。",
        "created_at": "2026-12-26",
    },
    {
        "id": "t_rmt_studio",
        "title": "自媒体多账号防串号神器！我用 AI 搓了个本地「融媒台」：12 大国内外平台秒切不扫码",
        "tag": "效率神器 · 创作者圈",
        "tag_color": "#06B6D4",
        "status": "idea",
        "platforms": ["bilibili", "xiaohongshu", "youtube", "x"],
        "hook_3s": "开场展示开满 10 个浏览器标签反复扫码的崩溃画面，3 秒切入深色融媒台丝滑秒切",
        "comment_cta": "评论区说说你最常发哪几个平台，需要加上哪个新平台或功能？",
        "notes": "直接实机录屏展示融媒台 Studio（多账号 + 国内外平台 + 数据汇总），自带高收藏工具属性。",
        "created_at": "2026-12-26",
    },
    {
        "id": "t_yt_bilingual",
        "title": "I Tested 4 AI Models to Recreate an Apple Product Ad (Blind Test + Prompts)",
        "tag": "海外同步 · YouTube / X",
        "tag_color": "#EF4444",
        "status": "idea",
        "platforms": ["youtube", "x", "tiktok", "instagram"],
        "hook_3s": "0-3s fast-cut 4-way split screen of product animations with clean English captions",
        "comment_cta": "Comment A/B/C/D before the reveal — prompts linked in pinned comment",
        "notes": "产品动效与视觉对比属于天然跨语言内容，一套画面配英文字幕即可一鱼多吃冲 YouTube / X 海外流量。",
        "created_at": "2026-12-26",
    },
]

# B站同源实时数据抓取脚本（在已登录的 member.bilibili.com 视图内执行）
BILI_SYNC_JS = r"""
(() => {
  window.__rmt_sync_res = null;
  Promise.all([
    fetch('https://member.bilibili.com/x/web/index/stat', { credentials: 'include' }).then(r => r.json()).catch(() => null),
    fetch('https://member.bilibili.com/x/web/archives?status=pubed&pn=1&ps=10', { credentials: 'include' }).then(r => r.json()).catch(() => null),
  ]).then(([statRes, archRes]) => {
    const out = { ok: false, platform: 'bilibili' };
    if (statRes && statRes.code === 0 && statRes.data) {
      const d = statRes.data;
      out.ok = true;
      out.views = Number(d.total_click || 0);
      out.views_delta = Number(d.incr_click || 0);
      out.fans = Number(d.total_fans || 0);
      out.fans_delta = Number(d.incr_fans || 0);
      out.likes = Number(d.total_like || 0);
      out.coins = Number(d.total_coin || 0);
      out.favs = Number(d.total_fav || 0);
      out.comments = Number(d.total_reply || 0);
      out.shares = Number(d.total_share || 0);
      out.danmaku = Number(d.total_dm || 0);
    }
    if (archRes && archRes.code === 0 && archRes.data && Array.isArray(archRes.data.arc_audits)) {
      out.ok = true;
      out.videos = archRes.data.arc_audits.slice(0, 10).map(item => {
        const a = item.Archive || {};
        const s = item.stat || {};
        let pub = '';
        if (a.ptime) {
          const dt = new Date(a.ptime * 1000);
          const pad = n => String(n).padStart(2, '0');
          pub = `${dt.getFullYear()}-${pad(dt.getMonth()+1)}-${pad(dt.getDate())} ${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
        }
        return {
          title: a.title || '',
          views: Number(s.view || 0),
          likes: Number(s.like || 0),
          coins: Number(s.coin || 0),
          favs: Number(s.favorite || 0),
          comments: Number(s.reply || 0),
          danmaku: Number(s.danmaku || 0),
          shares: Number(s.share || 0),
          pub_time: pub,
        };
      });
    }
    // 顺带同步 B站创作中心首页最新稿件诊断指标（封标点击率 / 3秒跳出率 / 互动率）
    try {
      const lines = ((document.body && document.body.innerText) || '').split(/\r?\n/).map(s => s.trim()).filter(Boolean);
      for (let i = 0; i < lines.length - 1; i++) {
        if (lines[i] === '3秒跳出率') {
          const m = lines[i + 1].match(/([\d.]+)\s*%/);
          if (m) out.bounce_3s = parseFloat(m[1]);
        } else if (lines[i] === '封标点击率' && lines[i + 1].length <= 24) {
          out.ctr_rank = lines[i + 1];
        } else if (lines[i] === '互动率') {
          const m = lines[i + 1].match(/([\d.]+)\s*%/);
          if (m) out.interact_rate = parseFloat(m[1]);
        }
      }
    } catch (_) {}
    window.__rmt_sync_res = JSON.stringify(out);
  }).catch(e => {
    window.__rmt_sync_res = JSON.stringify({ ok: false, error: String(e) });
  });
})();
"""

# 通用安全 DOM 卡片级指标读取内核（杜绝跨标签误抓小红书号/抖音号/UID/手机号/日期）
_SAFE_DOM_SCRAPER_BODY = r"""
  const ID_CTX_RE = /小红书账号|小红书号|RED\s*ID|抖音号|微信号|快手号|账号\s*ID|用户\s*ID|UID|\bID\s*[:：]|手机号|绑定手机|身份证|订单号|备案号|ICP/i;
  const parseMetricToken = (raw) => {
    if (!raw) return null;
    const s = String(raw).replace(/\u00a0/g, ' ').trim();
    if (!s || s.length > 20) return null;
    if (/[%:：\/年年月日号]|^\d{4}-\d{2}/.test(s)) return null;
    if (/\d-\d/.test(s)) return null;
    const m = s.match(/^(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*([亿万wWkKmM]?)$/);
    if (!m) return null;
    const numPart = m[1];
    const unit = (m[2] || '').toLowerCase();
    // 关键防护：纯 8 位及以上无逗号无单位整数（如 2712187931 小红书账号 / UID / 手机号 / 时间戳）一律判为 ID 丢弃
    if (!unit && !numPart.includes(',') && !numPart.includes('.') && numPart.length >= 8) {
      return null;
    }
    let mul = 1;
    if (unit === '亿') mul = 100000000;
    else if (unit === '万' || unit === 'w') mul = 10000;
    else if (unit === 'k') mul = 1000;
    else if (unit === 'm') mul = 1000000;
    const val = Math.round(parseFloat(numPart.replace(/,/g, '')) * mul);
    if (!Number.isFinite(val) || val < 0 || val > 500000000) return null;
    return val;
  };

  const cleanLabel = (s) => String(s || '')
    .replace(/\u00a0/g, ' ')
    .replace(/[（(][^）)]{1,12}[）)]/g, '')
    .replace(/[:：\s]+$/g, '')
    .trim();

  const extractDomCards = (labelSpecs) => {
    const out = {};
    const prio = {};
    const setVal = (key, val, p) => {
      if (val === null || val === undefined) return;
      if (prio[key] === undefined || p < prio[key]) {
        out[key] = val;
        prio[key] = p;
      }
    };
    const nodes = Array.from(document.querySelectorAll('div,span,p,li,dt,dd,strong,b,h1,h2,h3,h4,a'));
    for (const el of nodes) {
      if (el.children && el.children.length > 2) continue;
      const raw = (el.innerText || el.textContent || '').trim();
      if (!raw || raw.length > 28 || ID_CTX_RE.test(raw)) continue;
      const norm = cleanLabel(raw);

      for (const [key, res] of Object.entries(labelSpecs)) {
        // 1) 同节点内「标签 + 数字」或「数字 + 标签」（仅允许空白或冒号分隔，绝不跨无关中文）
        for (let rIdx = 0; rIdx < res.length; rIdx++) {
          if (prio[key] !== undefined && prio[key] <= rIdx) break;
          const re = res[rIdx];
          const inlineAfter = new RegExp('^(?:' + re.source + ')[\\s:：]{1,4}([\\d.,]+\\s*[亿万wWkKmM]?)$', 'i');
          const inlineBefore = new RegExp('^([\\d.,]+\\s*[亿万wWkKmM]?)[\\s:：]{1,4}(?:' + re.source + ')$', 'i');
          let m = norm.match(inlineAfter) || norm.match(inlineBefore);
          if (m && m[1]) {
            const v = parseMetricToken(m[1]);
            if (v !== null) { setVal(key, v, rIdx); break; }
          }
          // 2) 节点本身就是纯标签，在同卡片（最多向上 2 层、卡片文本 <= 72 字且无 ID 语境）中找最近纯数字兄弟/子节点
          const exactRe = new RegExp('^(?:' + re.source + ')$', 'i');
          if (exactRe.test(norm)) {
            let box = el.parentElement;
            for (let depth = 0; depth < 2 && box; depth++, box = box.parentElement) {
              const boxTxt = (box.innerText || '').trim();
              if (!boxTxt || boxTxt.length > 72 || ID_CTX_RE.test(boxTxt)) continue;
              const cands = [];
              const leaves = box.querySelectorAll('div,span,p,strong,b,h1,h2,h3,h4,dd,dt,em');
              for (const lf of leaves) {
                if (lf === el || lf.contains(el) || el.contains(lf)) continue;
                if (lf.children && lf.children.length > 1) continue;
                const lt = (lf.innerText || lf.textContent || '').trim();
                if (!lt || ID_CTX_RE.test(lt)) continue;
                const v = parseMetricToken(lt);
                if (v !== null) cands.push(v);
              }
              if (cands.length === 1) {
                setVal(key, cands[0], rIdx);
                break;
              } else if (cands.length > 1 && depth === 0) {
                setVal(key, cands[0], rIdx);
                break;
              }
            }
          }
        }
      }
    }

    // 3) 安全逐行兜底（严格剔除 ID 行，仅允许空白/冒号/单次换行分隔，绝不跨任意文字）
    const rawLines = ((document.body && document.body.innerText) || '')
      .split(/\r?\n/)
      .map(s => s.trim())
      .filter(s => s && !ID_CTX_RE.test(s));
    for (const [key, res] of Object.entries(labelSpecs)) {
      if (out[key] !== undefined && out[key] > 0) continue;
      for (let rIdx = 0; rIdx < res.length; rIdx++) {
        if (prio[key] !== undefined && prio[key] <= rIdx) break;
        const re = res[rIdx];
        const exactRe = new RegExp('^(?:' + re.source + ')$', 'i');
        const afterRe = new RegExp('^(?:' + re.source + ')[\\s:：]{1,4}([\\d.,]+\\s*[亿万wWkKmM]?)$', 'i');
        const beforeRe = new RegExp('^([\\d.,]+\\s*[亿万wWkKmM]?)[\\s:：]{1,4}(?:' + re.source + ')$', 'i');
        for (let i = 0; i < rawLines.length; i++) {
          const line = cleanLabel(rawLines[i]);
          const ma = line.match(afterRe) || line.match(beforeRe);
          if (ma && ma[1]) {
            const v = parseMetricToken(ma[1]);
            if (v !== null) { setVal(key, v, rIdx); break; }
          }
          if (exactRe.test(line)) {
            const nextV = (i + 1 < rawLines.length) ? parseMetricToken(rawLines[i + 1]) : null;
            const prevV = (i > 0) ? parseMetricToken(rawLines[i - 1]) : null;
            const picked = (nextV !== null) ? nextV : prevV;
            if (picked !== null) { setVal(key, picked, rIdx); break; }
          }
        }
      }
    }
    return out;
  };
"""

# 小红书创作者平台专用实时抓取（同源官方 API + 智能等待 SPA 水合后读取观看/曝光）
XHS_SYNC_JS = (
    "(() => {\n  window.__rmt_sync_res = null;\n"
    + _SAFE_DOM_SCRAPER_BODY
    + r"""
  const safeNum = (v) => {
    const n = Number(v);
    return (Number.isFinite(n) && n >= 0 && n <= 500000000) ? Math.round(n) : 0;
  };
  const readDom = () => extractDomCards({
    fans: [/粉丝数?/, /总粉丝/, /粉丝总量/],
    views: [/总观看/, /观看数/, /笔记观看/, /总阅读/, /阅读数/, /总曝光/, /曝光数/, /笔记曝光/, /播放量/],
    likes: [/获赞与收藏/, /获赞数?/, /总获赞/],
    comments: [/评论数?/, /总评论/],
  });
  const waitDomViews = (maxMs, cb) => {
    const t0 = Date.now();
    const tick = () => {
      const d = readDom();
      if (safeNum(d.views) > 0 || (Date.now() - t0) >= maxMs) { cb(d); return; }
      setTimeout(tick, 450);
    };
    tick();
  };

  fetch('/api/galaxy/creator/home/personal_info', { credentials: 'include' })
    .then(r => r.ok ? r.json() : null)
    .catch(() => null)
    .then((infoRes) => {
      waitDomViews(3000, (dom) => {
        let fans = safeNum(dom.fans);
        let views = safeNum(dom.views);
        let likes = safeNum(dom.likes);
        let favs = 0;
        let comments = safeNum(dom.comments);

        const d1 = infoRes && (infoRes.data || infoRes);
        let apiAuthoritative = false;
        if (d1 && typeof d1 === 'object' && (d1.fans_count != null || d1.faved_count != null || d1.liked_count != null)) {
          apiAuthoritative = true;
          if (d1.fans_count != null) fans = safeNum(d1.fans_count);
          else if (d1.fans != null) fans = safeNum(d1.fans);
          // 小红书官方 personal_info 返回的 faved_count 即主页「获赞与收藏」总计
          if (d1.faved_count != null && d1.liked_count != null) {
            likes = safeNum(d1.liked_count);
            favs = safeNum(d1.faved_count);
          } else if (d1.faved_count != null) {
            likes = safeNum(d1.faved_count);
            favs = 0;
          } else if (d1.interaction_count != null) {
            likes = safeNum(d1.interaction_count);
          } else if (d1.liked_count != null) {
            likes = safeNum(d1.liked_count);
          }
        }
        const ok = (fans > 0 || views > 0 || likes > 0 || favs > 0 || comments > 0 || apiAuthoritative);
        window.__rmt_sync_res = JSON.stringify({
          ok, api: apiAuthoritative, platform: 'xiaohongshu',
          views, fans, likes, favs, comments,
        });
      });
    });
})();
"""
)

# 抖音创作者中心专用实时抓取（同源官方 API 读取精确粉丝/总获赞 + 智能等待 SPA 水合读取播放量）
DOUYIN_SYNC_JS = (
    "(() => {\n  window.__rmt_sync_res = null;\n"
    + _SAFE_DOM_SCRAPER_BODY
    + r"""
  const safeNum = (v) => {
    const n = Number(v);
    return (Number.isFinite(n) && n >= 0 && n <= 500000000) ? Math.round(n) : 0;
  };
  const readDom = () => extractDomCards({
    fans: [/粉丝指数/, /粉丝数?/, /总粉丝/, /粉丝总量/],
    views: [/作品播放量?/, /总播放量?/, /视频播放量?/, /播放量/, /播放数/, /近7日播放/, /近7天播放/],
    likes: [/获赞数?/, /作品获赞/, /总获赞/],
    comments: [/作品评论/, /评论量/, /评论数/],
    shares: [/作品分享/, /分享量/, /分享数/],
  });
  const waitDomViews = (maxMs, cb) => {
    const t0 = Date.now();
    const tick = () => {
      const d = readDom();
      const bodyTxt = (document.body && document.body.innerText) || '';
      const stillLoading = bodyTxt.includes('加载中，请稍候');
      if ((!stillLoading && safeNum(d.views) > 0) || (Date.now() - t0) >= maxMs) { cb(d); return; }
      setTimeout(tick, 500);
    };
    tick();
  };

  fetch('/web/api/media/user/info/', { credentials: 'include' })
    .then(r => r.ok ? r.json() : null)
    .catch(() => null)
    .then((uRes) => {
      waitDomViews(3500, (dom) => {
        let fans = safeNum(dom.fans);
        let views = safeNum(dom.views);
        let likes = safeNum(dom.likes);
        let comments = safeNum(dom.comments);
        let shares = safeNum(dom.shares);

        const u = uRes && (uRes.user || (uRes.data && uRes.data.user) || uRes.data);
        let apiAuthoritative = false;
        if (u && typeof u === 'object' && (u.follower_count != null || u.total_favorited != null)) {
          apiAuthoritative = true;
          if (u.follower_count != null) fans = safeNum(u.follower_count);
          else if (u.mplatform_followers_count != null) fans = safeNum(u.mplatform_followers_count);
          if (u.total_favorited != null) likes = safeNum(u.total_favorited);
        }
        const ok = (fans > 0 || views > 0 || likes > 0 || comments > 0 || shares > 0 || apiAuthoritative);
        window.__rmt_sync_res = JSON.stringify({
          ok, api: apiAuthoritative, platform: 'douyin',
          views, fans, likes, favs: 0, comments, shares,
        });
      });
    });
})();
"""
)

# 快手创作者平台专用实时抓取（官方同源 POST 接口：精确读取粉丝数 + 作品播放/点赞/评论/收藏与稿件明细）
KUAISHOU_SYNC_JS = r"""
(() => {
  window.__rmt_sync_res = null;
  const safeNum = (v) => {
    const n = Number(v);
    return (Number.isFinite(n) && n >= 0 && n <= 500000000) ? Math.round(n) : 0;
  };
  const postJson = (u, body) => fetch(u, {
    method: 'POST', credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  }).then(r => r.ok ? r.json() : null).catch(() => null);

  Promise.all([
    postJson('/rest/cp/creator/pc/home/userInfo', {}),
    postJson('/rest/cp/creator/analysis/pc/home/photo/list', { count: 50 }),
    postJson('/rest/cp/works/v2/video/pc/home/photo/list', { count: 50 }),
  ]).then(([uRes, pAna, pWork]) => {
    let fans = 0, views = 0, likes = 0, comments = 0, favs = 0;
    let apiOk = false;
    const cu = uRes && uRes.data && uRes.data.coreUserInfo;
    if (cu && cu.fansNum != null) {
      fans = safeNum(cu.fansNum);
      apiOk = true;
    }
    const items = (pAna && pAna.data && pAna.data.photoList && Array.isArray(pAna.data.photoList.photoItems))
      ? pAna.data.photoList.photoItems
      : ((pWork && pWork.data && Array.isArray(pWork.data.list)) ? pWork.data.list : []);
    const videos = [];
    if (items.length > 0) {
      apiOk = true;
      for (const it of items) {
        const pv = safeNum(it.playCount);
        const lk = safeNum(it.likeCount);
        const cm = safeNum(it.commentCount);
        const cl = safeNum(it.collectCount);
        views += pv;
        likes += lk;
        comments += cm;
        favs += cl;
        const ts = Number(it.publishTime || it.uploadTime || 0);
        let pub = '';
        if (ts > 0) {
          const dt = new Date(ts > 1e12 ? ts : ts * 1000);
          const pad = n => String(n).padStart(2, '0');
          pub = `${dt.getFullYear()}-${pad(dt.getMonth()+1)}-${pad(dt.getDate())} ${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
        }
        videos.push({
          title: String(it.title || '').split('\n')[0].trim().slice(0, 60),
          views: pv, likes: lk, favs: cl, comments: cm, danmaku: 0, shares: 0, pub_time: pub,
        });
      }
    }
    const ok = apiOk || fans > 0 || views > 0 || likes > 0;
    window.__rmt_sync_res = JSON.stringify({
      ok, api: apiOk, platform: 'kuaishou',
      views, fans, likes, favs, comments, shares: 0,
      videos: videos.slice(0, 10),
    });
  }).catch(() => {
    window.__rmt_sync_res = JSON.stringify({ ok: false, platform: 'kuaishou' });
  });
})();
"""

# 通用页面指标读取脚本（适配 YouTube Studio / X / TikTok / 公众号 / 微博 / 快手 / 知乎 / 自定义平台）
GENERIC_DOM_SYNC_JS = (
    "(() => {\n  window.__rmt_sync_res = null;\n"
    + _SAFE_DOM_SCRAPER_BODY
    + r"""
  const dom = extractDomCards({
    fans: [/当前订阅人数/, /订阅者/, /Current subscribers/, /Subscribers/, /Followers/, /粉丝数?/, /总粉丝/, /粉丝总量/, /总用户数/],
    views: [/总播放量?/, /播放量/, /观看次数/, /Views/, /Impressions/, /视频播放/, /阅读量/, /总阅读/, /阅读数/, /总曝光/, /曝光量/],
    likes: [/获赞与收藏/, /获赞数?/, /点赞量/, /点赞数?/, /Likes/],
    favs: [/收藏数?/, /总收藏/],
    comments: [/评论数?/, /Comments/],
  });
  const fans = Number(dom.fans || 0);
  const views = Number(dom.views || 0);
  const likes = Number(dom.likes || 0);
  const favs = Number(dom.favs || 0);
  const comments = Number(dom.comments || 0);
  const ok = (fans > 0 || views > 0 || likes > 0 || favs > 0 || comments > 0);
  window.__rmt_sync_res = JSON.stringify({ ok, views, fans, likes, favs, comments });
})();
"""
)


# 微信视频号助手专用实时抓取（穿透 Wujie 微前端 Shadow DOM + 同源 iframe，读取关注者/昨日新增播放/最近视频全量指标）
CHANNELS_SYNC_JS = (
    "(() => {\n  window.__rmt_sync_res = null;\n"
    + _SAFE_DOM_SCRAPER_BODY
    + r"""
  const collectDeepLines = (root, acc=[]) => {
    if (!root) return acc;
    try {
      if (root === document.body && root.innerText) {
        for (const l of root.innerText.split(/\r?\n/)) {
          const t = l.trim();
          if (t) acc.push(t);
        }
      } else if (root.nodeType === 11 || root !== document.body) {
        // ShadowRoot 或同源 iframe body：跳过 style/script 标签
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
          acceptNode: (n) => {
            const p = n.parentElement;
            if (p && (p.tagName === 'STYLE' || p.tagName === 'SCRIPT' || p.tagName === 'NOSCRIPT')) {
              return NodeFilter.FILTER_REJECT;
            }
            return NodeFilter.FILTER_ACCEPT;
          }
        });
        let node;
        while ((node = tw.nextNode())) {
          for (const l of (node.nodeValue || '').split(/\r?\n/)) {
            const t = l.trim();
            if (t) acc.push(t);
          }
        }
      }
    } catch (_) {}
    const els = root.querySelectorAll ? root.querySelectorAll('*') : [];
    for (const el of els) {
      if (el.shadowRoot) collectDeepLines(el.shadowRoot, acc);
      if (el.tagName === 'IFRAME') {
        try {
          if (el.contentDocument && el.contentDocument.body) {
            collectDeepLines(el.contentDocument.body, acc);
          }
        } catch (_) {}
      }
    }
    return acc;
  };

  const scanChannels = () => {
    const bodyLines = ((document.body && document.body.innerText) || '')
      .split(/\r?\n/).map(s => s.trim()).filter(Boolean);
    const deepLines = collectDeepLines(document.body, []);

    let fans = 0, viewsDelta = 0, fansDelta = 0;
    // 1) 读取顶部主栏「关注者5」「昨日数据 -> 新增播放 125 / 净增关注 0」
    for (let i = 0; i < bodyLines.length; i++) {
      const l = bodyLines[i];
      const mf = l.match(/^关注者\s*([\d.,]+\s*[万wKkMm]?)$/);
      if (mf) {
        const v = parseMetricToken(mf[1]);
        if (v !== null) fans = v;
      } else if (l === '关注者' && i + 1 < bodyLines.length) {
        const v = parseMetricToken(bodyLines[i + 1]);
        if (v !== null) fans = v;
      } else if (l === '新增播放' && i + 1 < bodyLines.length) {
        const v = parseMetricToken(bodyLines[i + 1]);
        if (v !== null) viewsDelta = v;
      } else if (l === '净增关注' && i + 1 < bodyLines.length) {
        const v = parseMetricToken(bodyLines[i + 1]);
        if (v !== null) fansDelta = v;
      }
    }

    // 2) 穿透微前端 Shadow DOM / iframe 解析「最近视频」卡片（日期行 + 紧随的 5 项数据：播放/转发/评论/收藏/喜欢）
    const dateRe = /^(20\d{2})年(\d{1,2})月(\d{1,2})日\s+(\d{2}:\d{2})$/;
    const videos = [];
    const seen = new Set();
    for (let i = 1; i < deepLines.length - 5; i++) {
      const dm = deepLines[i].match(dateRe);
      if (!dm) continue;
      const n0 = parseMetricToken(deepLines[i + 1]);
      const n1 = parseMetricToken(deepLines[i + 2]);
      const n2 = parseMetricToken(deepLines[i + 3]);
      const n3 = parseMetricToken(deepLines[i + 4]);
      const n4 = parseMetricToken(deepLines[i + 5]);
      if (n0 === null || n1 === null || n2 === null || n3 === null || n4 === null) continue;
      // 向上回溯跳过纯 #话题 标签行，抓取真实视频标题（跳过操作按钮与纯数字行）
      let title = '';
      const stopWords = new Set(['最近视频', '最近图文', '发表视频', '分享', '删除', '可见权限', '修改描述和封面', '评论管理', '弹幕管理']);
      for (let back = 1; back <= 5 && (i - back) >= 0; back++) {
        const cand = deepLines[i - back].trim();
        if (!cand || stopWords.has(cand) || /^\d[\d.,]*[万wKk]?$/.test(cand)) break;
        if (cand.startsWith('#')) {
          if (!title) title = cand;
          continue;
        }
        title = cand;
        break;
      }
      title = title.slice(0, 60);
      if (!title || stopWords.has(title)) continue;
      const pad = x => String(x).padStart(2, '0');
      const pub = `${dm[1]}-${pad(dm[2])}-${pad(dm[3])} ${dm[4]}`;
      const key = pub + '|' + title.slice(0, 20);
      if (seen.has(key)) continue;
      seen.add(key);
      videos.push({
        title,
        views: n0,
        shares: n1,
        comments: n2,
        favs: n3,
        likes: n4,
        danmaku: 0,
        pub_time: pub,
      });
    }

    let views = 0, likes = 0, favs = 0, comments = 0, shares = 0;
    if (videos.length > 0) {
      for (const v of videos) {
        views += v.views;
        likes += v.likes;
        favs += v.favs;
        comments += v.comments;
        shares += v.shares;
      }
    } else if (viewsDelta > 0) {
      views = viewsDelta;
    }
    return { fans, views, viewsDelta, fansDelta, likes, favs, comments, shares, videos };
  };

  const t0 = Date.now();
  const tick = () => {
    const r = scanChannels();
    const ready = (r.videos.length > 0) || ((Date.now() - t0) >= 3500);
    if (!ready) {
      setTimeout(tick, 450);
      return;
    }
    const ok = (r.fans > 0 || r.views > 0 || r.likes > 0 || r.videos.length > 0);
    window.__rmt_sync_res = JSON.stringify({
      ok,
      api: (r.videos.length > 0),
      platform: 'channels',
      views: r.views,
      views_delta: r.viewsDelta,
      fans: r.fans,
      fans_delta: r.fansDelta,
      likes: r.likes,
      favs: r.favs,
      comments: r.comments,
      shares: r.shares,
      videos: r.videos.slice(0, 10),
    });
  };
  tick();
})();
"""
)


def get_sync_js(pid: str) -> str:
    """按平台返回最精准的实时数据抓取脚本。"""
    if pid == "bilibili":
        return BILI_SYNC_JS
    if pid == "xiaohongshu":
        return XHS_SYNC_JS
    if pid == "douyin":
        return DOUYIN_SYNC_JS
    if pid == "kuaishou":
        return KUAISHOU_SYNC_JS
    if pid == "channels":
        return CHANNELS_SYNC_JS
    return GENERIC_DOM_SYNC_JS


def sanitize_auto_metric(payload: dict) -> dict:
    """对自动采集结果做合理性校验，拦截账号 ID / UID / 时间戳等异常脏数字。"""
    clean = dict(payload or {})
    if clean.get("source") != "auto":
        return clean

    num_fields = ("views", "fans", "likes", "favs", "comments", "shares", "coins", "danmaku")
    for k in num_fields:
        if k in clean and clean[k] is not None:
            try:
                v = int(clean[k])
            except Exception:
                clean.pop(k, None)
                continue
            if v < 0 or v > 500_000_000:
                clean[k] = 0
            else:
                clean[k] = v

    # 典型误抓账号 ID 异常检测：点赞 >= 1000万，但播放与粉丝均 < 10万（不可能出现的量级倒挂）
    v_views = int(clean.get("views", 0) or 0)
    v_fans = int(clean.get("fans", 0) or 0)
    v_likes = int(clean.get("likes", 0) or 0)
    if v_likes >= 10_000_000 and v_views < 100_000 and v_fans < 100_000:
        clean["likes"] = 0
    if v_fans >= 10_000_000 and v_views < 100_000 and v_likes < 100_000:
        clean["fans"] = 0
    return clean


def fmt_num(n: int) -> str:
    n = int(n or 0)
    if n >= 100_000_000:
        return f"{n / 100_000_000:.2f}亿"
    if n >= 10_000:
        return f"{n / 10_000:.1f}万"
    return f"{n:,}"


class AnalyticsStore:
    """管理 _analytics.json 的加载、保存、初始数据与统计聚合。"""

    def __init__(self, data_dir: Path, seed_bili_baseline: bool = True):
        self.path = data_dir / "_analytics.json"
        self.data = self._load(seed_bili_baseline)

    def _load(self, seed_bili_baseline: bool) -> dict:
        if self.path.exists():
            try:
                d = json.loads(self.path.read_text(encoding="utf-8"))
                d.setdefault("metrics", {})
                d.setdefault("topics", [])
                # 启动自愈：自动清洗旧版本通用正则误抓的账号 ID 等离谱脏数据
                healed = False
                for _aid, amap in d["metrics"].items():
                    if not isinstance(amap, dict):
                        continue
                    for _pid, m in list(amap.items()):
                        if isinstance(m, dict) and m.get("source") == "auto":
                            fixed = sanitize_auto_metric(m)
                            if fixed != m:
                                amap[_pid] = fixed
                                healed = True
                if healed:
                    self.data = d
                    self.save()
                return d
            except Exception:
                pass

        metrics = {}
        if seed_bili_baseline:
            metrics["acc_1"] = {
                "bilibili": {
                    "views": 12480,
                    "views_delta": 320,
                    "fans": 186,
                    "fans_delta": 12,
                    "likes": 412,
                    "coins": 165,
                    "favs": 248,
                    "comments": 64,
                    "shares": 93,
                    "danmaku": 41,
                    "ctr_rank": "过85%同类",
                    "bounce_3s": 36.5,
                    "interact_rate": 7.8,
                    "updated_at": "示例数据 · 请点击右上角同步实时数据",
                    "source": "demo",
                    "videos": [
                        {"title": "【示例稿件】四个顶级 AI 同题盲测对比，猜中算你赢！", "views": 6420, "likes": 198, "coins": 88, "favs": 142, "comments": 46, "danmaku": 29, "shares": 61, "pub_time": "2026-12-20 18:30"},
                        {"title": "【示例稿件】开源效率工作流实测：10 分钟做出商业级动效", "views": 2180, "likes": 84, "coins": 36, "favs": 68, "comments": 12, "danmaku": 8, "shares": 19, "pub_time": "2026-12-16 19:00"},
                        {"title": "【示例稿件】多平台创作者工具箱上手体验", "views": 1350, "likes": 52, "coins": 19, "favs": 24, "comments": 6, "danmaku": 4, "shares": 13, "pub_time": "2026-12-12 12:00"},
                    ],
                }
            }

        d = {
            "version": 1,
            "metrics": metrics,
            "topics": [dict(t) for t in DEFAULT_TOPICS],
        }
        self.data = d
        self.save()
        return d

    def save(self):
        try:
            self.path.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def update_metric(self, acc_id: str, pid: str, payload: dict):
        is_api = bool((payload or {}).get("api"))
        payload = sanitize_auto_metric(payload)
        payload.pop("api", None)
        acc_map = self.data["metrics"].setdefault(acc_id, {})
        cur = acc_map.get(pid, {})
        merged = dict(cur)
        is_auto = (payload.get("source") == "auto")
        # 通用 DOM 自动抓取不拿 0 覆盖已有非零历史值；但官方 API 平台返回的权威字段直接覆盖
        protect_zero = is_auto and (pid not in ("bilibili", "kuaishou"))
        api_auth_keys = {"fans", "likes", "favs"} if is_api else set()
        num_keys = {"views", "fans", "likes", "favs", "comments", "shares", "coins", "danmaku"}
        # 视频号若未拉到完整视频列表（仅拉到昨日新增播放），不覆盖已有的更大历史总播放
        if is_auto and pid == "channels" and not payload.get("videos"):
            if int(cur.get("views", 0) or 0) > int(payload.get("views", 0) or 0):
                payload.pop("views", None)
            payload.pop("videos", None)
        for k, v in payload.items():
            if v is None:
                continue
            if protect_zero and k in num_keys and k not in api_auth_keys and v == 0 and int(cur.get(k, 0) or 0) > 0:
                continue
            merged[k] = v
        merged["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        acc_map[pid] = merged
        self.save()

    def get_scope_rows(self, scope: str, cur_acc: str, accounts: list, platforms: list):
        """返回聚合后的 (acc_id, acc_name, acc_color, pid, metric_dict) 列表。"""
        acc_lookup = {a["id"]: a for a in accounts}
        plat_ids = [p["id"] for p in platforms]
        rows = []
        target_accs = [cur_acc] if scope == "current" else [a["id"] for a in accounts]
        for aid in target_accs:
            amap = self.data["metrics"].get(aid, {})
            acc = acc_lookup.get(aid)
            if not acc:
                continue
            for pid in plat_ids:
                if pid in amap:
                    rows.append((aid, acc["name"], acc["color"], pid, amap[pid]))
        return rows


def compute_diagnoses(rows: list, platforms: list) -> list:
    """基于实测指标自动生成可执行诊断卡片：[(level, title, body), ...]"""
    diags = []
    if not rows:
        return [(
            "info",
            "尚未采集到平台流量数据",
            "请先点击右上角「同步实时数据」（同步已登录的 B站/海外平台），或点「录入数据」填入各平台数据，即可自动生成全维度诊断。",
        )]

    total_views = sum(int(m.get("views", 0)) for *_, m in rows)
    total_fans = sum(int(m.get("fans", 0)) for *_, m in rows)
    total_favs = sum(int(m.get("favs", 0)) for *_, m in rows)
    total_comments = sum(int(m.get("comments", 0)) for *_, m in rows)
    all_videos = []
    for _, acc_name, _, pid, m in rows:
        for v in m.get("videos", []):
            vv = dict(v)
            vv["_pid"] = pid
            vv["_acc"] = acc_name
            all_videos.append(vv)

    # 1. 3秒跳出率检测
    high_bounce = [(pid, float(m["bounce_3s"])) for _, _, _, pid, m in rows if m.get("bounce_3s", 0) >= 42]
    if high_bounce:
        pid, bval = high_bounce[0]
        diags.append((
            "danger",
            f"前 3 秒跳出率偏高（{bval:.1f}%）锁死推荐池",
            "封标吸引力很好，但前 3 秒流失近半会触发算法限流。下期开头严禁软件界面或寒暄，第 1 秒直接放最炸成片高光对比 + 悬念大字。",
        ))

    # 2. 爆款基因检测
    if len(all_videos) >= 3:
        vs = [int(v.get("views", 0)) for v in all_videos if int(v.get("views", 0)) > 0]
        if vs:
            med = statistics.median(vs)
            top_v = max(all_videos, key=lambda x: int(x.get("views", 0)))
            if med > 0 and int(top_v["views"]) >= med * 2.5:
                ratio = int(top_v["views"]) / med
                diags.append((
                    "success",
                    f"已跑出 {ratio:.1f}× 爆款基因：强冲突对比 / 热点模型",
                    f"《{top_v['title'][:26]}》拿下 {fmt_num(top_v['views'])} 播放（评论 {top_v.get('comments',0)} / 收藏 {top_v.get('favs',0)}）。建议用「盲测 PK / 悬念对决」持续复刻此结构。",
                ))

    # 3. 高收藏低转粉 / 评论断层检测
    if total_views >= 500:
        fan_rate = (total_fans / total_views) * 100
        if fan_rate < 0.8:
            diags.append((
                "warn",
                f"播粉转化偏低（{fan_rate:.2f}%），游客看完即走",
                f"累计 {fmt_num(total_views)} 播放仅沉淀 {fmt_num(total_fans)} 粉丝（收藏 {total_favs}）。片尾需加明确「系列预告 + 关注置顶领提示词/工作流」钩子。",
            ))
        if total_favs >= 15 and total_comments < total_favs * 0.6:
            diags.append((
                "warn",
                "高收藏但评论/弹幕偏少，缺少破圈燃料",
                "干货有留存价值但缺少讨论点。每期至少埋 1 个「盲测投票 / 选 A 还是选 B」的弹幕指令，拉升评论互动冲出 500 播放池。",
            ))

    # 4. 凌晨发布检测
    night_posts = []
    for v in all_videos:
        pt = v.get("pub_time", "")
        m_hr = re.search(r"\s(\d{2}):\d{2}", pt)
        if m_hr and int(m_hr.group(1)) <= 5:
            night_posts.append(v["title"][:16])
    if night_posts:
        diags.append((
            "warn",
            f"近期有 {len(night_posts)} 条稿件在凌晨 0~5 点发布",
            "小号极其依赖发布后前 2 小时冷启动活跃流量，建议定时到工作日 17:30–19:30 或周末 11:30–12:30 发布。",
        ))

    # 5. 海外增量机会检测
    overseas_ids = {p["id"] for p in platforms if p.get("region") == "overseas"}
    synced_overseas = {pid for _, _, _, pid, m in rows if pid in overseas_ids and int(m.get("views", 0)) > 0}
    if not synced_overseas and total_views > 0:
        diags.append((
            "info",
            "海外平台（YouTube / X / TikTok）尚未开启分发",
            "产品动画与 AI 对比 Demo 属于强视觉、低语言门槛品类，国内成片配英文字幕即可一鱼多吃同步发 YouTube Shorts / X。",
        ))

    return diags[:4]


class MetricEditDialog(QDialog):
    """手动录入或校准任意平台的数据快照。"""

    def __init__(self, platforms: list, cur_pid: str, existing: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("录入 / 校准平台数据")
        self.setFixedWidth(420)
        self.platforms = platforms

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(12)

        title = QLabel("录入 / 校准平台数据")
        title.setStyleSheet("font-size:15px;font-weight:700;color:#F8FAFC;")
        lay.addWidget(title)

        sub = QLabel("支持全部内置与自定义平台，数据按当前账号独立存储。")
        sub.setStyleSheet("font-size:12px;color:#64748B;")
        lay.addWidget(sub)

        self.plat_cb = QComboBox()
        for idx, p in enumerate(platforms):
            tag = "海外" if p.get("region") == "overseas" else "国内"
            self.plat_cb.addItem(f"[{tag}] {p['name']}", p["id"])
            if p["id"] == cur_pid:
                self.plat_cb.setCurrentIndex(idx)
        lay.addWidget(self.plat_cb)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        def _spin(val, hi=999_999_999):
            sb = QSpinBox()
            sb.setRange(0, hi)
            sb.setValue(int(val or 0))
            return sb

        self.sp_views = _spin(existing.get("views", 0))
        self.sp_fans = _spin(existing.get("fans", 0))
        self.sp_likes = _spin(existing.get("likes", 0))
        self.sp_favs = _spin(existing.get("favs", 0))
        self.sp_comments = _spin(existing.get("comments", 0))
        self.sp_shares = _spin(existing.get("shares", 0))

        self.sp_bounce = QDoubleSpinBox()
        self.sp_bounce.setRange(0.0, 100.0)
        self.sp_bounce.setSuffix(" %")
        self.sp_bounce.setDecimals(1)
        self.sp_bounce.setValue(float(existing.get("bounce_3s", 0.0)))

        self.ed_ctr = QLineEdit(str(existing.get("ctr_rank", "")))
        self.ed_ctr.setPlaceholderText("例如：过87%同类 / 6.2%")

        fields = [
            ("总播放 / 曝光", self.sp_views, "总粉丝 / 订阅", self.sp_fans),
            ("点赞数", self.sp_likes, "收藏 / 投币", self.sp_favs),
            ("评论数", self.sp_comments, "分享数", self.sp_shares),
            ("3秒跳出率", self.sp_bounce, "点击率 / CTR", self.ed_ctr),
        ]
        for r, (l1, w1, l2, w2) in enumerate(fields):
            lb1 = QLabel(l1)
            lb1.setStyleSheet("color:#94A3B8;font-size:12px;")
            lb2 = QLabel(l2)
            lb2.setStyleSheet("color:#94A3B8;font-size:12px;")
            grid.addWidget(lb1, r * 2, 0)
            grid.addWidget(lb2, r * 2, 1)
            grid.addWidget(w1, r * 2 + 1, 0)
            grid.addWidget(w2, r * 2 + 1, 1)
        lay.addLayout(grid)

        btns = QHBoxLayout()
        btns.addStretch(1)
        bc = QPushButton("取消", objectName="toolBtn")
        bc.clicked.connect(self.reject)
        bo = QPushButton("保存数据", objectName="publishBtn")
        bo.clicked.connect(self.accept)
        btns.addWidget(bc)
        btns.addWidget(bo)
        lay.addSpacing(4)
        lay.addLayout(btns)

    def result_payload(self):
        pid = self.plat_cb.currentData()
        return pid, {
            "views": self.sp_views.value(),
            "fans": self.sp_fans.value(),
            "likes": self.sp_likes.value(),
            "favs": self.sp_favs.value(),
            "comments": self.sp_comments.value(),
            "shares": self.sp_shares.value(),
            "bounce_3s": self.sp_bounce.value(),
            "ctr_rank": self.ed_ctr.text().strip(),
            "source": "manual",
        }


class TopicEditDialog(QDialog):
    """新建 / 编辑选题卡片对话框。"""

    TAG_PRESETS = [
        ("盲测PK · 拉新破圈", "#3B82F6"),
        ("高收藏 · 开源交付", "#10B981"),
        ("硬核工具 · 精准涨粉", "#8B5CF6"),
        ("行业争议 · 冲评论池", "#F59E0B"),
        ("海外同步 · YouTube / X", "#EF4444"),
        ("效率神器 · 创作者圈", "#06B6D4"),
    ]

    def __init__(self, platforms: list, topic: dict = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("编辑选题" if topic else "新建选题灵感")
        self.setFixedWidth(500)
        topic = topic or {}

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)

        hdr = QLabel("编辑选题卡片" if topic else "新建选题灵感")
        hdr.setStyleSheet("font-size:15px;font-weight:700;color:#F8FAFC;")
        lay.addWidget(hdr)

        def _lbl(t):
            lb = QLabel(t)
            lb.setStyleSheet("color:#CBD5E1;font-size:12px;font-weight:600;")
            return lb

        lay.addWidget(_lbl("视频标题 / 选题方向"))
        self.ed_title = QLineEdit(topic.get("title", ""))
        self.ed_title.setPlaceholderText("写出带热点词、冲突感或利益点的标题...")
        lay.addWidget(self.ed_title)

        row_meta = QHBoxLayout()
        row_meta.setSpacing(10)
        col1 = QVBoxLayout()
        col1.addWidget(_lbl("选题类型"))
        self.cb_tag = QComboBox()
        for tname, tcol in self.TAG_PRESETS:
            self.cb_tag.addItem(tname, (tname, tcol))
            if topic.get("tag") == tname:
                self.cb_tag.setCurrentIndex(self.cb_tag.count() - 1)
        col1.addWidget(self.cb_tag)

        col2 = QVBoxLayout()
        col2.addWidget(_lbl("当前进度"))
        self.cb_status = QComboBox()
        for code, label in [("idea", "💡 灵感池"), ("wip", "🎬 制作中"), ("done", "🚀 已发布")]:
            self.cb_status.addItem(label, code)
            if topic.get("status") == code:
                self.cb_status.setCurrentIndex(self.cb_status.count() - 1)
        col2.addWidget(self.cb_status)
        row_meta.addLayout(col1, 2)
        row_meta.addLayout(col2, 1)
        lay.addLayout(row_meta)

        lay.addWidget(_lbl("前 3 秒黄金钩子（降低跳出率）"))
        self.ed_hook = QLineEdit(topic.get("hook_3s", ""))
        self.ed_hook.setPlaceholderText("第 1~3 秒展示什么画面/冲突？")
        lay.addWidget(self.ed_hook)

        lay.addWidget(_lbl("评论 / 弹幕互动指令"))
        self.ed_cta = QLineEdit(topic.get("comment_cta", ""))
        self.ed_cta.setPlaceholderText("引导观众在评论区或弹幕做什么互动？")
        lay.addWidget(self.ed_cta)

        lay.addWidget(_lbl("拟发布平台（支持国内 + 海外联动）"))
        pgrid = QGridLayout()
        pgrid.setSpacing(6)
        chosen = set(topic.get("platforms", ["bilibili", "youtube"]))
        self.plat_checks = {}
        for i, p in enumerate(platforms):
            cb = QCheckBox(p["name"])
            cb.setChecked(p["id"] in chosen)
            self.plat_checks[p["id"]] = cb
            pgrid.addWidget(cb, i // 4, i % 4)
        lay.addLayout(pgrid)

        lay.addWidget(_lbl("补充备注 / 素材线索"))
        self.ed_notes = QTextEdit(topic.get("notes", ""))
        self.ed_notes.setFixedHeight(62)
        self.ed_notes.setPlaceholderText("记录参考链接、本地素材路径或分镜要点...")
        lay.addWidget(self.ed_notes)

        btns = QHBoxLayout()
        btns.addStretch(1)
        bc = QPushButton("取消", objectName="toolBtn")
        bc.clicked.connect(self.reject)
        bo = QPushButton("保存选题", objectName="publishBtn")
        bo.clicked.connect(self._on_ok)
        btns.addWidget(bc)
        btns.addWidget(bo)
        lay.addSpacing(4)
        lay.addLayout(btns)

    def _on_ok(self):
        if not self.ed_title.text().strip():
            self.ed_title.setFocus()
            return
        self.accept()

    def result_topic(self, existing_id=None) -> dict:
        tname, tcol = self.cb_tag.currentData()
        plats = [pid for pid, cb in self.plat_checks.items() if cb.isChecked()]
        if not plats:
            plats = ["bilibili"]
        return {
            "id": existing_id or f"t_{int(time.time() * 1000)}",
            "title": self.ed_title.text().strip(),
            "tag": tname,
            "tag_color": tcol,
            "status": self.cb_status.currentData(),
            "platforms": plats,
            "hook_3s": self.ed_hook.text().strip(),
            "comment_cta": self.ed_cta.text().strip(),
            "notes": self.ed_notes.toPlainText().strip(),
            "created_at": datetime.now().strftime("%Y-%m-%d"),
        }


class DashboardWidget(QWidget):
    """融媒台内置的「总体数据汇总 · 自动流量诊断 · 选题参考库」主面板。"""

    request_sync = Signal()
    request_jump_platform = Signal(str, str)  # (pid, mode: 'home'|'publish')

    def __init__(self, store: AnalyticsStore, platforms: list, parent=None):
        super().__init__(parent)
        self.setObjectName("dashboardRoot")
        self.store = store
        self.platforms = platforms
        self.plat_map = {p["id"]: p for p in platforms}

        self.scope = "current"          # "current" | "all"
        self.cur_acc = "acc_1"
        self.accounts = []
        self.topic_filter = "all"       # "all" | "idea" | "wip" | "done"
        self.topic_search = ""
        self.theme_id = DEFAULT_THEME

        self._build_ui()

    def set_platforms(self, platforms: list):
        """动态同步当前启用的平台列表（含用户自定义添加的平台与隐藏筛选）。"""
        self.platforms = list(platforms)
        self.plat_map = {p["id"]: p for p in self.platforms}

    def set_theme(self, theme_id: str):
        self.theme_id = theme_id
        t = get_theme(theme_id)
        self.tab_overview_btn.setIcon(icons.ui_icon("chart", t["accent"], 15))
        self.tab_topics_btn.setIcon(icons.ui_icon("bulb", t["badge_fg"], 15))
        self.btn_manual.setIcon(icons.ui_icon("edit", t["text_sub"], 14))
        self.diag_ico_lbl.setPixmap(icons.ui_icon("sparkles", t["accent"], 16).pixmap(16, 16))
        # Update KPI card top gradient accent bars & text colors (Hero Card 0 vs Secondary 1..3)
        k_accents = t["kpi_accents"]
        for i, card in enumerate(self.kpi_cards):
            is_hero = (i == 0)
            c1 = k_accents[i % len(k_accents)]
            c2 = k_accents[(i + 1) % len(k_accents)]
            card["ribbon"].setStyleSheet(
                f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {c1},stop:1 {c2});"
                f"border-top-left-radius:{15 if is_hero else 13}px;border-top-right-radius:{15 if is_hero else 13}px;"
            )
            card["bar"].setStyleSheet(f"background:{c1};border-radius:2px;")
            card["label"].setStyleSheet(
                f"color:{t['text'] if is_hero else t['text_sub']};"
                f"font-size:{13 if is_hero else 12}px;font-weight:600;"
            )
            card["value"].setStyleSheet(
                f"color:{t['text_bright']};font-size:{44 if is_hero else 24}px;font-weight:800;"
            )
            card["sub"].setStyleSheet(
                f"color:{t['text_sub'] if is_hero else t['text_muted']};font-size:{12 if is_hero else 11}px;"
            )
            card["delta"].setStyleSheet(
                f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {t['cta_l']},stop:1 {t['cta_r']});"
                "color:#FFFFFF;border-radius:10px;padding:2px 10px;font-size:11px;font-weight:700;"
                if is_hero else
                f"background:{t['logged_bg']};color:{t['logged_fg']};"
                "border-radius:8px;padding:1px 7px;font-size:11px;font-weight:600;"
            )
        self.refresh(self.cur_acc, self.accounts)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- 面板顶栏 ----
        hdr = QWidget(objectName="dashHeader")
        hdr.setFixedHeight(58)
        hh = QHBoxLayout(hdr)
        hh.setContentsMargins(24, 0, 24, 0)
        hh.setSpacing(10)

        # 子页签切换：数据总览 | 选题参考库
        self.tab_overview_btn = QPushButton("数据汇总与诊断", objectName="dashTabBtn")
        self.tab_overview_btn.setIcon(icons.ui_icon("chart", "#60A5FA", 15))
        self.tab_overview_btn.setIconSize(QSize(15, 15))
        self.tab_overview_btn.setCursor(Qt.PointingHandCursor)
        self.tab_overview_btn.clicked.connect(lambda: self.switch_tab(0))

        self.tab_topics_btn = QPushButton("选题参考库", objectName="dashTabBtn")
        self.tab_topics_btn.setIcon(icons.ui_icon("bulb", "#F59E0B", 15))
        self.tab_topics_btn.setIconSize(QSize(15, 15))
        self.tab_topics_btn.setCursor(Qt.PointingHandCursor)
        self.tab_topics_btn.clicked.connect(lambda: self.switch_tab(1))

        hh.addWidget(self.tab_overview_btn)
        hh.addWidget(self.tab_topics_btn)
        hh.addStretch(1)

        # 范围切换：当前账号 / 全矩阵汇总
        scope_box = QWidget(objectName="accountPillBar")
        scope_box.setFixedHeight(32)
        sbh = QHBoxLayout(scope_box)
        sbh.setContentsMargins(3, 3, 3, 3)
        sbh.setSpacing(2)
        self.btn_scope_cur = QPushButton("当前账号", objectName="accPill")
        self.btn_scope_cur.setCursor(Qt.PointingHandCursor)
        self.btn_scope_cur.clicked.connect(lambda: self.set_scope("current"))
        self.btn_scope_all = QPushButton("全矩阵汇总", objectName="accPill")
        self.btn_scope_all.setCursor(Qt.PointingHandCursor)
        self.btn_scope_all.clicked.connect(lambda: self.set_scope("all"))
        sbh.addWidget(self.btn_scope_cur)
        sbh.addWidget(self.btn_scope_all)
        hh.addWidget(scope_box)

        self.sync_status_lbl = QLabel("", objectName="statusMeta")
        self.sync_status_lbl.setMaximumWidth(280)
        hh.addWidget(self.sync_status_lbl)

        self.btn_manual = QPushButton("录入 / 校准", objectName="toolBtn")
        self.btn_manual.setIcon(icons.ui_icon("edit", "#CBD5E1", 14))
        self.btn_manual.setIconSize(QSize(14, 14))
        self.btn_manual.setCursor(Qt.PointingHandCursor)
        self.btn_manual.clicked.connect(self.open_manual_dialog)

        self.btn_sync = QPushButton("同步实时数据", objectName="publishBtn")
        self.btn_sync.setIcon(icons.ui_icon("sync", "#FFFFFF", 14))
        self.btn_sync.setIconSize(QSize(14, 14))
        self.btn_sync.setCursor(Qt.PointingHandCursor)
        self.btn_sync.setToolTip("自动读取当前账号已登录平台（如 B站 / YouTube / 抖音等）的实时流量数据")
        self.btn_sync.clicked.connect(self.request_sync.emit)

        hh.addWidget(self.btn_manual)
        hh.addWidget(self.btn_sync)
        root.addWidget(hdr)

        # ---- 内容堆叠页 ----
        self.pages = QStackedWidget()
        self.overview_page = self._build_overview_scroll()
        self.topics_page = self._build_topics_scroll()
        self.pages.addWidget(self.overview_page)
        self.pages.addWidget(self.topics_page)
        root.addWidget(self.pages, 1)

        self.switch_tab(0)

    def _build_overview_scroll(self):
        sa = QScrollArea(objectName="dashScroll")
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)

        body = QWidget(objectName="ovBody")
        self.ov_layout = QVBoxLayout(body)
        self.ov_layout.setContentsMargins(24, 20, 24, 28)
        self.ov_layout.setSpacing(18)

        # 1. 非对称 Bento KPI 行：主焦点大卡 (stretch=2) + 3 张轻量辅助卡 (stretch=1)
        self.kpi_row = QHBoxLayout()
        self.kpi_row.setSpacing(14)
        self.kpi_cards = []
        t0 = get_theme(self.theme_id)
        for i in range(4):
            c1 = t0["kpi_accents"][i]
            c2 = t0["kpi_accents"][(i + 1) % 4]
            card = self._make_kpi_card(c1, c2, is_hero=(i == 0))
            self.kpi_cards.append(card)
            self.kpi_row.addWidget(card["box"], 2 if i == 0 else 1)
        self.ov_layout.addLayout(self.kpi_row)

        # 2. 自动流量诊断区
        diag_hdr = QHBoxLayout()
        self.diag_ico_lbl = QLabel()
        self.diag_ico_lbl.setPixmap(icons.ui_icon("sparkles", t0["accent"], 16).pixmap(16, 16))
        d_ttl = QLabel("智能流量诊断与提流处方", objectName="dashSectionTitle")
        diag_hdr.addWidget(self.diag_ico_lbl)
        diag_hdr.addWidget(d_ttl)
        diag_hdr.addStretch(1)
        self.ov_layout.addLayout(diag_hdr)

        self.diag_grid = QGridLayout()
        self.diag_grid.setSpacing(12)
        self.ov_layout.addLayout(self.diag_grid)

        # 3. 主次分栏：左宽栏（近期稿件与 TOP1 爆款焦点，stretch=13） + 右栏（活跃平台大卡 + 快捷矩阵，stretch=10）
        split = QHBoxLayout()
        split.setSpacing(16)

        # 左主栏：近期稿件表现排行卡片
        vid_card = QWidget(objectName="dashCard")
        vv = QVBoxLayout(vid_card)
        vv.setContentsMargins(18, 16, 18, 16)
        vv.setSpacing(10)
        vh = QHBoxLayout()
        vh.addWidget(QLabel("近期稿件表现排行", objectName="dashCardTitle"))
        vh.addStretch(1)
        self.vid_sub_lbl = QLabel("TOP 1 爆款突出 · 按播放排序", objectName="statusMeta")
        vh.addWidget(self.vid_sub_lbl)
        vv.addLayout(vh)

        self.vid_list_layout = QVBoxLayout()
        self.vid_list_layout.setSpacing(7)
        vv.addLayout(self.vid_list_layout)
        vv.addStretch(1)

        # 右侧栏：国内外平台矩阵
        plat_card = QWidget(objectName="dashCard")
        pv = QVBoxLayout(plat_card)
        pv.setContentsMargins(16, 16, 16, 16)
        pv.setSpacing(10)
        ph = QHBoxLayout()
        ph.addWidget(QLabel("国内外平台矩阵", objectName="dashCardTitle"))
        ph.addStretch(1)
        self.plat_sub_lbl = QLabel("国内 8 · 海外 4", objectName="statusMeta")
        ph.addWidget(self.plat_sub_lbl)
        pv.addLayout(ph)

        self.plat_table_layout = QVBoxLayout()
        self.plat_table_layout.setSpacing(8)
        pv.addLayout(self.plat_table_layout)
        pv.addStretch(1)

        split.addWidget(vid_card, 13)
        split.addWidget(plat_card, 10)
        self.ov_layout.addLayout(split)
        self.ov_layout.addStretch(1)

        sa.setWidget(body)
        return sa

    def _build_topics_scroll(self):
        wrap = QWidget(objectName="topicsWrap")
        v = QVBoxLayout(wrap)
        v.setContentsMargins(24, 18, 24, 18)
        v.setSpacing(14)

        # 筛选与新建栏
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.filter_btns = {}
        for key, lbl in [("all", "全部选题"), ("idea", "💡 灵感池"), ("wip", "🎬 制作中"), ("done", "🚀 已发布")]:
            b = QPushButton(lbl, objectName="filterChip")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.set_topic_filter(k))
            self.filter_btns[key] = b
            bar.addWidget(b)

        bar.addStretch(1)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索选题关键词 / 平台...")
        self.search_edit.setFixedWidth(220)
        self.search_edit.textChanged.connect(self._on_topic_search)
        bar.addWidget(self.search_edit)

        btn_new = QPushButton("新建选题", objectName="publishBtn")
        btn_new.setIcon(icons.ui_icon("plus", "#FFFFFF", 14))
        btn_new.setIconSize(QSize(14, 14))
        btn_new.setCursor(Qt.PointingHandCursor)
        btn_new.clicked.connect(self.add_topic_dialog)
        bar.addWidget(btn_new)
        v.addLayout(bar)

        # 选题卡片滚动区
        sa = QScrollArea(objectName="dashScroll")
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)

        inner = QWidget(objectName="topicsInner")
        self.topics_grid = QGridLayout(inner)
        self.topics_grid.setContentsMargins(0, 2, 4, 24)
        self.topics_grid.setSpacing(14)
        sa.setWidget(inner)
        v.addWidget(sa, 1)
        return wrap

    def _make_kpi_card(self, c1: str, c2: str, is_hero: bool = False) -> dict:
        t = get_theme(self.theme_id)
        box = QWidget(objectName="kpiHeroCard" if is_hero else "kpiCard")
        box.setMinimumHeight(138 if is_hero else 128)
        outer = QVBoxLayout(box)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        ribbon = QLabel()
        ribbon.setFixedHeight(4 if is_hero else 3)
        ribbon.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {c1},stop:1 {c2});"
            f"border-top-left-radius:{15 if is_hero else 13}px;border-top-right-radius:{15 if is_hero else 13}px;"
        )
        outer.addWidget(ribbon)

        body = QWidget()
        body.setStyleSheet("background:transparent;")
        vl = QVBoxLayout(body)
        vl.setContentsMargins(20 if is_hero else 15, 16 if is_hero else 13, 20 if is_hero else 15, 16 if is_hero else 13)
        vl.setSpacing(8 if is_hero else 5)

        top = QHBoxLayout()
        bar = QLabel()
        bar.setFixedSize(4, 15 if is_hero else 12)
        bar.setStyleSheet(f"background:{c1};border-radius:2px;")
        lbl = QLabel("—")
        lbl.setStyleSheet(
            f"color:{t['text'] if is_hero else t['text_sub']};"
            f"font-size:{13 if is_hero else 12}px;font-weight:600;"
        )
        delta = QLabel("")
        delta.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {t['cta_l']},stop:1 {t['cta_r']});"
            "color:#FFFFFF;border-radius:10px;padding:2px 10px;font-size:11px;font-weight:700;"
            if is_hero else
            f"background:{t['logged_bg']};color:{t['logged_fg']};"
            "border-radius:8px;padding:1px 7px;font-size:11px;font-weight:600;"
        )
        top.addWidget(bar)
        top.addWidget(lbl)
        top.addStretch(1)
        top.addWidget(delta)

        val = QLabel("0")
        val.setStyleSheet(f"color:{t['text_bright']};font-size:{44 if is_hero else 24}px;font-weight:800;")
        sub = QLabel("")
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color:{t['text_sub'] if is_hero else t['text_muted']};font-size:{12 if is_hero else 11}px;")

        vl.addLayout(top)
        vl.addStretch(1)
        vl.addWidget(val)
        vl.addWidget(sub)
        outer.addWidget(body, 1)
        return {"box": box, "ribbon": ribbon, "bar": bar, "label": lbl, "delta": delta, "value": val, "sub": sub}

    # ------------------------------------------------------------ 状态切换与刷新
    def switch_tab(self, index: int):
        self.pages.setCurrentIndex(index)
        for i, b in enumerate((self.tab_overview_btn, self.tab_topics_btn)):
            b.setProperty("active", "true" if i == index else "false")
            b.style().unpolish(b)
            b.style().polish(b)

    def set_scope(self, scope: str):
        self.scope = scope
        self.refresh(self.cur_acc, self.accounts)

    def set_topic_filter(self, key: str):
        self.topic_filter = key
        self._render_topics()

    def _on_topic_search(self, text: str):
        self.topic_search = text.strip().lower()
        self._render_topics()

    def set_sync_status(self, msg: str):
        self.sync_status_lbl.setText(msg)

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def refresh(self, cur_acc: str, accounts: list):
        self.cur_acc = cur_acc
        self.accounts = accounts
        cur_name = next((a["name"] for a in accounts if a["id"] == cur_acc), "账号 1")
        self.btn_scope_cur.setText(f"当前 · {cur_name}")
        for btn, active in ((self.btn_scope_cur, self.scope == "current"),
                            (self.btn_scope_all, self.scope == "all")):
            btn.setProperty("active", "true" if active else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        rows = self.store.get_scope_rows(self.scope, self.cur_acc, self.accounts, self.platforms)
        self._render_overview(rows)
        self._render_topics()

    def _render_overview(self, rows: list):
        total_views = sum(int(m.get("views", 0)) for *_, m in rows)
        delta_views = sum(int(m.get("views_delta", 0)) for *_, m in rows)
        total_fans = sum(int(m.get("fans", 0)) for *_, m in rows)
        delta_fans = sum(int(m.get("fans_delta", 0)) for *_, m in rows)
        total_likes = sum(int(m.get("likes", 0)) for *_, m in rows)
        total_favs = sum(int(m.get("favs", 0)) for *_, m in rows)
        total_comments = sum(int(m.get("comments", 0)) for *_, m in rows)
        total_coins = sum(int(m.get("coins", 0)) for *_, m in rows)
        total_shares = sum(int(m.get("shares", 0)) for *_, m in rows)
        total_interact = total_likes + total_favs + total_comments + total_coins + total_shares

        synced_plats = {pid for _, _, _, pid, _ in rows}
        cn_total = sum(1 for p in self.platforms if p.get("region") != "overseas")
        ov_total = sum(1 for p in self.platforms if p.get("region") == "overseas")
        cn_cnt = sum(1 for pid in synced_plats if self.plat_map.get(pid, {}).get("region") != "overseas")
        ov_cnt = sum(1 for pid in synced_plats if self.plat_map.get(pid, {}).get("region") == "overseas")
        self.plat_sub_lbl.setText(f"国内 {cn_total} · 海外 {ov_total}")

        # KPI 1: 总播放
        k0 = self.kpi_cards[0]
        k0["label"].setText("总播放 / 曝光")
        k0["value"].setText(fmt_num(total_views))
        k0["delta"].setVisible(delta_views > 0)
        k0["delta"].setText(f"+{fmt_num(delta_views)} 近期")
        k0["sub"].setText("覆盖当前范围内所有已同步平台")

        # KPI 2: 总粉丝
        k1 = self.kpi_cards[1]
        k1["label"].setText("总粉丝 / 订阅")
        k1["value"].setText(fmt_num(total_fans))
        k1["delta"].setVisible(delta_fans > 0)
        k1["delta"].setText(f"+{delta_fans} 今日")
        conv = (total_fans / total_views * 100) if total_views > 0 else 0.0
        k1["sub"].setText(f"综合播粉转化率 {conv:.2f}%")

        # KPI 3: 累计互动
        k2 = self.kpi_cards[2]
        k2["label"].setText("累计互动总量")
        k2["value"].setText(fmt_num(total_interact))
        irate = (total_interact / total_views * 100) if total_views > 0 else 0.0
        k2["delta"].setVisible(total_views > 0)
        k2["delta"].setText(f"互动率 {irate:.1f}%")
        k2["sub"].setText(
            f"赞 {fmt_num(total_likes)} · 藏 {fmt_num(total_favs)} · 评 {fmt_num(total_comments)} · 分享 {fmt_num(total_shares)}"
        )

        # KPI 4: 矩阵覆盖
        k3 = self.kpi_cards[3]
        k3["label"].setText("已同步平台覆盖")
        k3["value"].setText(f"{len(synced_plats)} / {len(self.platforms)}")
        k3["delta"].setVisible(True)
        k3["delta"].setText(f"海外 {ov_cnt} 个" if ov_cnt else "可拓海外")
        k3["sub"].setText(f"国内已同步 {cn_cnt}/{cn_total} · 海外已同步 {ov_cnt}/{ov_total}")

        # ---- 渲染诊断卡片（#1 重点置顶通栏焦点 + 其余 3 格紧凑次级卡片） ----
        t = get_theme(self.theme_id)
        self._clear_layout(self.diag_grid)
        diags = compute_diagnoses(rows, self.platforms)
        palette = {
            "danger": ("#F43F5E", "rgba(244,63,94,0.16)", "重点警报"),
            "warn": ("#E59400", "rgba(245,158,11,0.15)", "待优化"),
            "success": ("#10B981", "rgba(16,185,129,0.15)", "优势基因"),
            "info": (t["accent"], t["accent_soft"], "增长建议"),
        }
        for i, (lvl, title, body) in enumerate(diags):
            fg, bg, badge_txt = palette.get(lvl, palette["info"])
            is_primary = (i == 0 and len(diags) > 1)
            card = QWidget(objectName="diagCard")
            if is_primary:
                card.setStyleSheet(
                    f"QWidget#diagCard{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {t['overview_l']},stop:1 {t['card_bg']});"
                    f"border:1px solid {t['border_strong']};border-left:4px solid {fg};border-radius:12px;}}"
                )
            else:
                card.setStyleSheet(
                    f"QWidget#diagCard{{background:{t['card_bg']};border:1px solid {t['border']};"
                    f"border-left:3px solid {fg};border-radius:10px;}}"
                )
            cv = QVBoxLayout(card)
            cv.setContentsMargins(16 if is_primary else 12, 13 if is_primary else 10, 16 if is_primary else 12, 13 if is_primary else 10)
            cv.setSpacing(6 if is_primary else 4)
            ch = QHBoxLayout()
            bd = QLabel(badge_txt)
            bd.setStyleSheet(
                f"background:{bg};color:{fg};border-radius:6px;"
                f"padding:{2 if is_primary else 1}px {9 if is_primary else 7}px;font-size:11px;font-weight:700;"
            )
            tl = QLabel(title)
            tl.setStyleSheet(
                f"color:{t['text_bright']};font-size:{15 if is_primary else 12}px;font-weight:700;"
            )
            ch.addWidget(bd)
            ch.addWidget(tl, 1)
            bl = QLabel(body)
            bl.setWordWrap(True)
            bl.setStyleSheet(
                f"color:{t['text'] if is_primary else t['text_sub']};font-size:{13 if is_primary else 11}px;line-height:1.45;"
            )
            cv.addLayout(ch)
            cv.addWidget(bl)
            if is_primary:
                self.diag_grid.addWidget(card, 0, 0, 1, 3)
            elif len(diags) == 1:
                self.diag_grid.addWidget(card, 0, 0, 1, 3)
            else:
                self.diag_grid.addWidget(card, 1, (i - 1) % 3)

        # ---- 渲染国内外平台矩阵（已同步高光大卡 + 未同步双列快捷入口网格） ----
        self._clear_layout(self.plat_table_layout)
        row_map = {}
        for aid, aname, acolor, pid, m in rows:
            row_map.setdefault(pid, []).append((aname, acolor, m))

        synced_list = [p["id"] for p in self.platforms if p["id"] in row_map]
        unsynced_list = [p["id"] for p in self.platforms if p["id"] not in row_map]

        if synced_list:
            lbl_s = QLabel("已同步活跃平台", objectName="sectionLabel")
            self.plat_table_layout.addWidget(lbl_s)
            for pid in synced_list:
                p = self.plat_map[pid]
                entries = row_map[pid]
                vs = sum(int(m.get("views", 0)) for _, _, m in entries)
                fs = sum(int(m.get("fans", 0)) for _, _, m in entries)
                lk = sum(int(m.get("likes", 0)) for _, _, m in entries)
                fav = sum(int(m.get("favs", 0)) for _, _, m in entries)
                upd = entries[0][2].get("updated_at", "")

                line = QWidget(objectName="dashRow")
                line.setStyleSheet(
                    f"QWidget#dashRow{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {t['selected_bg_l']},stop:1 {t['row_bg']});"
                    f"border:1px solid {t['border_strong']};border-radius:11px;}}"
                )
                lh = QHBoxLayout(line)
                lh.setContentsMargins(12, 11, 12, 11)
                lh.setSpacing(11)

                ico = QLabel()
                ico.setFixedSize(30, 30)
                ico.setPixmap(icons.platform_pixmap(pid, 30))
                lh.addWidget(ico)

                nm_col = QVBoxLayout()
                nm_col.setSpacing(2)
                nm_lbl = QLabel(p["name"])
                nm_lbl.setStyleSheet(f"color:{t['text_bright']};font-size:14px;font-weight:700;")
                parts = [f"粉丝 {fmt_num(fs)}"]
                if lk > 0:
                    parts.append(f"获赞 {fmt_num(lk)}")
                if fav > 0:
                    parts.append(f"收藏 {fmt_num(fav)}")
                if upd:
                    parts.append(upd)
                sub_lbl = QLabel(" · ".join(parts))
                sub_lbl.setStyleSheet(f"color:{t['text_muted']};font-size:11px;")
                nm_col.addWidget(nm_lbl)
                nm_col.addWidget(sub_lbl)
                lh.addLayout(nm_col, 1)

                if vs > 0:
                    v_lbl = QLabel(fmt_num(vs))
                    v_lbl.setToolTip("总播放 / 曝光")
                    v_lbl.setStyleSheet(f"color:{t['accent']};font-size:20px;font-weight:800;")
                elif lk > 0:
                    v_lbl = QLabel(f"赞 {fmt_num(lk)}")
                    v_lbl.setToolTip("首页未展示总播放，已同步获赞数（可点「录入/校准」补充播放量）")
                    v_lbl.setStyleSheet(f"color:{t['text_sub']};font-size:13px;font-weight:700;")
                elif fs > 0:
                    v_lbl = QLabel(f"粉 {fmt_num(fs)}")
                    v_lbl.setToolTip("首页未展示总播放，已同步粉丝数（可点「录入/校准」补充播放量）")
                    v_lbl.setStyleSheet(f"color:{t['text_sub']};font-size:13px;font-weight:700;")
                else:
                    v_lbl = QLabel("待校准")
                    v_lbl.setToolTip("未能自动读出播放量，请进入平台创作者首页后再同步或手动录入")
                    v_lbl.setStyleSheet(f"color:{t['text_muted']};font-size:12px;font-weight:600;")
                lh.addWidget(v_lbl)

                go_btn = QPushButton("进入", objectName="miniPrimaryBtn")
                go_btn.setCursor(Qt.PointingHandCursor)
                go_btn.clicked.connect(lambda _=False, _pid=pid: self.request_jump_platform.emit(_pid, "home"))
                lh.addWidget(go_btn)
                self.plat_table_layout.addWidget(line)

        if unsynced_list:
            lbl_u = QLabel(f"待接入 / 快捷直达（{len(unsynced_list)} 个平台）", objectName="sectionLabel")
            lbl_u.setContentsMargins(0, 6 if synced_list else 0, 0, 0)
            self.plat_table_layout.addWidget(lbl_u)
            qgrid = QGridLayout()
            qgrid.setSpacing(7)
            for idx, pid in enumerate(unsynced_list):
                p = self.plat_map[pid]
                tag = " · 海外" if p.get("region") == "overseas" else ""
                chip = QPushButton(f" {p['name']}{tag}", objectName="quickPlatChip")
                chip.setIcon(icons.platform_pixmap(pid, 18))
                chip.setIconSize(QSize(18, 18))
                chip.setCursor(Qt.PointingHandCursor)
                chip.setToolTip(f"前往 {p['name']} ({p['sub']})")
                chip.clicked.connect(lambda _=False, _pid=pid: self.request_jump_platform.emit(_pid, "home"))
                qgrid.addWidget(chip, idx // 2, idx % 2)
            self.plat_table_layout.addLayout(qgrid)

        # ---- 渲染近期稿件表现排行（#1 爆款焦点卡 + #2~#7 紧凑次级列表） ----
        self._clear_layout(self.vid_list_layout)
        all_videos = []
        for _, aname, _, pid, m in rows:
            for v in m.get("videos", []):
                vv = dict(v)
                vv["_pid"] = pid
                vv["_acc"] = aname
                all_videos.append(vv)

        all_videos.sort(key=lambda x: int(x.get("views", 0)), reverse=True)
        if not all_videos:
            empty = QLabel("暂无单条稿件明细。\n打开 B站创作中心 后点击右上角「同步实时数据」即可自动拉取最近 10 条视频表现。")
            empty.setWordWrap(True)
            empty.setStyleSheet(f"color:{t['text_muted']};font-size:12px;padding:18px 8px;")
            self.vid_list_layout.addWidget(empty)
        else:
            med_v = statistics.median([int(x.get("views", 0)) for x in all_videos]) or 1
            for idx, v in enumerate(all_videos[:8]):
                is_top = (idx == 0)
                is_viral = int(v.get("views", 0)) >= med_v * 2.5

                if is_top:
                    # TOP 1 爆款聚焦大卡
                    hero = QWidget(objectName="viralHeroRow")
                    hh = QHBoxLayout(hero)
                    hh.setContentsMargins(14, 13, 16, 13)
                    hh.setSpacing(12)

                    left_v = QVBoxLayout()
                    left_v.setSpacing(5)
                    top_tags = QHBoxLayout()
                    top_tags.setSpacing(6)
                    b_top = QLabel("TOP 1 爆款标杆" if is_viral else "TOP 1 最高播放")
                    b_top.setStyleSheet(
                        f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {t['cta_l']},stop:1 {t['cta_r']});"
                        "color:#FFFFFF;border-radius:5px;padding:2px 8px;font-size:10px;font-weight:700;"
                    )
                    top_tags.addWidget(b_top)
                    if is_viral and med_v > 0:
                        mul = QLabel(f"{int(v['views']) / med_v:.1f}× 均值")
                        mul.setStyleSheet(
                            f"background:{t['badge_bg']};color:{t['badge_fg']};"
                            "border-radius:5px;padding:2px 7px;font-size:10px;font-weight:700;"
                        )
                        top_tags.addWidget(mul)
                    top_tags.addStretch(1)
                    left_v.addLayout(top_tags)

                    t_lbl = QLabel(v.get("title", "未命名稿件"))
                    t_lbl.setWordWrap(True)
                    t_lbl.setStyleSheet(f"color:{t['text_bright']};font-size:14px;font-weight:700;")
                    left_v.addWidget(t_lbl)

                    pname_v = self.plat_map.get(v.get("_pid", ""), {}).get("name", "")
                    meta = (
                        f"{pname_v + '  ·  ' if pname_v else ''}{v.get('pub_time', '')}   ·   "
                        f"赞 {v.get('likes',0)}  /  藏 {v.get('favs',0)}  /  "
                        f"评 {v.get('comments',0)}  /  弹 {v.get('danmaku',0)}"
                    )
                    m_lbl = QLabel(meta)
                    m_lbl.setStyleSheet(f"color:{t['text_sub']};font-size:11px;")
                    left_v.addWidget(m_lbl)
                    hh.addLayout(left_v, 1)

                    vw = QLabel(f"{fmt_num(v.get('views', 0))}")
                    vw.setStyleSheet(f"color:{t['accent']};font-size:28px;font-weight:800;")
                    hh.addWidget(vw, 0, Qt.AlignVCenter)
                    self.vid_list_layout.addWidget(hero)
                    continue

                # #2 ~ #8 紧凑次级行
                row = QWidget(objectName="dashRow")
                rh = QHBoxLayout(row)
                rh.setContentsMargins(10, 7, 12, 7)
                rh.setSpacing(10)

                rank = QLabel(f"{idx + 1}")
                rank.setFixedSize(20, 20)
                rank.setAlignment(Qt.AlignCenter)
                rank.setStyleSheet(
                    f"background:{t['hover_bg']};color:{t['text_muted']};border-radius:5px;font-size:11px;font-weight:700;"
                )
                rh.addWidget(rank)

                vc = QVBoxLayout()
                vc.setSpacing(1)
                t_lbl = QLabel(v.get("title", "未命名稿件"))
                t_lbl.setStyleSheet(f"color:{t['text']};font-size:12px;font-weight:600;")
                t_lbl.setMaximumWidth(400)
                vc.addWidget(t_lbl)

                pname_v = self.plat_map.get(v.get("_pid", ""), {}).get("name", "")
                meta = (
                    f"{pname_v + '  ·  ' if pname_v else ''}{v.get('pub_time', '')}  ·  "
                    f"赞 {v.get('likes',0)} / 藏 {v.get('favs',0)} / 评 {v.get('comments',0)}"
                )
                m_lbl = QLabel(meta)
                m_lbl.setStyleSheet(f"color:{t['text_muted']};font-size:10px;")
                vc.addWidget(m_lbl)
                rh.addLayout(vc, 1)

                vw = QLabel(f"{fmt_num(v.get('views', 0))}")
                vw.setStyleSheet(f"color:{t['text_sub']};font-size:13px;font-weight:700;")
                rh.addWidget(vw)
                self.vid_list_layout.addWidget(row)

    # ------------------------------------------------------------ 选题参考库渲染与操作
    def _render_topics(self):
        topics = self.store.data.get("topics", [])
        self.tab_topics_btn.setText(f"选题参考库 ({len(topics)})")

        for k, b in self.filter_btns.items():
            b.setProperty("active", "true" if k == self.topic_filter else "false")
            b.style().unpolish(b)
            b.style().polish(b)

        self._clear_layout(self.topics_grid)

        filtered = []
        for t in topics:
            if self.topic_filter != "all" and t.get("status") != self.topic_filter:
                continue
            if self.topic_search:
                hay = " ".join([
                    t.get("title", ""), t.get("tag", ""),
                    t.get("hook_3s", ""), t.get("notes", ""),
                    " ".join(t.get("platforms", [])),
                ]).lower()
                if self.topic_search not in hay:
                    continue
            filtered.append(t)

        status_meta = {
            "idea": ("💡 灵感池", "#60A5FA", "rgba(59,130,246,0.14)"),
            "wip": ("🎬 制作中", "#F59E0B", "rgba(245,158,11,0.14)"),
            "done": ("🚀 已发布", "#34D399", "rgba(16,185,129,0.14)"),
        }

        if not filtered:
            lb = QLabel("当前筛选下暂无选题，点击右上角「新建选题」添加你的下一条爆款灵感。")
            lb.setStyleSheet("color:#64748B;font-size:13px;padding:30px;")
            self.topics_grid.addWidget(lb, 0, 0)
            return

        for idx, t in enumerate(filtered):
            tid = t["id"]
            card = QWidget(objectName="topicCard")
            cv = QVBoxLayout(card)
            cv.setContentsMargins(16, 14, 16, 14)
            cv.setSpacing(9)

            # 顶部标签 + 状态切换
            top = QHBoxLayout()
            tcol = t.get("tag_color", "#3B82F6")
            tag = QLabel(t.get("tag", "选题"))
            tag.setStyleSheet(
                f"background:rgba(59,130,246,0.14);color:{tcol};"
                f"border:1px solid {tcol};border-radius:6px;padding:1px 8px;font-size:11px;font-weight:700;"
            )
            st_lbl, st_fg, st_bg = status_meta.get(t.get("status", "idea"), status_meta["idea"])
            st_btn = QPushButton(st_lbl)
            st_btn.setCursor(Qt.PointingHandCursor)
            st_btn.setToolTip("点击流转状态：灵感池 → 制作中 → 已发布")
            st_btn.setStyleSheet(
                f"QPushButton{{background:{st_bg};color:{st_fg};border:none;"
                "border-radius:6px;padding:3px 9px;font-size:11px;font-weight:600;}"
                "QPushButton:hover{opacity:0.85;}"
            )
            st_btn.clicked.connect(lambda _=False, _id=tid: self._cycle_topic_status(_id))
            top.addWidget(tag)
            top.addStretch(1)
            top.addWidget(st_btn)
            cv.addLayout(top)

            # 标题
            th = get_theme(self.theme_id)
            ttl = QLabel(t.get("title", ""))
            ttl.setWordWrap(True)
            ttl.setStyleSheet(f"color:{th['text_bright']};font-size:14px;font-weight:700;line-height:1.35;")
            cv.addWidget(ttl)

            # 前3秒钩子 & 评论指令
            if t.get("hook_3s"):
                hk = QLabel(f"🎯 3秒钩子：{t['hook_3s']}")
                hk.setWordWrap(True)
                hk.setStyleSheet(
                    f"background:{th['row_bg']};color:{th['text']};border:1px solid {th['border']};"
                    "border-radius:8px;padding:6px 9px;font-size:12px;"
                )
                cv.addWidget(hk)

            if t.get("comment_cta"):
                ct = QLabel(f"💬 互动指令：{t['comment_cta']}")
                ct.setWordWrap(True)
                ct.setStyleSheet(f"color:{th['text_sub']};font-size:12px;")
                cv.addWidget(ct)

            if t.get("notes"):
                nt = QLabel(t["notes"])
                nt.setWordWrap(True)
                nt.setStyleSheet(f"color:{th['text_muted']};font-size:11px;")
                cv.addWidget(nt)

            cv.addStretch(1)

            # 底部平台图标 + 操作按钮
            bot = QHBoxLayout()
            bot.setSpacing(6)
            t_plats = t.get("platforms", ["bilibili"])
            for pid in t_plats[:5]:
                pi = QLabel()
                pi.setFixedSize(20, 20)
                pi.setPixmap(icons.platform_pixmap(pid, 20))
                pi.setToolTip(self.plat_map.get(pid, {}).get("name", pid))
                bot.addWidget(pi)
            bot.addStretch(1)

            btn_cp = QPushButton("复制标题", objectName="miniLinkBtn")
            btn_cp.setCursor(Qt.PointingHandCursor)
            btn_cp.clicked.connect(lambda _=False, _t=t.get("title", ""), _b=btn_cp: self._copy_title(_t, _b))

            btn_ed = QPushButton("编辑", objectName="miniLinkBtn")
            btn_ed.setCursor(Qt.PointingHandCursor)
            btn_ed.clicked.connect(lambda _=False, _id=tid: self.edit_topic_dialog(_id))

            btn_dl = QPushButton("删除", objectName="miniDangerBtn")
            btn_dl.setCursor(Qt.PointingHandCursor)
            btn_dl.clicked.connect(lambda _=False, _id=tid: self.delete_topic(_id))

            first_pid = t_plats[0] if t_plats else "bilibili"
            btn_pub = QPushButton("去发布", objectName="miniPrimaryBtn")
            btn_pub.setIcon(icons.ui_icon("publish", "#FFFFFF", 12))
            btn_pub.setIconSize(QSize(12, 12))
            btn_pub.setCursor(Qt.PointingHandCursor)
            btn_pub.setToolTip(f"复制标题并直达「{self.plat_map.get(first_pid, {}).get('name', first_pid)}」发布页")
            btn_pub.clicked.connect(lambda _=False, _pid=first_pid, _t=t.get("title", ""): self._publish_topic(_pid, _t))

            bot.addWidget(btn_cp)
            bot.addWidget(btn_ed)
            bot.addWidget(btn_dl)
            bot.addWidget(btn_pub)
            cv.addLayout(bot)

            self.topics_grid.addWidget(card, idx // 2, idx % 2)

    def _copy_title(self, title: str, btn: QPushButton):
        QApplication.clipboard().setText(title)
        btn.setText("已复制 ✓")
        QTimer.singleShot(1400, lambda b=btn: b.setText("复制标题"))

    def _publish_topic(self, pid: str, title: str):
        QApplication.clipboard().setText(title)
        self.request_jump_platform.emit(pid, "publish")

    def _cycle_topic_status(self, tid: str):
        order = ["idea", "wip", "done"]
        for t in self.store.data["topics"]:
            if t["id"] == tid:
                nxt = order[(order.index(t.get("status", "idea")) + 1) % len(order)]
                t["status"] = nxt
                break
        self.store.save()
        self._render_topics()

    def add_topic_dialog(self):
        dlg = TopicEditDialog(self.platforms, None, self)
        if dlg.exec() != QDialog.Accepted:
            return
        self.store.data["topics"].insert(0, dlg.result_topic())
        self.store.save()
        self._render_topics()

    def edit_topic_dialog(self, tid: str):
        cur = next((t for t in self.store.data["topics"] if t["id"] == tid), None)
        if not cur:
            return
        dlg = TopicEditDialog(self.platforms, cur, self)
        if dlg.exec() != QDialog.Accepted:
            return
        updated = dlg.result_topic(existing_id=tid)
        for i, t in enumerate(self.store.data["topics"]):
            if t["id"] == tid:
                self.store.data["topics"][i] = updated
                break
        self.store.save()
        self._render_topics()

    def delete_topic(self, tid: str):
        r = QMessageBox.question(
            self, "删除选题", "确定删除这条选题记录？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if r != QMessageBox.Yes:
            return
        self.store.data["topics"] = [t for t in self.store.data["topics"] if t["id"] != tid]
        self.store.save()
        self._render_topics()

    def open_manual_dialog(self):
        cur_metrics = self.store.data["metrics"].get(self.cur_acc, {})
        default_pid = "bilibili" if "bilibili" in cur_metrics else self.platforms[0]["id"]
        dlg = MetricEditDialog(self.platforms, default_pid, cur_metrics.get(default_pid, {}), self)
        if dlg.exec() != QDialog.Accepted:
            return
        pid, payload = dlg.result_payload()
        self.store.update_metric(self.cur_acc, pid, payload)
        self.refresh(self.cur_acc, self.accounts)
        self.set_sync_status(f"已更新 {self.plat_map[pid]['name']} 数据")
