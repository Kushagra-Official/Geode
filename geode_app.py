#!/usr/bin/env python3
"""
Geode — Open-Source Local AI Workspace & Developer IDE
======================================================
Single-file, zero-dependency Python 3 server + full HTML/CSS/JS frontend.

License: MIT
Copyright (c) 2026 Geode Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.

Quick Start:
    python geode_app.py
    python geode_app.py --port 8765 --workspace ./my-project --no-browser
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WORKSPACE_ROOT = Path.cwd().resolve()
ALLOW_SHELL = True

HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Geode</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;450;500;600;700&family=JetBrains+Mono:wght@400;500&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,500;0,8..60,600;1,8..60,400&display=swap" rel="stylesheet" />
<script src="https://js.puter.com/v2/"></script>
<style>
  :root {
    --bg-main: #191919;
    --bg-sidebar: #20201F;
    --bg-new-btn: #383836;
    --bg-new-btn-hover: #424240;
    --bg-composer: #2B2B2A;
    --bg-toggle-track: #232322;
    --bg-toggle-active: #5E5E5B;
    --bg-surface: #252524;
    --bg-surface-hover: #2C2C2A;
    --bg-active: #323230;
    --border-sidebar: rgba(255, 255, 255, 0.065);
    --border-composer: rgba(255, 255, 255, 0.115);
    --border-strong: rgba(255, 255, 255, 0.18);
    --text-primary: #F0EFEA;
    --text-secondary: #A6A5A0;
    --text-muted: #84837E;
    --accent: #D97757;
    --accent-hover: #E58667;
    --ghost-violet: #A78BFA;
    --sidebar-w: 256px;
    --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --font-serif: 'Source Serif 4', Georgia, serif;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    height: 100%; width: 100%;
    background: var(--bg-main); color: var(--text-primary);
    font-family: var(--font-sans); font-size: 14px;
    overflow: hidden; -webkit-font-smoothing: antialiased;
  }

  ::-webkit-scrollbar { width: 5px; height: 5px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: #636360; border-radius: 999px; }
  ::-webkit-scrollbar-thumb:hover { background: #7D7D79; }

  .app { display: flex; width: 100vw; height: 100vh; overflow: hidden; }

  /* ==================== SIDEBAR ==================== */
  .sidebar {
    width: var(--sidebar-w); min-width: var(--sidebar-w);
    background: var(--bg-sidebar);
    border-right: 1px solid var(--border-sidebar);
    display: flex; flex-direction: column;
    transition: width 0.2s cubic-bezier(0.22,1,0.36,1), min-width 0.2s cubic-bezier(0.22,1,0.36,1), transform 0.2s ease;
    user-select: none; z-index: 50;
  }
  .sidebar.collapsed { width: 0; min-width: 0; overflow: hidden; border-right: none; }

  .sidebar-header { display: flex; align-items: center; gap: 10px; padding: 13px 14px 12px; }
  .sidebar-toggle-btn {
    width: 26px; height: 26px; border-radius: 6px;
    background: transparent; border: none; color: #B4B4B0;
    display: flex; align-items: center; justify-content: center; cursor: pointer;
    transition: background 0.14s, color 0.14s;
  }
  .sidebar-toggle-btn:hover { background: var(--bg-surface-hover); color: #fff; }
  .brand-wordmark {
    font-family: var(--font-serif); font-size: 22px; font-weight: 600;
    letter-spacing: -0.02em; color: #F2F1EC; cursor: pointer; line-height: 1;
  }

  .sidebar-nav { padding: 3px 9px 2px; display: flex; flex-direction: column; gap: 2px; }
  .nav-btn {
    display: flex; align-items: center; gap: 11px;
    width: 100%; height: 35px; padding: 0 11px; border-radius: 9px;
    border: none; background: transparent; color: #ECEBE6;
    font-family: var(--font-sans); font-size: 13.5px; font-weight: 450;
    cursor: pointer; text-align: left; transition: background 0.12s;
  }
  .nav-btn:hover { background: var(--bg-surface-hover); }
  .nav-btn.active { background: var(--bg-active); color: #fff; font-weight: 500; }
  .nav-btn.new-btn { height: 38px; background: var(--bg-new-btn); margin-bottom: 5px; color: #F4F3EE; font-weight: 500; }
  .nav-btn.new-btn:hover { background: var(--bg-new-btn-hover); }
  .nav-btn svg { width: 16px; height: 16px; stroke: currentColor; flex-shrink: 0; opacity: 0.9; }
  .beta-badge { font-size: 11px; font-weight: 500; color: #A6A5A0; background: #2C2C2A; padding: 1px 7px; border-radius: 6px; margin-left: 2px; }

  .chats-head { display: flex; align-items: center; justify-content: space-between; padding: 20px 15px 8px; font-size: 12.5px; font-weight: 500; color: #D8D7D2; }
  .chats-head-btn { display: flex; align-items: center; gap: 4px; background: none; border: none; color: inherit; font: inherit; cursor: pointer; }
  .chats-filter-btn { background: none; border: none; color: #B5B4AE; cursor: pointer; padding: 3px; border-radius: 6px; display: flex; }
  .chats-filter-btn:hover { background: var(--bg-surface-hover); color: #fff; }

  .chat-list { flex: 1; overflow-y: auto; padding: 2px 9px 10px; display: flex; flex-direction: column; gap: 3px; }
  .chat-item { display: flex; align-items: center; gap: 11px; height: 34px; padding: 0 8px 0 11px; border-radius: 8px; cursor: pointer; color: #ECEBE6; font-size: 13.5px; transition: background 0.12s; }
  .chat-item:hover { background: var(--bg-surface-hover); }
  .chat-item.active { background: var(--bg-active); color: #fff; }
  .chat-dot { width: 5px; height: 5px; border-radius: 50%; border: 1px solid #666662; flex-shrink: 0; }
  .chat-item.active .chat-dot { border-color: var(--accent); background: var(--accent); }
  .chat-title-text { flex: 1; white-space: nowrap; overflow: hidden; -webkit-mask-image: linear-gradient(to right, #000 84%, transparent 100%); mask-image: linear-gradient(to right, #000 84%, transparent 100%); }
  .chat-del-btn { opacity: 0; background: none; border: none; color: var(--text-muted); cursor: pointer; padding: 2px 5px; border-radius: 5px; font-size: 11px; flex-shrink: 0; }
  .chat-item:hover .chat-del-btn { opacity: 1; }
  .chat-del-btn:hover { color: #ff7b7b; background: rgba(255,107,107,0.14); }

  .sidebar-footer { border-top: 1px solid var(--border-sidebar); padding: 10px 12px; display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .profile-btn { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; background: none; border: none; color: var(--text-primary); padding: 5px 6px; border-radius: 8px; cursor: pointer; text-align: left; }
  .profile-btn:hover { background: var(--bg-surface-hover); }
  .avatar-badge { width: 24px; height: 24px; border-radius: 50%; background: #1B6E47; color: #E2FBE9; font-size: 11.5px; font-weight: 600; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .profile-text { display: flex; align-items: center; gap: 5px; font-size: 13.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .desktop-icon-btn { width: 30px; height: 30px; border-radius: 7px; border: none; background: transparent; color: #D2D2CE; display: flex; align-items: center; justify-content: center; cursor: pointer; }
  .desktop-icon-btn:hover { background: var(--bg-surface-hover); color: #fff; }

  /* ==================== MAIN SHELL ==================== */
  .main { flex: 1; display: flex; flex-direction: column; min-width: 0; height: 100vh; background: var(--bg-main); position: relative; }
  .topbar { height: 52px; padding: 0 18px; flex-shrink: 0; display: flex; align-items: center; justify-content: space-between; position: relative; z-index: 20; }
  .reopen-btn { display: none; width: 30px; height: 30px; border-radius: 7px; background: transparent; border: none; color: var(--text-secondary); align-items: center; justify-content: center; cursor: pointer; }
  .reopen-btn:hover { background: var(--bg-surface-hover); color: #fff; }
  .sidebar.collapsed ~ .main .reopen-btn { display: flex; }

  .ghost-btn { width: 34px; height: 34px; border-radius: 8px; border: 1px solid transparent; background: transparent; color: #D4D3CE; display: flex; align-items: center; justify-content: center; cursor: pointer; transition: all 0.14s; }
  .ghost-btn:hover { background: var(--bg-surface-hover); color: #fff; }
  .ghost-btn.active { background: rgba(167,139,250,0.16); border-color: rgba(167,139,250,0.45); color: var(--ghost-violet); }

  .temp-banner { display: none; align-items: center; justify-content: center; gap: 12px; padding: 7px 16px; background: rgba(167,139,250,0.11); border-bottom: 1px solid rgba(167,139,250,0.22); color: #DDD6FE; font-size: 12.5px; }
  .temp-banner.show { display: flex; }
  .temp-banner button { background: rgba(255,255,255,0.12); border: none; color: #fff; padding: 3px 9px; border-radius: 6px; font-size: 11.5px; cursor: pointer; }

  /* ==================== VIEWS ==================== */
  .view { flex: 1; display: none; flex-direction: column; min-height: 0; overflow: hidden; }
  .view.active { display: flex; }

  /* ==================== CHAT VIEW ==================== */
  .chat-stage { flex: 1; display: flex; flex-direction: column; min-height: 0; position: relative; }
  .chat-stage.is-welcome { justify-content: center; align-items: center; padding: 0 20px 84px; }
  .chat-scroll { flex: 1; width: 100%; overflow-y: auto; padding: 12px 20px 28px; display: none; }
  .chat-stage:not(.is-welcome) .chat-scroll { display: block; }

  .welcome-row { display: flex; align-items: center; justify-content: center; gap: 13px; margin-bottom: 30px; text-align: center; }
  .chat-stage:not(.is-welcome) .welcome-row { display: none; }

  .starburst-logo { width: 38px; height: 38px; flex-shrink: 0; }
  .starburst-logo.spin { animation: spinStar 2.2s cubic-bezier(0.45,0.05,0.55,0.95) infinite; }
  @keyframes spinStar { 0% { transform: rotate(0deg) scale(1); } 50% { transform: rotate(180deg) scale(1.06); } 100% { transform: rotate(360deg) scale(1); } }

  .welcome-heading { font-family: var(--font-serif); font-size: 42px; font-weight: 400; letter-spacing: -0.022em; color: #F2F1EC; line-height: 1.12; }

  .typing-caret { display: inline-block; width: 7px; height: 15px; margin-left: 3px; background: var(--accent); border-radius: 2px; vertical-align: -2px; animation: caretPulse 0.85s ease-in-out infinite; box-shadow: 0 0 8px rgba(217,119,87,0.55); }
  @keyframes caretPulse { 0%, 100% { opacity: 1; transform: scaleY(1); } 50% { opacity: 0.25; transform: scaleY(0.85); } }
  .thinking-dots { display: inline-flex; align-items: center; gap: 5px; color: var(--text-secondary); font-size: 13.5px; }
  .thinking-dots span { width: 5px; height: 5px; border-radius: 50%; background: var(--accent); animation: dotBounce 1.2s ease-in-out infinite; }
  .thinking-dots span:nth-child(2) { animation-delay: 0.16s; }
  .thinking-dots span:nth-child(3) { animation-delay: 0.32s; }
  @keyframes dotBounce { 0%, 80%, 100% { opacity: 0.25; transform: translateY(0); } 40% { opacity: 1; transform: translateY(-3px); } }

  .messages-col { max-width: 720px; width: 100%; margin: 0 auto; display: flex; flex-direction: column; gap: 22px; }
  .msg-row { display: flex; flex-direction: column; animation: msgFadeIn 0.2s ease-out; }
  @keyframes msgFadeIn { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; transform: translateY(0); } }
  .msg-row.user { align-items: flex-end; }
  .msg-user-bubble { background: #2B2B2A; border: 1px solid var(--border-sidebar); padding: 10px 15px; border-radius: 15px; max-width: 82%; line-height: 1.55; white-space: pre-wrap; word-break: break-word; color: #F2F1EC; }
  .msg-ai-wrap { display: flex; gap: 12px; align-items: flex-start; }
  .msg-ai-content { flex: 1; min-width: 0; font-size: 14.5px; line-height: 1.68; color: #EAE9E4; }
  .msg-ai-content p { margin-bottom: 10px; }
  .msg-ai-content p:last-child { margin-bottom: 0; }
  .msg-ai-content pre { background: #131312; border: 1px solid var(--border-sidebar); border-radius: 10px; margin: 10px 0; overflow: hidden; }
  .code-bar { display: flex; align-items: center; justify-content: space-between; padding: 6px 12px; background: #1E1E1D; border-bottom: 1px solid var(--border-sidebar); font-family: var(--font-mono); font-size: 11.5px; color: var(--text-secondary); }
  .code-bar-actions { display: flex; gap: 6px; }
  .mini-btn { background: rgba(255,255,255,0.08); border: none; color: #ECEBE6; padding: 3px 8px; border-radius: 5px; font-size: 11px; cursor: pointer; }
  .mini-btn:hover { background: rgba(255,255,255,0.16); }
  .msg-ai-content pre code { display: block; padding: 12px; overflow-x: auto; font-family: var(--font-mono); font-size: 12.5px; line-height: 1.55; }
  .msg-ai-content code.inline { background: rgba(255,255,255,0.09); padding: 1px 5px; border-radius: 5px; font-family: var(--font-mono); font-size: 12.5px; }
  .msg-footer { margin-top: 6px; font-size: 11.5px; color: var(--text-muted); }

  .gen-img-card { margin: 10px 0; background: #151514; border: 1px solid var(--border-composer); border-radius: 12px; overflow: hidden; max-width: 520px; }
  .gen-img-card img { width: 100%; display: block; background: #111; min-height: 220px; object-fit: cover; }
  .gen-img-bar { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 8px 12px; font-size: 12px; color: var(--text-secondary); border-top: 1px solid var(--border-sidebar); }

  /* COWORK PANEL */
  .cowork-panel { display: none; width: 100%; max-width: 696px; margin: 0 auto 10px; background: #242423; border: 1px solid var(--border-composer); border-radius: 14px; padding: 11px 14px; }
  .cowork-panel.show { display: block; }
  .cowork-panel-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .cowork-path { flex: 1; min-width: 180px; background: #191918; border: 1px solid var(--border-sidebar); color: var(--text-primary); padding: 6px 10px; border-radius: 8px; font-family: var(--font-mono); font-size: 12px; outline: none; }
  .cowork-log { margin-top: 8px; font-size: 12px; color: var(--text-secondary); display: flex; flex-direction: column; gap: 4px; }

  /* COMPOSER */
  .composer-wrap { width: 100%; max-width: 696px; margin: 0 auto; flex-shrink: 0; }
  .chat-stage:not(.is-welcome) .composer-wrap { padding: 0 20px 18px; max-width: 760px; }
  .composer-card {
    background: var(--bg-composer); border: 1px solid var(--border-composer);
    border-radius: 18px; padding: 16px 16px 12px; min-height: 118px;
    display: flex; flex-direction: column; justify-content: space-between;
    box-shadow: 0 6px 28px rgba(0, 0, 0, 0.28); transition: border-color 0.14s;
  }
  .composer-card:focus-within { border-color: rgba(255, 255, 255, 0.22); }

  .chips-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
  .chips-bar:empty { display: none; }
  .chip { display: inline-flex; align-items: center; gap: 5px; background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.1); color: #D5D4CE; font-size: 11.5px; padding: 2px 8px; border-radius: 999px; }
  .chip.img-chip { background: rgba(217,119,87,0.16); border-color: rgba(217,119,87,0.4); color: #F5B8A3; }
  .chip button { background: none; border: none; color: inherit; cursor: pointer; font-size: 11px; }

  .composer-input { width: 100%; background: transparent; border: none; outline: none; resize: none; color: var(--text-primary); font-family: var(--font-sans); font-size: 15px; line-height: 1.5; min-height: 36px; max-height: 200px; }
  .composer-input::placeholder { color: #8C8C87; }

  .composer-bottom { display: flex; align-items: center; justify-content: space-between; margin-top: 12px; gap: 8px; flex-wrap: wrap; }
  .composer-left, .composer-right { display: flex; align-items: center; gap: 8px; }

  .tool-icon-btn { width: 30px; height: 30px; border-radius: 8px; border: none; background: transparent; color: #DADAD5; display: flex; align-items: center; justify-content: center; cursor: pointer; transition: all 0.12s; }
  .tool-icon-btn:hover { background: rgba(255,255,255,0.08); color: #fff; }
  .tool-icon-btn.recording { color: #ff6b6b; background: rgba(255,107,107,0.15); }

  .mode-switch { display: inline-flex; align-items: center; background: var(--bg-toggle-track); border-radius: 10px; padding: 3px; border: 1px solid rgba(255,255,255,0.05); }
  .mode-pill { padding: 5px 13px; border-radius: 7px; border: none; background: transparent; color: #C8C8C2; font-family: var(--font-sans); font-size: 13.5px; font-weight: 500; cursor: pointer; transition: all 0.14s; }
  .mode-pill.active { background: var(--bg-toggle-active); color: #FFFFFF; }

  .model-btn { display: inline-flex; align-items: center; gap: 7px; padding: 5px 8px; border-radius: 8px; border: none; background: transparent; color: #F0EFEA; font-family: var(--font-sans); font-size: 13.5px; font-weight: 500; cursor: pointer; }
  .model-btn:hover { background: rgba(255,255,255,0.07); }
  .effort-tag { color: #9C9B96; font-weight: 400; }

  .send-circle { width: 30px; height: 30px; border-radius: 8px; border: none; background: var(--accent); color: #fff; display: none; align-items: center; justify-content: center; cursor: pointer; }
  .send-circle.show { display: flex; }
  .send-circle:hover { background: var(--accent-hover); }
  .stop-circle { width: 30px; height: 30px; border-radius: 8px; border: none; background: #DC2626; color: #fff; display: none; align-items: center; justify-content: center; cursor: pointer; }
  .stop-circle.show { display: flex; }

  /* ==================== DROPDOWNS ==================== */
  .model-menu, .pop-menu { position: fixed; width: 305px; background: #262624; border: 1px solid var(--border-strong); border-radius: 13px; padding: 6px; box-shadow: 0 16px 48px rgba(0,0,0,0.6); z-index: 260; display: none; max-height: 78vh; overflow-y: auto; }
  .pop-menu { width: 225px; }
  .model-menu.open, .pop-menu.open { display: block; }
  .menu-sec { font-size: 10.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); padding: 6px 9px 4px; }
  .menu-opt { width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 7px 9px; border-radius: 8px; border: none; background: transparent; color: var(--text-primary); cursor: pointer; text-align: left; font-family: var(--font-sans); font-size: 13px; }
  .menu-opt:hover { background: var(--bg-surface-hover); }
  .menu-opt.selected { background: rgba(217,119,87,0.15); }
  .menu-opt-name { font-size: 13px; font-weight: 500; display: block; }
  .menu-opt-sub { font-size: 11px; color: var(--text-secondary); display: block; margin-top: 1px; }
  .cost-tag { font-size: 10px; padding: 2px 6px; border-radius: 5px; background: rgba(134,239,172,0.12); color: #86EFAC; flex-shrink: 0; }
  .menu-div { height: 1px; background: var(--border-sidebar); margin: 5px 0; }
  .effort-grid { display: flex; gap: 4px; padding: 4px 6px; }
  .effort-btn { flex: 1; padding: 5px; border-radius: 7px; border: 1px solid var(--border-sidebar); background: transparent; color: var(--text-secondary); font-size: 12px; cursor: pointer; }
  .effort-btn.active { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 500; }

  /* ==================== SHARED PAGES ==================== */
  .page-scroll { flex: 1; overflow-y: auto; padding: 24px 40px 64px; }
  .page-inner { max-width: 1060px; margin: 0 auto; }
  .page-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 22px; gap: 12px; flex-wrap: wrap; }
  .page-h1 { font-family: var(--font-serif); font-size: 30px; font-weight: 500; color: #F1F0EB; }
  .btn-white { background: #F0EFEA; color: #1A1A18; border: none; padding: 8px 15px; border-radius: 8px; font-size: 13px; font-weight: 600; cursor: pointer; }
  .btn-white:hover { background: #fff; }
  .btn-dark { background: #333330; color: #ECEBE6; border: 1px solid var(--border-sidebar); padding: 8px 14px; border-radius: 8px; font-size: 13px; font-weight: 500; cursor: pointer; }
  .btn-dark:hover { background: #3E3E3A; }
  .btn-accent { background: var(--accent); color: #fff; border: none; padding: 8px 14px; border-radius: 8px; font-size: 13px; font-weight: 500; cursor: pointer; }
  .btn-accent:hover { background: var(--accent-hover); }

  /* PROJECTS & LIBRARY */
  .projects-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 110px 20px; }
  .projects-empty h3 { font-size: 17px; font-weight: 500; margin: 16px 0 8px; color: #F1F0EB; }
  .projects-empty p { font-size: 13.5px; color: var(--text-secondary); max-width: 340px; line-height: 1.5; margin-bottom: 18px; }
  .cards-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
  .cards-list { display: flex; flex-direction: column; gap: 8px; }
  .surface-card { background: #242422; border: 1px solid var(--border-sidebar); border-radius: 14px; padding: 14px; cursor: pointer; transition: border-color 0.14s, transform 0.14s; }
  .surface-card:hover { border-color: var(--border-strong); transform: translateY(-1px); }

  .lib-bar { display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--border-sidebar); margin-bottom: 20px; gap: 12px; flex-wrap: wrap; }
  .lib-tabs { display: flex; gap: 22px; }
  .lib-tab { background: none; border: none; color: var(--text-secondary); padding: 0 0 10px; font-size: 14px; font-weight: 500; cursor: pointer; border-bottom: 2px solid transparent; }
  .lib-tab.active { color: #fff; border-bottom-color: #fff; }
  .lib-controls { display: flex; align-items: center; gap: 10px; padding-bottom: 8px; font-size: 13px; color: var(--text-secondary); }
  .lib-select { background: transparent; border: 1px solid transparent; color: var(--text-secondary); padding: 4px 8px; border-radius: 7px; font-size: 13px; cursor: pointer; outline: none; }
  .lib-select:hover { background: var(--bg-surface-hover); color: #fff; }
  .lib-select option { background: #242422; color: #ECEBE6; }
  .search-pill { display: flex; align-items: center; gap: 8px; background: #262624; border: 1px solid var(--border-sidebar); border-radius: 9px; padding: 6px 11px; min-width: 240px; }
  .search-pill input { background: transparent; border: none; outline: none; color: var(--text-primary); font-size: 13px; flex: 1; }
  .kbd { font-size: 10.5px; color: var(--text-muted); border: 1px solid var(--border-composer); padding: 1px 5px; border-radius: 4px; }
  .tiles-row { display: grid; grid-template-columns: repeat(5, minmax(115px, 1fr)); gap: 14px; margin-bottom: 28px; }
  .tile-card { cursor: pointer; }
  .tile-visual { height: 92px; border-radius: 13px; display: flex; align-items: center; justify-content: center; margin-bottom: 7px; transition: transform 0.14s, box-shadow 0.14s; }
  .tile-card:hover .tile-visual { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(0,0,0,0.35); }
  .tile-label { font-size: 13px; color: #E4E3DE; font-weight: 450; }
  .artifact-card-box { background: #242422; border: 1px solid var(--border-sidebar); border-radius: 14px; padding: 14px 14px 0; overflow: hidden; cursor: pointer; transition: border-color 0.14s; }
  .artifact-card-box:hover { border-color: var(--border-strong); }
  .artifact-code-thumb { height: 155px; background: #141413; border: 1px solid rgba(255,255,255,0.06); border-bottom: none; border-radius: 9px 9px 0 0; padding: 14px; font-family: var(--font-mono); font-size: 11px; line-height: 1.5; color: #D5D4CE; overflow: hidden; white-space: pre-wrap; }
  .artifact-caption { padding: 10px 2px 14px; display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
  .list-row-item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 15px; background: #242422; border: 1px solid var(--border-sidebar); border-radius: 11px; cursor: pointer; transition: border-color 0.12s; }
  .list-row-item:hover { border-color: var(--border-strong); }

  /* GEODE CODE IDE */
  .cc-shell { flex: 1; display: flex; min-height: 0; overflow: hidden; border-top: 1px solid var(--border-sidebar); }
  .cc-left-rail { width: 245px; min-width: 245px; background: #1B1B1A; border-right: 1px solid var(--border-sidebar); display: flex; flex-direction: column; overflow: hidden; }
  .cc-rail-tabs { display: flex; border-bottom: 1px solid var(--border-sidebar); }
  .cc-rail-tab { flex: 1; padding: 9px 6px; border: none; background: transparent; color: var(--text-secondary); font-size: 12px; font-weight: 500; cursor: pointer; border-bottom: 2px solid transparent; }
  .cc-rail-tab.active { color: #fff; border-bottom-color: var(--accent); background: rgba(255,255,255,0.03); }
  .cc-rail-pane { flex: 1; display: none; flex-direction: column; min-height: 0; padding: 10px; overflow-y: auto; }
  .cc-rail-pane.active { display: flex; }
  .file-tree-item { display: flex; align-items: center; gap: 7px; padding: 5px 8px; border-radius: 6px; font-family: var(--font-mono); font-size: 12px; color: #D4D3CD; cursor: pointer; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .file-tree-item:hover { background: var(--bg-surface-hover); color: #fff; }
  .file-tree-item.active { background: rgba(217,119,87,0.16); color: #F7C2B0; }
  .cc-main { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .cc-header { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 8px 14px; background: #1D1D1C; border-bottom: 1px solid var(--border-sidebar); flex-wrap: wrap; }
  .cc-pane-toggles { display: flex; gap: 4px; background: #141413; padding: 3px; border-radius: 8px; border: 1px solid var(--border-sidebar); }
  .cc-tab-btn { padding: 4px 10px; border-radius: 6px; border: none; background: transparent; color: var(--text-secondary); font-size: 12px; font-weight: 500; cursor: pointer; }
  .cc-tab-btn.active { background: #383836; color: #fff; }
  .cc-workspace { flex: 1; display: grid; grid-template-columns: 370px 1fr; min-height: 0; }
  .cc-agent-col { display: flex; flex-direction: column; min-height: 0; border-right: 1px solid var(--border-sidebar); background: #1B1B1A; }
  .cc-agent-log { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 12px; font-size: 13px; }
  .cc-agent-msg { padding: 10px 12px; border-radius: 10px; line-height: 1.55; }
  .cc-agent-msg.user { background: #2B2B2A; align-self: flex-end; max-width: 92%; }
  .cc-agent-msg.ai { background: #232322; border: 1px solid var(--border-sidebar); }
  .cc-slash-bar { display: flex; gap: 5px; padding: 7px 10px 0; flex-wrap: wrap; }
  .slash-pill { font-family: var(--font-mono); font-size: 11px; padding: 2px 7px; border-radius: 5px; background: rgba(255,255,255,0.06); border: 1px solid var(--border-sidebar); color: var(--text-secondary); cursor: pointer; }
  .slash-pill:hover { border-color: var(--accent); color: #fff; }
  .cc-agent-input-box { padding: 8px 10px 10px; border-top: 1px solid var(--border-sidebar); display: flex; flex-direction: column; gap: 7px; }
  .cc-right-col { display: flex; flex-direction: column; min-height: 0; }
  .cc-subpane { flex: 1; display: none; flex-direction: column; min-height: 0; }
  .cc-subpane.active { display: flex; }
  .editor-with-lines { flex: 1; display: flex; min-height: 0; background: #141413; overflow: hidden; }
  .line-gutter { width: 46px; background: #181817; border-right: 1px solid var(--border-sidebar); padding: 14px 8px 14px 0; text-align: right; font-family: var(--font-mono); font-size: 12.5px; line-height: 1.55; color: #5C5B56; user-select: none; overflow: hidden; }
  .code-textarea { flex: 1; width: 100%; background: #141413; color: #E4E3DE; border: none; outline: none; padding: 14px; resize: none; font-family: var(--font-mono); font-size: 12.5px; line-height: 1.55; tab-size: 4; }
  .diff-viewer { flex: 1; overflow-y: auto; background: #131312; padding: 12px; font-family: var(--font-mono); font-size: 12.5px; line-height: 1.55; }
  .diff-line { padding: 1px 8px; white-space: pre-wrap; }
  .diff-add { background: rgba(34,197,94,0.16); color: #86EFAC; }
  .diff-del { background: rgba(239,68,68,0.16); color: #FCA5A5; }
  .term-box { flex: 1; background: #10100F; padding: 12px 14px; font-family: var(--font-mono); font-size: 12.5px; color: #A7F3D0; overflow-y: auto; white-space: pre-wrap; }
  .term-input-row { display: flex; gap: 8px; padding: 8px 12px; background: #161615; border-top: 1px solid var(--border-sidebar); }
  .preview-iframe { flex: 1; width: 100%; border: none; background: #fff; }

  /* EXPLORE & PLUGINS */
  .hero-banner { display: grid; grid-template-columns: 320px 1fr; border-radius: 16px; overflow: hidden; border: 1px solid var(--border-sidebar); margin-bottom: 30px; min-height: 270px; }
  .hero-left { background: #7B1E1E; padding: 26px; display: flex; flex-direction: column; justify-content: space-between; }
  .hero-right { background: linear-gradient(135deg, #3D5467 0%, #263746 100%); padding: 24px; display: flex; flex-direction: column; align-items: center; justify-content: center; }
  .journal-mock { background: #F4EFE4; color: #222; border-radius: 8px; padding: 14px 18px; width: 82%; max-width: 360px; box-shadow: 0 12px 28px rgba(0,0,0,0.35); display: grid; grid-template-columns: 1fr 1fr; gap: 12px; font-size: 11px; }
  .explore-sec-head { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 12px; }
  .explore-sec-title { font-size: 18px; font-weight: 600; }
  .explore-sec-sub { font-size: 13px; color: var(--text-secondary); margin-top: 2px; }
  .models-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 32px; }
  .model-showcase { background: #232321; border: 1px solid var(--border-sidebar); border-radius: 14px; padding: 12px; cursor: pointer; transition: border-color 0.14s; }
  .model-showcase:hover { border-color: var(--border-strong); }
  .showcase-strip { display: grid; grid-template-columns: 1.4fr 1fr; gap: 8px; margin-bottom: 12px; }
  .showcase-art { height: 114px; border-radius: 9px; display: flex; align-items: center; justify-content: center; font-size: 32px; }

  .plugin-bar { display: flex; align-items: center; gap: 10px; margin-bottom: 22px; flex-wrap: wrap; }
  .plugin-search { flex: 1; min-width: 220px; background: #262624; border: 1px solid var(--border-sidebar); color: var(--text-primary); padding: 8px 13px; border-radius: 9px; font-size: 13.5px; outline: none; }
  .plugin-sec-head { display: flex; align-items: center; justify-content: space-between; margin: 22px 0 10px; font-size: 15px; font-weight: 600; }
  .plugins-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 0 28px; }
  .plugin-item { display: flex; align-items: center; gap: 13px; padding: 13px 4px; border-bottom: 1px solid var(--border-sidebar); }
  .plugin-logo { width: 36px; height: 36px; border-radius: 9px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; background: #262624; border: 1px solid var(--border-sidebar); }
  .plugin-logo svg { width: 20px; height: 20px; display: block; }
  .plugin-body { flex: 1; min-width: 0; }
  .plugin-title { font-size: 13.5px; font-weight: 600; display: flex; align-items: center; gap: 5px; }
  .verified-dot { font-size: 9px; color: var(--text-secondary); border: 1px solid var(--border-composer); border-radius: 50%; width: 14px; height: 14px; display: inline-flex; align-items: center; justify-content: center; }
  .plugin-desc { font-size: 12px; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 2px; }
  .plugin-sub { font-size: 11px; color: var(--text-muted); margin-top: 3px; }
  .plugin-actions { display: flex; gap: 6px; flex-shrink: 0; }
  .plugin-toggle { padding: 5px 11px; border-radius: 7px; border: 1px solid var(--border-composer); background: transparent; color: var(--text-primary); font-size: 12px; cursor: pointer; }
  .plugin-toggle.on { background: rgba(134,239,172,0.14); border-color: rgba(134,239,172,0.4); color: #86EFAC; }
  .cats-4col { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px 14px; margin-top: 10px; }
  .cat-btn { background: transparent; border: 1px solid transparent; color: #D4D3CD; padding: 7px 8px; border-radius: 8px; font-size: 12.5px; text-align: left; cursor: pointer; }
  .cat-btn:hover, .cat-btn.active { background: #262624; border-color: var(--border-sidebar); color: #fff; }

  /* STUDIOS MODAL */
  .studio-modal { position: fixed; inset: 0; background: #181817; z-index: 350; display: none; flex-direction: column; }
  .studio-modal.open { display: flex; }
  .studio-header { height: 54px; padding: 0 18px; background: #1E1E1C; border-bottom: 1px solid var(--border-sidebar); display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  .studio-title-input { background: transparent; border: 1px solid transparent; color: #fff; font-size: 15px; font-weight: 600; padding: 5px 8px; border-radius: 7px; outline: none; min-width: 220px; }
  .studio-title-input:focus { border-color: var(--border-strong); background: #262624; }
  .studio-toolbar { padding: 8px 18px; background: #222220; border-bottom: 1px solid var(--border-sidebar); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .studio-body { flex: 1; display: flex; min-height: 0; overflow: hidden; }
  .docs-page { flex: 1; overflow-y: auto; padding: 36px 20px; display: flex; justify-content: center; background: #161615; }
  .docs-paper { width: 100%; max-width: 780px; min-height: 820px; background: #222220; border: 1px solid var(--border-sidebar); border-radius: 12px; padding: 48px 56px; outline: none; color: #ECEBE6; font-size: 15px; line-height: 1.75; }
  .slides-rail { width: 210px; background: #191917; border-right: 1px solid var(--border-sidebar); overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 10px; }
  .slide-thumb { aspect-ratio: 16/9; background: #262624; border: 2px solid transparent; border-radius: 8px; padding: 10px; cursor: pointer; font-size: 11px; overflow: hidden; }
  .slide-thumb.active { border-color: var(--accent); }
  .slide-stage-wrap { flex: 1; display: flex; align-items: center; justify-content: center; padding: 30px; background: #131312; }
  .slide-canvas { width: 100%; max-width: 860px; aspect-ratio: 16/9; border-radius: 14px; padding: 48px 56px; display: flex; flex-direction: column; justify-content: center; box-shadow: 0 20px 60px rgba(0,0,0,0.55); }
  .slide-h1 { background: transparent; border: none; outline: none; font-family: var(--font-serif); font-size: 38px; font-weight: 600; color: inherit; width: 100%; margin-bottom: 16px; }
  .slide-body-edit { background: transparent; border: none; outline: none; font-size: 18px; line-height: 1.65; color: inherit; opacity: 0.9; width: 100%; flex: 1; resize: none; font-family: var(--font-sans); }
  .sheets-wrap { flex: 1; overflow: auto; background: #161615; }
  .sheet-table { border-collapse: collapse; width: 100%; min-width: 900px; font-size: 13px; }
  .sheet-table th { background: #222220; color: var(--text-secondary); font-weight: 500; border: 1px solid var(--border-sidebar); padding: 6px 10px; text-align: center; }
  .sheet-table td { border: 1px solid var(--border-sidebar); padding: 0; background: #1A1A18; }
  .sheet-cell { width: 100%; height: 32px; background: transparent; border: none; outline: none; color: var(--text-primary); padding: 4px 9px; font-family: var(--font-mono); font-size: 12.5px; }
  .sheet-cell:focus { background: rgba(217,119,87,0.14); box-shadow: inset 0 0 0 1px var(--accent); }
  .canvas-workspace { flex: 1; display: flex; align-items: center; justify-content: center; background: #121211; overflow: auto; padding: 20px; }
  .design-sidebar { width: 290px; background: #1B1B19; border-right: 1px solid var(--border-sidebar); padding: 16px; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; }

  /* MODALS */
  .modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,0.68); backdrop-filter: blur(3px); display: none; align-items: center; justify-content: center; z-index: 300; padding: 16px; }
  .modal-bg.open { display: flex; }
  .modal-card { background: #2B2B29; border: 1px solid var(--border-strong); border-radius: 16px; width: 100%; max-width: 560px; overflow: hidden; box-shadow: 0 24px 64px rgba(0,0,0,0.62); }
  .modal-card.search-palette { max-width: 660px; }
  .palette-top { padding: 14px 16px 10px; border-bottom: 1px solid var(--border-sidebar); }
  .palette-input-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
  .palette-input { flex: 1; background: transparent; border: none; outline: none; color: #fff; font-size: 15px; font-family: var(--font-sans); }
  .palette-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
  .pal-tab { padding: 5px 10px; border-radius: 7px; border: none; background: transparent; color: #D2D1CB; font-size: 13px; cursor: pointer; }
  .pal-tab.active { background: #464642; color: #fff; font-weight: 500; }
  .palette-list { max-height: 360px; overflow-y: auto; padding: 10px 10px 14px; }
  .palette-group-label { font-size: 12px; color: var(--text-muted); padding: 6px 10px; }
  .palette-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 9px 10px; border-radius: 9px; cursor: pointer; color: #ECEBE6; font-size: 13.5px; }
  .palette-row:hover, .palette-row.focused { background: #42423E; }
  .enter-badge { background: #F4F3EE; color: #1A1A18; border-radius: 6px; padding: 2px 7px; font-size: 12px; font-weight: 600; }
  .palette-footer { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; padding: 10px 16px; border-top: 1px solid var(--border-sidebar); font-size: 12px; color: var(--text-muted); }

  .toast { position: fixed; bottom: 20px; right: 20px; background: #2F2F2C; border: 1px solid var(--border-strong); color: #F2F1EC; padding: 10px 15px; border-radius: 10px; font-size: 13px; z-index: 600; opacity: 0; transform: translateY(10px); pointer-events: none; transition: all 0.2s; }
  .toast.show { opacity: 1; transform: translateY(0); }

  @media (max-width: 960px) {
    .sidebar { position: fixed; top: 0; bottom: 0; left: 0; }
    .sidebar.collapsed { transform: translateX(-100%); width: var(--sidebar-w); }
    .reopen-btn { display: flex; }
    .tiles-row { grid-template-columns: repeat(2, 1fr); }
    .models-2col, .plugins-2col, .hero-banner, .cc-workspace { grid-template-columns: 1fr; }
    .cc-left-rail { display: none; }
    .cats-4col { grid-template-columns: repeat(2, 1fr); }
    .welcome-heading { font-size: 30px; }
  }
</style>
</head>
<body>
<!-- 12-Ray Tapered Terracotta Starburst SVG Symbol -->
<svg style="display:none;" aria-hidden="true">
  <symbol id="geode-starburst" viewBox="0 0 100 100">
    <path fill="#D97757" d="M47.9 7.2c.8-2.3 3.4-2.3 4.2 0l4.3 26.8L72.8 12c1.6-1.9 3.9-.8 3.4 1.7l-7.8 25.8 23.9-12.5c2.2-1 3.7 1.1 2 3.2L73.9 47.4l21.3 8.9c2.3 1.1 1.7 3.6-.8 4.1l-26.9 1.7 18.2 19.6c1.6 2 .2 4.1-2.2 3.2L60.2 73.1l7.9 24.8c.6 2.4-1.6 3.7-3.4 1.8L50 78.6 37.8 99.6c-1.5 2.1-3.8 1.3-3.5-1.3l4.3-25.8L14.8 85.9c-2.2 1.1-3.8-.9-2.2-3l18.3-19.7-25.2-3.4c-2.5-.6-2.6-3.1-.2-4.1l24.5-8.1L10.3 30.6c-1.9-1.9-.7-4 1.8-3.2l25.1 10.1-8.2-24.9c-.7-2.4 1.4-3.8 3.4-1.9l15.5 22.1z"/>
  </symbol>
</svg>

<div class="app">
  <!-- SIDEBAR -->
  <aside class="sidebar" id="sidebar">
    <div class="sidebar-header">
      <button class="sidebar-toggle-btn" onclick="toggleSidebar()" title="Toggle sidebar">
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="3" width="18" height="18" rx="3.5"/><line x1="9" y1="3" x2="9" y2="21"/></svg>
      </button>
      <div class="brand-wordmark" onclick="switchView('chat')">Geode</div>
    </div>

    <div class="sidebar-nav">
      <button class="nav-btn new-btn" onclick="startNewChat()">
        <svg viewBox="0 0 24 24" fill="none" stroke-width="1.9"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
        New
      </button>
      <button class="nav-btn" onclick="openSearchPalette()">
        <svg viewBox="0 0 24 24" fill="none" stroke-width="1.75"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        Search
      </button>
      <button class="nav-btn" data-view="projects" onclick="switchView('projects')">
        <svg viewBox="0 0 24 24" fill="none" stroke-width="1.75"><rect x="3" y="8" width="18" height="12" rx="2"/><path d="M6 8V5.5A1.5 1.5 0 0 1 7.5 4h9A1.5 1.5 0 0 1 18 5.5V8"/><line x1="9" y1="12" x2="15" y2="12"/></svg>
        Projects
      </button>
      <button class="nav-btn" data-view="library" onclick="switchView('library')">
        <svg viewBox="0 0 24 24" fill="none" stroke-width="1.75"><rect x="4" y="4" width="4" height="16" rx="1"/><rect x="10" y="4" width="4" height="16" rx="1"/><path d="M16 5l3.5 14.5" stroke-linecap="round"/></svg>
        Your library
      </button>
      <button class="nav-btn" data-view="code" onclick="switchView('code')">
        <svg viewBox="0 0 24 24" fill="none" stroke-width="1.75"><polyline points="8 6 2 12 8 18"/><polyline points="16 6 22 12 16 18"/><line x1="13.5" y1="4.5" x2="10.5" y2="19.5"/></svg>
        Code
      </button>
      <button class="nav-btn" data-view="explore" onclick="switchView('explore')">
        <svg viewBox="0 0 24 24" fill="none" stroke-width="1.75"><rect x="3" y="10" width="18" height="11" rx="2"/><path d="M7 10V6l5-3 5 3v4"/><circle cx="12" cy="15.5" r="1.5"/></svg>
        Explore <span class="beta-badge">Beta</span>
      </button>
      <button class="nav-btn" data-view="plugins" onclick="switchView('plugins')">
        <svg viewBox="0 0 24 24" fill="none" stroke-width="1.75"><path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v5a6 6 0 0 1-12 0V8z"/></svg>
        Plugins
      </button>
    </div>

    <div class="chats-head">
      <button class="chats-head-btn" onclick="toggleHistoryList()">
        Chats and tasks
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
      <button class="chats-filter-btn" onclick="openSearchPalette('Chats')" title="Filter chats">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><line x1="3" y1="6" x2="21" y2="6"/><line x1="6" y1="12" x2="18" y2="12"/><line x1="9" y1="18" x2="15" y2="18"/></svg>
      </button>
    </div>

    <div class="chat-list" id="chatHistory"></div>

    <div class="sidebar-footer">
      <button class="profile-btn" onclick="openAccountModal()">
        <div class="avatar-badge" id="avatarLetter">G</div>
        <div class="profile-text">
          <span id="sidebarUserName">Guest</span>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#9A9A96" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>
        </div>
      </button>
      <button class="desktop-icon-btn" title="Geode Local Server Active" onclick="showToast('Geode Open-Source Local Server active')">
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="2" y="4" width="15" height="11" rx="2"/><rect x="16" y="10" width="6" height="10" rx="1.5"/><line x1="7" y1="19" x2="12" y2="19"/></svg>
      </button>
    </div>
  </aside>

  <!-- MAIN AREA -->
  <main class="main">
    <header class="topbar">
      <div>
        <button class="reopen-btn" onclick="toggleSidebar()" title="Open sidebar">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="3" width="18" height="18" rx="3.5"/><line x1="9" y1="3" x2="9" y2="21"/></svg>
        </button>
      </div>
      <div></div>
      <button class="ghost-btn" id="ghostBtn" title="Temporary chat" onclick="toggleGhostMode()">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 10h.01"/><path d="M15 10h.01"/>
          <path d="M12 2a8 8 0 0 0-8 8v11.5l3-2.3 2.5 2.3L12 19.2l2.5 2.3 2.5-2.3 3 2.3V10a8 8 0 0 0-8-8z"/>
        </svg>
      </button>
    </header>

    <div class="temp-banner" id="tempBar">
      <span>Temporary chat — this conversation won't be saved to your history.</span>
      <button onclick="toggleGhostMode()">Turn off</button>
    </div>

    <!-- 1. CHAT VIEW -->
    <section class="view active" id="view-chat">
      <div class="chat-stage is-welcome" id="chatStage">
        <div class="chat-scroll" id="chatScroll">
          <div class="messages-col" id="messagesCol"></div>
        </div>

        <div class="welcome-row">
          <svg class="starburst-logo"><use href="#geode-starburst"/></svg>
          <h1 class="welcome-heading" id="welcomeGreeting">Here’s to what’s next</h1>
        </div>

        <div class="cowork-panel" id="coworkPanel">
          <div class="cowork-panel-top">
            <strong style="font-size:12.5px;color:var(--accent);">Cowork Autonomous Folder</strong>
            <input type="text" class="cowork-path" id="coworkPathInput" value="." placeholder="Workspace relative path..." />
            <button class="btn-dark" style="padding:5px 10px;font-size:12px;" onclick="scanLocalFolder()">Scan Folder</button>
          </div>
          <div class="cowork-log" id="coworkLog">
            <div>Point Geode at any folder inside your workspace and describe a multi-step task below.</div>
          </div>
        </div>

        <div class="composer-wrap">
          <div class="composer-card">
            <div>
              <div class="chips-bar" id="chipsBar"></div>
              <textarea class="composer-input" id="composerInput" rows="1" placeholder="How can I help you today?"></textarea>
            </div>
            <div class="composer-bottom">
              <div class="composer-left">
                <input type="file" id="attachInput" style="display:none" multiple onchange="attachFiles(event)" />
                <button class="tool-icon-btn" title="Attach files or generate image" onclick="togglePlusMenu(event)">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                </button>
                <div class="mode-switch">
                  <button class="mode-pill active" id="pillChat" onclick="setMode('chat')">Chat</button>
                  <button class="mode-pill" id="pillCowork" onclick="setMode('cowork')">Cowork</button>
                </div>
              </div>
              <div class="composer-right">
                <button class="model-btn" id="modelTrigger" onclick="toggleModelDropdown(event)">
                  <span id="modelLabel">Sonnet 5.6</span>
                  <span class="effort-tag" id="effortLabel">Medium</span>
                </button>
                <button class="tool-icon-btn" id="micBtn" title="Voice input" onclick="toggleDictation()">
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
                </button>
                <button class="tool-icon-btn" id="waveBtn" title="Voice mode (read aloud)" onclick="toggleVoiceReadout()">
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"><line x1="4" y1="11" x2="4" y2="13"/><line x1="8" y1="8" x2="8" y2="16"/><line x1="12" y1="4" x2="12" y2="20"/><line x1="16" y1="8" x2="16" y2="16"/><line x1="20" y1="11" x2="20" y2="13"/></svg>
                </button>
                <button class="send-circle" id="sendBtn" title="Send" onclick="sendChatMessage()">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>
                </button>
                <button class="stop-circle" id="stopBtn" title="Stop generating" onclick="stopGeneration()">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><rect x="4" y="4" width="16" height="16" rx="2"/></svg>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 2. PROJECTS VIEW -->
    <section class="view" id="view-projects">
      <div class="page-scroll">
        <div class="page-inner">
          <div class="page-top">
            <h1 class="page-h1">Projects</h1>
            <div style="display:flex;align-items:center;gap:10px;">
              <button class="tool-icon-btn" onclick="openSearchPalette('Projects')" title="Search projects">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              </button>
              <button class="tool-icon-btn" onclick="sortProjects()" title="Sort projects">↑↓</button>
              <button class="btn-white" onclick="openModal('newProjectModal')">New project</button>
            </div>
          </div>
          <div id="projectsBody"></div>
        </div>
      </div>
    </section>

    <!-- 3. YOUR LIBRARY VIEW -->
    <section class="view" id="view-library">
      <div class="page-scroll">
        <div class="page-inner">
          <div class="page-top">
            <h1 class="page-h1">Your library</h1>
            <div class="search-pill">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#888" stroke-width="2"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input type="text" id="libSearch" placeholder="Search" oninput="renderLibrary()" />
              <span class="kbd">Ctrl</span><span class="kbd">F</span>
            </div>
          </div>

          <div class="lib-bar">
            <div class="lib-tabs">
              <button class="lib-tab" data-libtab="Recents" onclick="setLibTab('Recents')">Recents</button>
              <button class="lib-tab active" data-libtab="Artifacts" onclick="setLibTab('Artifacts')">Artifacts</button>
              <button class="lib-tab" data-libtab="Chats" onclick="setLibTab('Chats')">Chats</button>
            </div>
            <div class="lib-controls">
              <select class="lib-select" id="libTypeFilter" onchange="renderLibrary()">
                <option value="All">Type: All</option>
                <option value="Docs">Docs</option>
                <option value="Slides">Slides</option>
                <option value="Sheets">Sheets</option>
                <option value="Design">Design</option>
                <option value="Whiteboard">Whiteboard</option>
                <option value="Code">Code</option>
                <option value="Image">Image</option>
              </select>
              <div class="mode-switch">
                <button class="mode-pill active" id="libGridBtn" style="padding:3px 8px;" onclick="setLibLayout('grid')" title="Grid view">⊞</button>
                <button class="mode-pill" id="libListBtn" style="padding:3px 8px;" onclick="setLibLayout('list')" title="List view">☰</button>
              </div>
              <button class="btn-white" style="padding:5px 12px;" onclick="toggleNewArtifactMenu(event)">New ⌄</button>
            </div>
          </div>

          <div id="makeNewSection">
            <div style="font-size:12.5px;color:var(--text-secondary);margin-bottom:10px;">Make something new</div>
            <div class="tiles-row">
              <div class="tile-card" onclick="openStudio('Docs')">
                <div class="tile-visual" style="background:linear-gradient(135deg,#184483,#0F2C57);">
                  <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#93C5FD" stroke-width="1.8"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg>
                </div>
                <div class="tile-label">Docs</div>
              </div>
              <div class="tile-card" onclick="openStudio('Slides')">
                <div class="tile-visual" style="background:linear-gradient(135deg,#6B2A0E,#3F1807);">
                  <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#FDBA74" stroke-width="1.8"><rect x="2" y="4" width="20" height="12" rx="2"/><line x1="12" y1="16" x2="12" y2="21"/><line x1="8" y1="21" x2="16" y2="21"/></svg>
                </div>
                <div class="tile-label">Slides</div>
              </div>
              <div class="tile-card" onclick="openStudio('Sheets')">
                <div class="tile-visual" style="background:linear-gradient(135deg,#145523,#0A3314);">
                  <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#86EFAC" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="3" y1="15" x2="21" y2="15"/><line x1="9" y1="3" x2="9" y2="21"/><line x1="15" y1="3" x2="15" y2="21"/></svg>
                </div>
                <div class="tile-label">Sheets</div>
              </div>
              <div class="tile-card" onclick="openStudio('Design')">
                <div class="tile-visual" style="background:linear-gradient(135deg,#3F2684,#261556);">
                  <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#C4B5FD" stroke-width="1.8"><circle cx="13.5" cy="6.5" r=".8" fill="#C4B5FD"/><circle cx="17.5" cy="10.5" r=".8" fill="#C4B5FD"/><circle cx="8.5" cy="7.5" r=".8" fill="#C4B5FD"/><circle cx="6.5" cy="12.5" r=".8" fill="#C4B5FD"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.9 0 1.6-.7 1.6-1.6 0-.4-.2-.8-.4-1.1-.3-.3-.4-.7-.4-1.1 0-.9.7-1.6 1.6-1.6H16c3.3 0 6-2.7 6-6 0-4.9-4.5-8.6-10-8.6z"/></svg>
                </div>
                <div class="tile-label">Design</div>
              </div>
              <div class="tile-card" onclick="openStudio('Whiteboard')">
                <div class="tile-visual" style="background:linear-gradient(135deg,#6E1B3E,#441026);">
                  <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#F9A8D4" stroke-width="1.8"><circle cx="9" cy="9" r="5"/><rect x="11" y="11" width="9" height="9" rx="1.5"/></svg>
                </div>
                <div class="tile-label">Whiteboard</div>
              </div>
            </div>
          </div>

          <div id="libraryContent"></div>
        </div>
      </div>
    </section>

    <!-- 4. GEODE CODE IDE -->
    <section class="view" id="view-code">
      <div class="cc-shell">
        <div class="cc-left-rail">
          <div class="cc-rail-tabs">
            <button class="cc-rail-tab active" onclick="switchRailTab('files', this)">Explorer</button>
            <button class="cc-rail-tab" onclick="switchRailTab('sessions', this)">Sessions</button>
          </div>
          <div class="cc-rail-pane active" id="rail-files">
            <div style="display:flex;gap:5px;margin-bottom:8px;">
              <input type="text" id="ccRootPath" class="plugin-search" style="min-width:0;padding:4px 7px;font-size:11.5px;font-family:var(--font-mono);" value="." />
              <button class="mini-btn" onclick="loadFileTree()" title="Reload folder">↻</button>
              <button class="mini-btn" onclick="createNewLocalFile()" title="New file">+</button>
            </div>
            <div id="ccFileTree" style="display:flex;flex-direction:column;gap:2px;flex:1;overflow-y:auto;"></div>
          </div>
          <div class="cc-rail-pane" id="rail-sessions">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <span style="font-size:12px;color:var(--text-secondary);">Parallel Sessions</span>
              <button class="mini-btn" onclick="newCodeSession()">+ New</button>
            </div>
            <div id="ccSessionsList" style="display:flex;flex-direction:column;gap:4px;flex:1;overflow-y:auto;"></div>
          </div>
          <div style="border-top:1px solid var(--border-sidebar);padding:10px;">
            <div style="font-size:11px;color:var(--text-muted);margin-bottom:5px;">Permission Mode</div>
            <select id="ccPermMode" class="plugin-search" style="width:100%;min-width:0;padding:5px 7px;font-size:12px;">
              <option value="ask">Ask before edits</option>
              <option value="acceptEdits" selected>Accept edits</option>
              <option value="plan">Plan mode</option>
              <option value="auto">Auto (agentic)</option>
            </select>
          </div>
        </div>

        <div class="cc-main">
          <div class="cc-header">
            <div style="display:flex;align-items:center;gap:10px;">
              <strong style="font-family:var(--font-serif);font-size:18px;" id="ccSessionTitle">Geode Code</strong>
              <span id="ccActiveFilePill" class="beta-badge" style="font-family:var(--font-mono);font-size:11.5px;">main.py</span>
            </div>
            <div class="cc-pane-toggles">
              <button class="cc-tab-btn active" data-ccpane="editor" onclick="switchCCPane('editor', this)">Editor</button>
              <button class="cc-tab-btn" data-ccpane="diff" onclick="switchCCPane('diff', this)">Diff</button>
              <button class="cc-tab-btn" data-ccpane="browser" onclick="switchCCPane('browser', this)">Browser</button>
              <button class="cc-tab-btn" data-ccpane="terminal" onclick="switchCCPane('terminal', this)">Terminal</button>
            </div>
            <div style="display:flex;gap:6px;">
              <button class="btn-dark" style="padding:5px 10px;font-size:12px;" onclick="saveActiveLocalFile()" title="Save file to disk (Ctrl+S)">Save Disk</button>
              <button class="btn-accent" style="padding:5px 12px;font-size:12px;" onclick="executeCode()">▶ Run</button>
              <button class="btn-dark" style="padding:5px 10px;font-size:12px;" onclick="runGitStatus()">Git Status</button>
            </div>
          </div>

          <div class="cc-workspace">
            <div class="cc-agent-col">
              <div class="cc-agent-log" id="ccAgentLog">
                <div class="cc-agent-msg ai">
                  <strong>Geode Code Agent</strong> ready. Open any file in your workspace from Explorer, or use slash commands to review, fix, test, or refactor with live unified diffs.
                </div>
              </div>
              <div class="cc-slash-bar">
                <button class="slash-pill" onclick="insertSlash('/review ')">/review</button>
                <button class="slash-pill" onclick="insertSlash('/fix ')">/fix</button>
                <button class="slash-pill" onclick="insertSlash('/test ')">/test</button>
                <button class="slash-pill" onclick="insertSlash('/refactor ')">/refactor</button>
                <button class="slash-pill" onclick="insertSlash('/explain ')">/explain</button>
              </div>
              <div class="cc-agent-input-box">
                <textarea id="ccPromptInput" class="plugin-search" rows="3" style="width:100%;min-width:0;resize:none;font-size:13px;" placeholder="Ask Geode Code to edit, review, or build..." onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();runCCAgent();}"></textarea>
                <div style="display:flex;justify-content:space-between;align-items:center;">
                  <span style="font-size:11.5px;color:var(--text-muted);" id="ccModelBadge">Sonnet 5.6</span>
                  <button class="btn-white" style="padding:5px 12px;font-size:12px;" onclick="runCCAgent()">Run Agent ↵</button>
                </div>
              </div>
            </div>

            <div class="cc-right-col">
              <div class="cc-subpane active" id="ccpane-editor">
                <div style="padding:6px 12px;background:#21211F;border-bottom:1px solid var(--border-sidebar);display:flex;justify-content:space-between;font-size:12px;color:var(--text-secondary);">
                  <span id="editorFileLabel">main.py (scratchpad)</span>
                  <span id="editorStatus">Ready</span>
                </div>
                <div class="editor-with-lines">
                  <div class="line-gutter" id="lineGutter">1</div>
                  <textarea class="code-textarea" id="codeEditor" spellcheck="false" oninput="updateLineNumbers()" onscroll="syncGutterScroll()">import platform, math

print("Geode Code — Local Python 3 Execution Engine")
print("Python version:", platform.python_version())

def primes_up_to(n):
    return [x for x in range(2, n+1) if all(x % d != 0 for d in range(2, int(math.sqrt(x))+1))]

print("Primes up to 50:", primes_up_to(50))
</textarea>
                </div>
              </div>

              <div class="cc-subpane" id="ccpane-diff">
                <div style="padding:7px 12px;background:#21211F;border-bottom:1px solid var(--border-sidebar);display:flex;justify-content:space-between;align-items:center;font-size:12px;">
                  <span>Unified Diff Review</span>
                  <div style="display:flex;gap:6px;">
                    <button class="mini-btn" style="background:#16A34A;color:#fff;" onclick="acceptCCDiff()">Accept Edits</button>
                    <button class="mini-btn" style="background:#DC2626;color:#fff;" onclick="rejectCCDiff()">Reject</button>
                  </div>
                </div>
                <div class="diff-viewer" id="ccDiffViewer">No pending edits yet. Ask Geode Code to modify your file to inspect a line-by-line diff.</div>
              </div>

              <div class="cc-subpane" id="ccpane-browser">
                <div style="padding:6px 12px;background:#21211F;border-bottom:1px solid var(--border-sidebar);display:flex;justify-content:space-between;font-size:12px;">
                  <span>Live HTML / Web App Preview</span>
                  <button class="mini-btn" onclick="updateHtmlPreview()">Refresh</button>
                </div>
                <iframe class="preview-iframe" id="htmlPreview"></iframe>
              </div>

              <div class="cc-subpane" id="ccpane-terminal">
                <div class="term-box" id="termOutput">Geode Integrated Terminal ready. Run Python, Git, or local workspace commands.</div>
                <div class="term-input-row">
                  <span style="font-family:var(--font-mono);color:var(--accent);align-self:center;">$</span>
                  <input type="text" id="termCmdInput" class="plugin-search" style="padding:5px 9px;font-family:var(--font-mono);font-size:12.5px;" placeholder="Enter shell command (e.g. git status, python --version)..." onkeydown="if(event.key==='Enter')runShellCmd()" />
                  <button class="btn-dark" style="padding:5px 12px;font-size:12px;" onclick="runShellCmd()">Run</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 5. EXPLORE VIEW -->
    <section class="view" id="view-explore">
      <div class="page-scroll">
        <div class="page-inner">
          <div class="page-top">
            <h1 class="page-h1">Explore</h1>
            <button class="btn-white" onclick="openAccountModal()">Profile</button>
          </div>
          <div class="hero-banner">
            <div class="hero-left">
              <div>
                <h2 style="font-size:24px;font-weight:600;margin-bottom:10px;">Little Wins</h2>
                <p style="font-size:14px;line-height:1.55;color:#FDE2E2;">Keep a folder of screenshots called Little Wins and turn it into a desktop journal to drag them into and flip through.</p>
              </div>
              <div style="display:flex;gap:8px;">
                <button class="btn-white" onclick="launchPrompt('Build a single-file interactive Little Wins desktop journal web app with drag-and-drop cards.')">Open</button>
                <button class="btn-dark" style="background:rgba(255,255,255,0.16);border:none;" onclick="launchPrompt('Help me customize my own Little Wins daily journal app.')">Make your own</button>
              </div>
            </div>
            <div class="hero-right">
              <div style="font-family:var(--font-serif);font-size:32px;font-weight:600;color:#F8FAFC;margin-bottom:4px;">LITTLE WINS.</div>
              <div style="font-size:11px;letter-spacing:0.1em;color:#CBD5E1;margin-bottom:16px;">A DESKTOP DIARY FOR THE GOOD MOMENTS</div>
              <div class="journal-mock">
                <div><strong style="color:#991B1B;">NOTES</strong><div style="margin-top:6px;background:#fff;padding:6px;border-radius:4px;">Shipped my first open-source release!</div></div>
                <div><div style="background:#fff;padding:6px;border-radius:4px;"><strong style="color:#16A34A;">✓ All tests passing</strong></div><div style="margin-top:10px;border:1px dashed #94A3B8;padding:6px;text-align:center;color:#64748B;">+ ADD A WIN</div></div>
              </div>
            </div>
          </div>

          <div class="explore-sec-head"><div><div class="explore-sec-title">Meet the models</div><div class="explore-sec-sub">Explore frontier and fast models powered by Puter.js.</div></div></div>
          <div class="models-2col">
            <div class="model-showcase" onclick="pickModelAndChat('anthropic/claude-opus-5-6','Opus 5.6')">
              <div class="showcase-strip"><div class="showcase-art" style="background:linear-gradient(135deg,#1D4ED8,#D97757);">🧩</div><div class="showcase-art" style="background:linear-gradient(135deg,#0F172A,#B45309);">🚢</div></div>
              <div style="display:flex;align-items:flex-start;gap:10px;"><svg style="width:24px;height:24px;flex-shrink:0;margin-top:2px;"><use href="#geode-starburst"/></svg><div style="flex:1;"><div style="display:flex;justify-content:space-between;"><strong>Opus 5.6</strong><span>→</span></div><p style="font-size:12px;color:var(--text-secondary);margin-top:3px;">Deep reasoning for complex engineering and architecture.</p></div></div>
            </div>
            <div class="model-showcase" onclick="pickModelAndChat('gpt-6.3-astra','GPT-6.3 Astra')">
              <div class="showcase-strip"><div class="showcase-art" style="background:linear-gradient(135deg,#0F766E,#1E293B);">🚀</div><div class="showcase-art" style="background:linear-gradient(135deg,#E2E8F0,#93C5FD);">⚡</div></div>
              <div style="display:flex;align-items:flex-start;gap:10px;"><svg style="width:24px;height:24px;flex-shrink:0;margin-top:2px;"><use href="#geode-starburst"/></svg><div style="flex:1;"><div style="display:flex;justify-content:space-between;"><strong>GPT-6.3 Astra</strong><span>→</span></div><p style="font-size:12px;color:var(--text-secondary);margin-top:3px;">Frontier agentic coding &amp; full-stack reasoning via Puter.</p></div></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 6. PLUGINS VIEW -->
    <section class="view" id="view-plugins">
      <div class="page-scroll">
        <div class="page-inner">
          <div class="page-top">
            <h1 class="page-h1">Plugins</h1>
            <button class="tool-icon-btn" onclick="showToast('Enabled plugins are active in Chat & Geode Code.')">•••</button>
          </div>
          <div class="plugin-bar">
            <input type="text" class="plugin-search" id="pluginSearch" placeholder="Search" oninput="renderPlugins()" />
            <div class="mode-switch">
              <button class="mode-pill active" onclick="setPluginFilter('All', this)">All</button>
              <button class="mode-pill" onclick="setPluginFilter('Connector', this)">Connectors</button>
              <button class="mode-pill" onclick="setPluginFilter('Skill', this)">Skills</button>
            </div>
            <button class="btn-white" style="padding:7px 14px;" onclick="addCustomPlugin()">Add ⌄</button>
          </div>

          <div class="plugin-sec-head"><span>Your plugins</span><span style="font-size:12.5px;color:var(--text-secondary);font-weight:400;" id="activePluginsCount">0 active</span></div>
          <div id="yourPluginsSummary" style="font-size:12.5px;color:var(--text-secondary);margin-bottom:14px;"></div>

          <div id="pluginsSections"></div>

          <div class="plugin-sec-head"><span>Categories</span><span style="font-size:12.5px;color:var(--text-secondary);font-weight:400;cursor:pointer;" onclick="pluginCat='';renderPlugins()">Show all →</span></div>
          <div class="cats-4col" id="pluginCatsGrid"></div>
        </div>
      </div>
    </section>
  </main>
</div>

<!-- FULL INTERACTIVE STUDIO MODAL -->
<div class="studio-modal" id="studioModal">
  <div class="studio-header">
    <div style="display:flex;align-items:center;gap:10px;">
      <button class="btn-dark" style="padding:5px 10px;" onclick="closeStudio()">← Back</button>
      <span id="studioBadge" class="beta-badge" style="font-size:12px;padding:3px 8px;">Docs</span>
      <input type="text" id="studioTitleInput" class="studio-title-input" value="Untitled Document" />
    </div>
    <div style="display:flex;gap:8px;">
      <button class="btn-accent" style="padding:6px 13px;" onclick="studioAIAssist()">✦ AI Generate</button>
      <button class="btn-dark" style="padding:6px 13px;" onclick="exportStudioFile()">Export</button>
      <button class="btn-white" style="padding:6px 14px;" onclick="saveStudioToLibrary()">Save</button>
    </div>
  </div>
  <div class="studio-toolbar" id="studioToolbar"></div>
  <div class="studio-body" id="studioBody"></div>
</div>

<!-- COMPOSER "+" POPUP MENU -->
<div class="pop-menu" id="plusMenu">
  <button class="menu-opt" onclick="document.getElementById('attachInput').click();closePopMenus()">📎 Attach files or code</button>
  <button class="menu-opt" onclick="toggleImageGenMode();closePopMenus()">✦ Generate image (Pollinations)</button>
  <button class="menu-opt" onclick="openStudio('Docs');closePopMenus()">📄 New Doc artifact</button>
  <button class="menu-opt" onclick="openStudio('Whiteboard');closePopMenus()">❏ Open Whiteboard</button>
</div>

<!-- MODEL DROPDOWN -->
<div class="model-menu" id="modelMenu">
  <div class="menu-sec">Frontier Models</div>
  <button class="menu-opt" data-mid="anthropic/claude-fable-5-2" onclick="selectModel('anthropic/claude-fable-5-2','Fable 5.2')">
    <div><span class="menu-opt-name">Fable 5.2</span><span class="menu-opt-sub">Flagship storytelling &amp; deep synthesis</span></div>
  </button>
  <button class="menu-opt" data-mid="anthropic/claude-opus-5-6" onclick="selectModel('anthropic/claude-opus-5-6','Opus 5.6')">
    <div><span class="menu-opt-name">Opus 5.6</span><span class="menu-opt-sub">Most intelligent for complex coding</span></div>
  </button>
  <button class="menu-opt selected" data-mid="anthropic/claude-sonnet-5-6" onclick="selectModel('anthropic/claude-sonnet-5-6','Sonnet 5.6')">
    <div><span class="menu-opt-name">Sonnet 5.6</span><span class="menu-opt-sub">Best everyday balance of speed &amp; skill</span></div>
  </button>
  <button class="menu-opt" data-mid="gpt-6.3-astra" onclick="selectModel('gpt-6.3-astra','GPT-6.3 Astra')">
    <div><span class="menu-opt-name">GPT-6.3 Astra</span><span class="menu-opt-sub">OpenAI frontier agentic coding model</span></div>
  </button>
  <div class="menu-div"></div>
  <div class="menu-sec">Fast &amp; Ultra-Light Puter Models</div>
  <button class="menu-opt" data-mid="anthropic/claude-haiku-5-5" onclick="selectModel('anthropic/claude-haiku-5-5','Haiku 5.5')">
    <div><span class="menu-opt-name">Haiku 5.5</span><span class="menu-opt-sub">Fastest lightweight tier</span></div><span class="cost-tag">Fast</span>
  </button>
  <button class="menu-opt" data-mid="gpt-6-luna" onclick="selectModel('gpt-6-luna','GPT-6 Luna')">
    <div><span class="menu-opt-name">GPT-6 Luna</span><span class="menu-opt-sub">Compact OpenAI chat &amp; quick tasks</span></div><span class="cost-tag">Light</span>
  </button>
  <button class="menu-opt" data-mid="qwen/qwen3.8-flash" onclick="selectModel('qwen/qwen3.8-flash','Qwen 3.8 Flash')">
    <div><span class="menu-opt-name">Qwen 3.8 Flash</span><span class="menu-opt-sub">Ultra-fast multimodal flash</span></div><span class="cost-tag">Flash</span>
  </button>
  <button class="menu-opt" data-mid="deepseek/deepseek-v4.1-flash-1214" onclick="selectModel('deepseek/deepseek-v4.1-flash-1214','DeepSeek V4.1 Flash')">
    <div><span class="menu-opt-name">DeepSeek V4.1 Flash</span><span class="menu-opt-sub">1M context reasoning &amp; code</span></div><span class="cost-tag">1M ctx</span>
  </button>
  <div class="menu-div"></div>
  <div class="menu-sec">Reasoning Effort</div>
  <div class="effort-grid">
    <button class="effort-btn" onclick="selectEffort('Low')">Low</button>
    <button class="effort-btn active" onclick="selectEffort('Medium')">Medium</button>
    <button class="effort-btn" onclick="selectEffort('High')">High</button>
  </div>
</div>

<!-- NEW ARTIFACT POPUP MENU -->
<div class="pop-menu" id="newArtifactMenu">
  <button class="menu-opt" onclick="openStudio('Docs');closePopMenus()">New Doc</button>
  <button class="menu-opt" onclick="openStudio('Slides');closePopMenus()">New Slides</button>
  <button class="menu-opt" onclick="openStudio('Sheets');closePopMenus()">New Sheet</button>
  <button class="menu-opt" onclick="openStudio('Design');closePopMenus()">New Design</button>
  <button class="menu-opt" onclick="openStudio('Whiteboard');closePopMenus()">New Whiteboard</button>
</div>

<!-- SEARCH COMMAND PALETTE -->
<div class="modal-bg" id="searchModal" onclick="if(event.target===this)closeModal('searchModal')">
  <div class="modal-card search-palette">
    <div class="palette-top">
      <div class="palette-input-row">
        <input type="text" class="palette-input" id="paletteInput" placeholder="Search" oninput="renderSearchPalette()" />
        <button class="tool-icon-btn" onclick="closeModal('searchModal')">✕</button>
      </div>
      <div class="palette-tabs">
        <button class="pal-tab active" onclick="setPalTab('All',this)">All</button>
        <button class="pal-tab" onclick="setPalTab('Artifacts',this)">Artifacts</button>
        <button class="pal-tab" onclick="setPalTab('Chats',this)">Chats</button>
        <button class="pal-tab" onclick="setPalTab('Projects',this)">Projects</button>
        <button class="pal-tab" onclick="setPalTab('Sessions',this)">Sessions</button>
      </div>
    </div>
    <div class="palette-list" id="paletteList"></div>
    <div class="palette-footer">
      <div style="display:flex;gap:14px;flex-wrap:wrap;">
        <span>Close <span class="kbd">Esc</span></span>
        <span>Navigate <span class="kbd">↑</span> <span class="kbd">↓</span></span>
        <span>Open <span class="kbd">↵</span></span>
      </div>
      <span>Compose <span class="kbd">Tab</span></span>
    </div>
  </div>
</div>

<!-- ACCOUNT MODAL -->
<div class="modal-bg" id="accountModal" onclick="if(event.target===this)closeModal('accountModal')">
  <div class="modal-card" style="max-width:450px;">
    <div style="padding:16px 20px;border-bottom:1px solid var(--border-sidebar);display:flex;justify-content:space-between;align-items:center;">
      <h3 style="font-family:var(--font-serif);font-size:21px;">Account &amp; Integrations</h3>
      <button class="tool-icon-btn" onclick="closeModal('accountModal')">✕</button>
    </div>
    <div style="padding:20px;display:flex;flex-direction:column;gap:12px;">
      <label style="font-size:12px;color:var(--text-secondary);">Display Name</label>
      <input type="text" id="accNameInput" class="plugin-search" style="width:100%;" placeholder="Your name" />
      <label style="font-size:12px;color:var(--text-secondary);">Pollinations.ai API Key (optional, from enter.pollinations.ai)</label>
      <input type="password" id="pollinationsKeyInput" class="plugin-search" style="width:100%;" placeholder="Leave blank for free Pollinations endpoint" />
      <button class="btn-white" onclick="saveProfile()">Save Settings</button>
      <div class="menu-div"></div>
      <button class="btn-dark" onclick="loginPuter()">Sign in with Puter.com Cloud</button>
      <div id="puterStatusMsg" style="font-size:12px;color:var(--text-secondary);text-align:center;"></div>
    </div>
  </div>
</div>

<!-- NEW PROJECT MODAL -->
<div class="modal-bg" id="newProjectModal" onclick="if(event.target===this)closeModal('newProjectModal')">
  <div class="modal-card" style="max-width:460px;">
    <div style="padding:16px 20px;border-bottom:1px solid var(--border-sidebar);display:flex;justify-content:space-between;align-items:center;">
      <h3 style="font-family:var(--font-serif);font-size:21px;">Create a new project</h3>
      <button class="tool-icon-btn" onclick="closeModal('newProjectModal')">✕</button>
    </div>
    <div style="padding:20px;display:flex;flex-direction:column;gap:12px;">
      <input type="text" id="newProjTitle" class="plugin-search" placeholder="Project name..." />
      <textarea id="newProjInstr" class="plugin-search" rows="4" placeholder="Custom instructions for Geode..."></textarea>
      <button class="btn-white" onclick="saveNewProject()">Create project</button>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
const STORE_KEY = 'geode_oss_v1';

const BRAND_ICONS = {
  'google-sheets': '<svg viewBox="0 0 24 24"><rect x="3" y="2" width="18" height="20" rx="2.5" fill="#0F9D58"/><path d="M7 9h10M7 13h10M7 17h10M11 9v8" stroke="#fff" stroke-width="1.6"/></svg>',
  'microsoft-365': '<svg viewBox="0 0 24 24"><rect x="2" y="2" width="9" height="9" fill="#F25022"/><rect x="13" y="2" width="9" height="9" fill="#7FBA00"/><rect x="2" y="13" width="9" height="9" fill="#00A4EF"/><rect x="13" y="13" width="9" height="9" fill="#FFB900"/></svg>',
  'canva': '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#00C4CC"/><path d="M15.4 14.7c-.8 1.2-2.1 2-3.6 2-2.5 0-4.3-2-4.3-4.7 0-2.7 1.8-4.7 4.3-4.7 1.4 0 2.5.6 3.2 1.6" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>',
  'slack': '<svg viewBox="0 0 24 24"><path fill="#E01E5A" d="M6 15a2 2 0 1 1-2-2h2v2zm1 0a2 2 0 1 1 4 0v5a2 2 0 1 1-4 0v-5z"/><path fill="#36C5F0" d="M9 6a2 2 0 1 1 2-2v2H9zm0 1a2 2 0 1 1 0 4H4a2 2 0 1 1 0-4h5z"/><path fill="#2EB67D" d="M18 9a2 2 0 1 1 2 2h-2V9zm-1 0a2 2 0 1 1-4 0V4a2 2 0 1 1 4 0v5z"/><path fill="#ECB22E" d="M15 18a2 2 0 1 1-2 2v-2h2zm0-1a2 2 0 1 1 0-4h5a2 2 0 1 1 0 4h-5z"/></svg>',
  'notion': '<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="3" fill="#fff"/><path d="M8 17V7h2.2l3.8 6.4V7H16v10h-2.1L10 10.5V17H8z" fill="#111"/></svg>',
  'github': '<svg viewBox="0 0 24 24"><path fill="#fff" d="M12 2C6.48 2 2 6.58 2 12.26c0 4.54 2.87 8.39 6.84 9.75.5.09.68-.22.68-.49 0-.24-.01-.87-.01-1.71-2.78.62-3.37-1.37-3.37-1.37-.45-1.18-1.11-1.49-1.11-1.49-.91-.64.07-.63.07-.63 1 .07 1.53 1.06 1.53 1.06.89 1.56 2.34 1.11 2.91.85.09-.66.35-1.11.63-1.37-2.22-.26-4.56-1.14-4.56-5.08 0-1.12.39-2.04 1.03-2.76-.1-.26-.45-1.3.1-2.71 0 0 .84-.28 2.75 1.05a9.3 9.3 0 0 1 5 0c1.91-1.33 2.75-1.05 2.75-1.05.55 1.41.2 2.45.1 2.71.64.72 1.03 1.64 1.03 2.76 0 3.95-2.34 4.82-4.57 5.07.36.32.68.94.68 1.9 0 1.37-.01 2.48-.01 2.82 0 .27.18.59.69.49A10.26 10.26 0 0 0 22 12.26C22 6.58 17.52 2 12 2z"/></svg>',
  'google-docs': '<svg viewBox="0 0 24 24"><rect x="3" y="2" width="18" height="20" rx="2.5" fill="#4285F4"/><path d="M7 9h10M7 13h10M7 17h6" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/></svg>',
  'figma': '<svg viewBox="0 0 24 24"><path fill="#F24E1E" d="M8.5 2H12v6.5H8.5a3.25 3.25 0 1 1 0-6.5z"/><path fill="#FF7262" d="M12 2h3.5a3.25 3.25 0 1 1 0 6.5H12V2z"/><path fill="#A259FF" d="M8.5 8.5H12V15H8.5a3.25 3.25 0 1 1 0-6.5z"/><path fill="#1ABCFE" d="M15.5 8.5a3.25 3.25 0 1 1 0 6.5 3.25 3.25 0 0 1 0-6.5z"/><path fill="#0ACF83" d="M8.5 15H12v3.25A3.25 3.25 0 1 1 8.5 15z"/></svg>',
  'superpowers': '<svg viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="20" rx="5" fill="#1E293B"/><polyline points="9 8 5 12 9 16" fill="none" stroke="#38BDF8" stroke-width="2" stroke-linecap="round"/><polyline points="15 8 19 12 15 16" fill="none" stroke="#38BDF8" stroke-width="2" stroke-linecap="round"/></svg>',
  'supabase': '<svg viewBox="0 0 24 24"><path fill="#3ECF8E" d="M13.6 21.3c-.6.7-1.8.3-1.8-.6v-7h8.2c.9 0 1.4 1.1.8 1.8l-7.2 5.8z"/><path fill="#249361" d="M10.4 2.7c.6-.7 1.8-.3 1.8.6v7H4c-.9 0-1.4-1.1-.8-1.8l7.2-5.8z"/></svg>',
  'pollinations': '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#7C3AED"/><path fill="#FDE047" d="M12 4l1.8 5.2L19 11l-5.2 1.8L12 18l-1.8-5.2L5 11l5.2-1.8z"/></svg>',
  'local-py': '<svg viewBox="0 0 24 24"><path fill="#3776AB" d="M11.9 2C7.4 2 7.8 4 7.8 4v2.1h4.3v.7H6.2S3 6.4 3 11c0 4.6 2.8 4.4 2.8 4.4h1.7v-2.2s-.1-2.8 2.7-2.8h4.2s2.4 0 2.4-2.3V4.4S17.2 2 11.9 2z"/><path fill="#FFD43B" d="M12.1 22c4.5 0 4.1-2 4.1-2v-2.1h-4.3v-.7h5.9s3.2.4 3.2-4.2c0-4.6-2.8-4.4-2.8-4.4h-1.7v2.2s.1 2.8-2.7 2.8H9.6s-2.4 0-2.4 2.3v3.7S6.8 22 12.1 22z"/></svg>',
  'web-fetch': '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.5" fill="none" stroke="#38BDF8" stroke-width="1.8"/><ellipse cx="12" cy="12" rx="4.5" ry="9.5" fill="none" stroke="#38BDF8" stroke-width="1.6"/><line x1="2.5" y1="12" x2="21.5" y2="12" stroke="#38BDF8" stroke-width="1.6"/></svg>',
  'frontend-design': '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#D97757"/><path d="M12 5v14M5 12h14M7.2 7.2l9.6 9.6M16.8 7.2l-9.6 9.6" stroke="#fff" stroke-width="1.7" stroke-linecap="round"/></svg>'
};

const DEFAULT_PLUGINS = [
  { id:'google-sheets', sec:'Popular plugins', name:'Google Sheets', desc:'Read, analyze, and update your spreadsheets', type:'Connector', by:'Google', cat:'Files & documents', on:true },
  { id:'microsoft-365', sec:'Popular plugins', name:'Microsoft 365', desc:'Connect Outlook mail, calendar, and files to Geode', type:'Connector', by:'Geode', cat:'Email & messages', on:false },
  { id:'canva', sec:'Popular plugins', name:'Canva', desc:'Search, create, autofill, and export Canva designs', type:'Connector', by:'Canva', cat:'Design & media', on:false },
  { id:'slack', sec:'Popular plugins', name:'Slack', desc:'Send messages, create canvases, and fetch Slack data', type:'Connector', by:'Slack', cat:'Email & messages', on:false },
  { id:'notion', sec:'Popular plugins', name:'Notion', desc:'Connect Notion workspace to search and update pages', type:'Connector', by:'Notion', cat:'Notes & memory', on:false },
  { id:'github', sec:'Popular plugins', name:'GitHub', desc:'Access repositories, diffs, and pull requests', type:'Connector', by:'Geode', cat:'Code', on:true },
  { id:'google-docs', sec:'Popular plugins', name:'Google Docs', desc:'Edit, comment on, and summarize your documents', type:'Connector', by:'Google', cat:'Files & documents', on:true },
  { id:'figma', sec:'Popular plugins', name:'Figma', desc:'Generate diagrams and clean UI code from Figma', type:'Connector', by:'Figma', cat:'Design & media', on:false },
  { id:'superpowers', sec:'Popular plugins', name:'Superpowers', desc:'Core skills for Geode Code: TDD, debugging, review', type:'Skill', by:'Community', cat:'Code', on:true },
  { id:'supabase', sec:'Popular plugins', name:'Supabase', desc:'Manage Postgres databases, auth, and storage', type:'Connector', by:'Supabase', cat:'Databases', on:false },
  { id:'pollinations', sec:'Popular workflows', name:'Pollinations Image Gen', desc:'Generate high-resolution AI images via Pollinations.ai', type:'Skill', by:'Pollinations.ai', cat:'Design & media', on:true },
  { id:'local-py', sec:'Popular workflows', name:'Local Python Execution', desc:'Run Python 3 scripts and inspect workspace folders directly', type:'Skill', by:'Geode Local', cat:'Automation & workflows', on:true },
  { id:'web-fetch', sec:'Popular workflows', name:'Live Web Fetcher', desc:'Fetch and summarize live web pages through local server', type:'Connector', by:'Geode Local', cat:'Websites', on:true },
  { id:'frontend-design', sec:'Popular workflows', name:'frontend-design', desc:'Frontend design skill for polished UI/UX implementation', type:'Skill', by:'Geode', cat:'Code', on:true }
];

const PLUGIN_CATS = ['AI models & agents','Files & documents','Databases','Automation & workflows','Design & media','Email & messages','Code','Websites'];

let state = loadState();
let ghostMode = false, ghostMsgs = [], attachments = [], workMode = 'chat', imageGenMode = false;
let voiceReadout = false, recognizer = null, pluginFilter = 'All', pluginCat = '', palTab = 'All', palIndex = 0;
let libTab = 'Artifacts', libLayout = 'grid';
let activeStudioType = null, activeStudioId = null;
let isGenerating = false, cancelGenFlag = false;
let ccSessions = [{ id: 's1', title: 'Workspace Session 1' }];
let activeCCSessionId = 's1', pendingCCCode = null, activeLocalFilePath = null;
let slidesData = [{ title: 'Geode Presentation', body: '• Key vision and objectives\n• Interactive roadmap\n• Live AI synthesis' }];
let activeSlideIdx = 0, slideTheme = 0, sheetGrid = {};
let wbTool = 'pen', wbColor = '#D97757', wbSize = 3, wbDrawing = false;
let designState = { bgUrl: '', bgColor: '#1E293B', title: 'GEODE STUDIO', subtitle: 'Crafted with AI + Pollinations', accent: '#D97757' };

function loadState() {
  try { const s = localStorage.getItem(STORE_KEY); if (s) return JSON.parse(s); } catch {}
  return {
    user: { name: 'Guest', pollinationsKey: '' },
    model: { id: 'anthropic/claude-sonnet-5-6', label: 'Sonnet 5.6', effort: 'Medium' },
    chats: [],
    activeChatId: null,
    projects: [],
    artifacts: [
      { id:'a1', type:'Docs', title:'Welcome to Geode', updated:'Starter', content:'<h1>Welcome to Geode</h1><p>Geode is an open-source, self-hosted local AI workspace. Use <strong>Chat</strong>, <strong>Cowork</strong>, <strong>Geode Code</strong>, and <strong>Library Studios</strong> with zero subscriptions or paywalls.</p>' },
      { id:'a2', type:'Code', title:'Hello World (Python)', updated:'Starter', content:'import platform\nprint("Hello from Geode on Python", platform.python_version())' },
      { id:'a3', type:'Sheets', title:'Sample Budget Sheet', updated:'Starter', content: JSON.stringify({ A1:'Item', B1:'Qty', C1:'Unit Cost', D1:'Total', A2:'Hosting', B2:'1', C2:'0', D2:'=B2*C2', A3:'Local Server', B3:'1', C3:'0', D3:'=B3*C3', A4:'Total', D4:'=SUM(D2:D3)' }) }
    ],
    plugins: DEFAULT_PLUGINS
  };
}
function saveState() { try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch {} }
function showToast(msg) { const el = document.getElementById('toast'); el.textContent = msg; el.classList.add('show'); setTimeout(() => el.classList.remove('show'), 2600); }
function esc(s) { return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

function syncUI() {
  const n = state.user.name || 'Guest';
  document.getElementById('sidebarUserName').textContent = n;
  document.getElementById('avatarLetter').textContent = n.charAt(0).toUpperCase();
  document.getElementById('modelLabel').textContent = state.model.label;
  document.getElementById('effortLabel').textContent = state.model.effort;
  document.getElementById('ccModelBadge').textContent = state.model.label;
  document.querySelectorAll('.menu-opt[data-mid]').forEach(b => b.classList.toggle('selected', b.dataset.mid === state.model.id));
  document.querySelectorAll('.effort-btn').forEach(b => b.classList.toggle('active', b.textContent === state.model.effort));
}

function renderSidebarChats() {
  const box = document.getElementById('chatHistory'); box.innerHTML = '';
  if (!state.chats.length) {
    box.innerHTML = '<div style="padding:8px 12px;font-size:12px;color:var(--text-muted);">No conversations yet.</div>';
    return;
  }
  state.chats.forEach(c => {
    const row = document.createElement('div');
    row.className = 'chat-item' + (!ghostMode && c.id === state.activeChatId ? ' active' : '');
    row.innerHTML = `<span class="chat-dot"></span><span class="chat-title-text">${esc(c.title)}</span><button class="chat-del-btn" title="Delete">✕</button>`;
    row.onclick = (e) => {
      if (e.target.classList.contains('chat-del-btn')) {
        state.chats = state.chats.filter(x => x.id !== c.id);
        if (state.activeChatId === c.id) state.activeChatId = null;
        saveState(); renderSidebarChats(); renderChatView(); return;
      }
      openChatById(c.id);
    };
    box.appendChild(row);
  });
}

function openChatById(id) {
  ghostMode = false;
  document.getElementById('ghostBtn').classList.remove('active');
  document.getElementById('tempBar').classList.remove('show');
  state.activeChatId = id;
  saveState(); switchView('chat'); renderSidebarChats(); renderChatView();
}

function renderChips() {
  const bar = document.getElementById('chipsBar'); bar.innerHTML = '';
  if (imageGenMode) {
    const sp = document.createElement('span'); sp.className = 'chip img-chip';
    sp.innerHTML = `✦ Pollinations Image Mode <button onclick="toggleImageGenMode()">✕</button>`;
    bar.appendChild(sp);
  }
  attachments.forEach((f, i) => {
    const sp = document.createElement('span'); sp.className = 'chip';
    sp.innerHTML = `📎 ${esc(f.name)} <button onclick="attachments.splice(${i},1);renderChips()">✕</button>`;
    bar.appendChild(sp);
  });
}
function toggleImageGenMode() {
  imageGenMode = !imageGenMode;
  renderChips();
  document.getElementById('composerInput').placeholder = imageGenMode ? 'Describe the image to generate with Pollinations.ai...' : 'How can I help you today?';
}
function togglePlusMenu(e) {
  e.stopPropagation(); closePopMenus();
  const m = document.getElementById('plusMenu'), r = e.currentTarget.getBoundingClientRect();
  m.style.left = Math.max(12, r.left) + 'px';
  m.style.top = Math.max(12, r.top - 160) + 'px';
  m.classList.toggle('open');
}
function attachFiles(e) {
  Array.from(e.target.files).forEach(file => {
    const r = new FileReader();
    r.onload = () => { attachments.push({ name: file.name, content: String(r.result).slice(0, 8000) }); renderChips(); };
    r.readAsText(file);
  });
  e.target.value = '';
}

function toggleSidebar() { document.getElementById('sidebar').classList.toggle('collapsed'); }
function toggleHistoryList() { const h = document.getElementById('chatHistory'); h.style.display = h.style.display === 'none' ? 'flex' : 'none'; }
function switchView(v) {
  document.querySelectorAll('.view').forEach(el => el.classList.remove('active'));
  document.getElementById('view-' + v).classList.add('active');
  document.querySelectorAll('.nav-btn[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === v));
  if (v === 'projects') renderProjects();
  if (v === 'library') renderLibrary();
  if (v === 'plugins') renderPlugins();
  if (v === 'code') { loadFileTree(); renderCCSessions(); updateLineNumbers(); }
}
function startNewChat() { state.activeChatId = null; ghostMsgs = []; saveState(); switchView('chat'); renderSidebarChats(); renderChatView(); document.getElementById('composerInput').focus(); }
function toggleGhostMode() {
  ghostMode = !ghostMode; ghostMsgs = [];
  document.getElementById('ghostBtn').classList.toggle('active', ghostMode);
  document.getElementById('tempBar').classList.toggle('show', ghostMode);
  switchView('chat'); renderSidebarChats(); renderChatView();
  showToast(ghostMode ? 'Temporary chat ON' : 'Temporary chat OFF');
}

function activeMessages() {
  if (ghostMode) return ghostMsgs;
  const c = state.chats.find(x => x.id === state.activeChatId);
  return c ? c.messages : [];
}
function buildPollinationsUrl(promptText) {
  const seed = Math.floor(Math.random() * 999999);
  const key = encodeURIComponent(state.user.pollinationsKey || '');
  return `/api/pollinations-image?prompt=${encodeURIComponent(promptText)}&seed=${seed}&key=${key}`;
}

function renderChatView() {
  const msgs = activeMessages(), stage = document.getElementById('chatStage'), col = document.getElementById('messagesCol');
  if (!msgs.length) { stage.classList.add('is-welcome'); col.innerHTML = ''; return; }
  stage.classList.remove('is-welcome'); col.innerHTML = '';
  msgs.forEach((m, idx) => {
    const row = document.createElement('div'); row.className = 'msg-row ' + m.role;
    if (m.role === 'user') {
      row.innerHTML = `<div class="msg-user-bubble">${esc(m.content)}</div>`;
    } else if (m.imageUrl) {
      row.innerHTML = `<div class="msg-ai-wrap"><svg class="starburst-logo" style="width:22px;height:22px;margin-top:3px;"><use href="#geode-starburst"/></svg><div class="msg-ai-content"><p>${esc(m.content)}</p><div class="gen-img-card"><img src="${m.imageUrl}" alt="Generated image"/><div class="gen-img-bar"><span>Pollinations.ai</span><div style="display:flex;gap:6px;"><a class="mini-btn" style="text-decoration:none;" href="${m.imageUrl}" download="geode-image.png">Download</a><button class="mini-btn" onclick="saveImageToLibrary('${esc(m.imagePrompt || 'AI Image')}','${m.imageUrl}')">Save</button></div></div></div><div class="msg-footer">${esc(m.meta || 'Pollinations.ai')}</div></div></div>`;
    } else {
      const isLast = idx === msgs.length - 1;
      const bodyHtml = m.loading
        ? `<div class="thinking-dots"><span></span><span></span><span></span><em style="margin-left:4px;font-style:normal;">Geode is thinking...</em></div>`
        : mdToHtml(m.content) + (m.typing ? '<span class="typing-caret"></span>' : '');
      row.innerHTML = `<div class="msg-ai-wrap"><svg class="starburst-logo ${(m.loading || m.typing) ? 'spin' : ''}" style="width:22px;height:22px;margin-top:3px;"><use href="#geode-starburst"/></svg><div class="msg-ai-content" ${isLast ? 'id="activeAiContent"' : ''}>${bodyHtml}${m.meta && !m.typing ? `<div class="msg-footer">${esc(m.meta)}</div>` : ''}</div></div>`;
    }
    col.appendChild(row);
  });
  const sc = document.getElementById('chatScroll'); sc.scrollTop = sc.scrollHeight;
}

function saveImageToLibrary(title, url) {
  state.artifacts.unshift({ id: 'a_' + Date.now(), type: 'Image', title: 'Image: ' + title.slice(0, 38), updated: 'Just now', content: url });
  saveState(); showToast('Image saved to Your library');
}

function getPuterText(res) {
  if (!res) return '';
  if (typeof res === 'string') return res;
  if (res.message && Array.isArray(res.message.content)) return res.message.content.map(c => c.text || '').join('');
  if (res.message && typeof res.message.content === 'string') return res.message.content;
  if (res.text) return res.text;
  return JSON.stringify(res);
}
async function callPuterNonStream(messages, modelId) {
  try { return await puter.ai.chat(messages, { model: modelId }); }
  catch (err) {
    if (modelId === 'gpt-6.3-astra') return await puter.ai.chat(messages, { model: 'openai/gpt-6.3-astra' });
    throw err;
  }
}

async function animateSmoothTypewriter(targetMsg, fullText) {
  targetMsg.loading = false; targetMsg.typing = true; targetMsg.content = '';
  const tokens = fullText.match(/(\s+|\S+)/g) || [fullText];
  const sc = document.getElementById('chatScroll');
  for (let i = 0; i < tokens.length; i++) {
    if (cancelGenFlag) break;
    targetMsg.content += tokens[i];
    const el = document.getElementById('activeAiContent');
    if (el) { el.innerHTML = mdToHtml(targetMsg.content) + '<span class="typing-caret"></span>'; sc.scrollTop = sc.scrollHeight; }
    await new Promise(r => setTimeout(r, tokens.length > 180 ? 8 : 16));
  }
  targetMsg.typing = false;
}
function stopGeneration() { cancelGenFlag = true; isGenerating = false; updateSendVisibility(); }

async function autoNameChat(chatId, promptText) {
  const titlePrompt = `Create a short 3 to 5 word title for a chat starting with:\n"${promptText.slice(0, 240)}"\nReturn ONLY the title with no quotes or punctuation.`;
  for (const m of ['qwen/qwen3.8-flash', 'gpt-6-luna', 'anthropic/claude-haiku-5-5']) {
    try {
      const r = await puter.ai.chat(titlePrompt, { model: m });
      const title = getPuterText(r).replace(/["'\n\r]/g, '').trim();
      if (title) { const c = state.chats.find(x => x.id === chatId); if (c) { c.title = title.slice(0, 52); saveState(); renderSidebarChats(); } return; }
    } catch {}
  }
}

async function sendChatMessage() {
  if (isGenerating) return;
  const inp = document.getElementById('composerInput'), text = inp.value.trim();
  if (!text) return;
  inp.value = ''; inp.style.height = 'auto';

  const wantsImage = imageGenMode || /^\/(image|img)\s+/i.test(text) || /^(generate|create|draw|make)\s+(an?\s+)?(image|picture|photo|illustration|artwork)\s+(of\s+)?/i.test(text);
  let isFirst = false, chatObj = null;

  if (ghostMode) { ghostMsgs.push({ role: 'user', content: text }, { role: 'assistant', content: '', loading: true }); }
  else {
    if (!state.activeChatId) {
      isFirst = true;
      chatObj = { id: 'chat_' + Date.now(), title: text.slice(0, 34), updated: 'Just now', messages: [] };
      state.chats.unshift(chatObj); state.activeChatId = chatObj.id;
    } else {
      chatObj = state.chats.find(x => x.id === state.activeChatId);
      if (chatObj) { chatObj.updated = 'Just now'; if (chatObj.messages.length === 0) isFirst = true; }
    }
    chatObj.messages.push({ role: 'user', content: text }, { role: 'assistant', content: '', loading: true });
    saveState(); renderSidebarChats();
  }
  renderChatView();
  if (isFirst && chatObj && !ghostMode) autoNameChat(chatObj.id, text);

  if (wantsImage) {
    const cleanPrompt = text.replace(/^\/(image|img)\s+/i, '').trim();
    const list = activeMessages();
    list[list.length - 1] = { role: 'assistant', content: `Generated image for: "${cleanPrompt}"`, imageUrl: buildPollinationsUrl(cleanPrompt), imagePrompt: cleanPrompt, meta: 'Pollinations.ai · Image Generation' };
    if (!ghostMode) saveState();
    renderChatView(); updateSendVisibility(); return;
  }

  isGenerating = true; cancelGenFlag = false; updateSendVisibility();

  if (workMode === 'cowork') {
    document.getElementById('coworkLog').innerHTML = `<div style="color:#86EFAC;">✓ Task queued: "${esc(text.slice(0, 60))}"</div><div style="color:var(--accent);">⏳ Running autonomous Cowork plan with ${state.model.label}...</div>`;
  }

  let extraContext = '';
  const urlMatch = text.match(/https?:\/\/[^\s]+/);
  if (urlMatch && state.plugins.some(p => p.id === 'web-fetch' && p.on)) {
    try {
      const r = await fetch('/api/fetch-url', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: urlMatch[0] }) });
      const d = await r.json();
      if (d.text) extraContext += `\n\n[Live Web Fetch from ${urlMatch[0]}]\n${d.text.slice(0, 4000)}`;
    } catch {}
  }

  let finalUserText = text + extraContext;
  if (attachments.length) {
    finalUserText += '\n\n[Attached Context]\n' + attachments.map(a => `--- ${a.name} ---\n${a.content}`).join('\n');
    attachments = []; renderChips();
  }

  const activePlugs = state.plugins.filter(p => p.on).map(p => `${p.name} (${p.desc})`).join('; ');
  const sys = `You are Geode (${state.model.label}, reasoning effort: ${state.model.effort}). Active plugins: ${activePlugs || 'None'}. ${workMode === 'cowork' ? 'You are in Cowork autonomous mode: break complex tasks into clear verifiable steps and summarize deliverables.' : ''}`;
  const hist = activeMessages().slice(0, -1).map(m => ({ role: m.role, content: m.content }));
  const payload = [{ role: 'system', content: sys }, ...hist.slice(-12)];
  payload[payload.length - 1].content = finalUserText;

  const list = activeMessages(), targetMsg = list[list.length - 1];
  try {
    let streamed = false;
    try {
      const streamResp = await puter.ai.chat(payload, { model: state.model.id, stream: true });
      if (streamResp && typeof streamResp[Symbol.asyncIterator] === 'function') {
        streamed = true; targetMsg.loading = false; targetMsg.typing = true; targetMsg.content = '';
        const sc = document.getElementById('chatScroll');
        for await (const part of streamResp) {
          if (cancelGenFlag) break;
          const chunk = (part?.type === 'text' ? part.text : null) || part?.text || part?.delta?.content || '';
          if (chunk) {
            targetMsg.content += chunk;
            const el = document.getElementById('activeAiContent');
            if (el) { el.innerHTML = mdToHtml(targetMsg.content) + '<span class="typing-caret"></span>'; sc.scrollTop = sc.scrollHeight; }
          }
        }
        targetMsg.typing = false;
      }
    } catch {}

    if (!streamed) {
      const res = await callPuterNonStream(payload, state.model.id);
      await animateSmoothTypewriter(targetMsg, getPuterText(res) || 'No response returned.');
    }

    targetMsg.meta = `${state.model.label} · ${state.model.effort}`;
    if (workMode === 'cowork') {
      document.getElementById('coworkLog').innerHTML = `<div style="color:#86EFAC;">✓ Cowork task completed with ${state.model.label}.</div>`;
    }
    if (voiceReadout && 'speechSynthesis' in window && targetMsg.content) {
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(new SpeechSynthesisUtterance(targetMsg.content.replace(/[#`*]/g, '').slice(0, 420)));
    }
  } catch (err) {
    targetMsg.loading = false; targetMsg.typing = false;
    targetMsg.content = `**Puter AI Error:** ${err.message || err}\n\nClick your profile (bottom-left) to sign in with Puter Cloud, or switch to a fast model like **Qwen 3.8 Flash** or **Haiku 5.5**.`;
    targetMsg.meta = 'Error';
  }

  isGenerating = false; cancelGenFlag = false;
  if (!ghostMode) saveState();
  renderChatView(); updateSendVisibility();
}

// ==================== GEODE CODE IDE ====================
function switchRailTab(tab, btn) {
  document.querySelectorAll('.cc-rail-tab').forEach(b => b.classList.remove('active')); btn.classList.add('active');
  document.querySelectorAll('.cc-rail-pane').forEach(p => p.classList.remove('active')); document.getElementById('rail-' + tab).classList.add('active');
}
async function loadFileTree() {
  const root = document.getElementById('ccRootPath').value || '.', box = document.getElementById('ccFileTree');
  try {
    const r = await fetch('/api/fs/tree', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path: root }) });
    const d = await r.json();
    if (d.error) { box.innerHTML = `<div style="color:#ff7b7b;font-size:12px;">${esc(d.error)}</div>`; return; }
    box.innerHTML = d.items.map(it => `<div class="file-tree-item ${activeLocalFilePath === it.path ? 'active' : ''}" onclick="${it.is_dir ? `document.getElementById('ccRootPath').value='${it.path.replace(/\\/g,'\\\\')}';loadFileTree()` : `openLocalFile('${it.path.replace(/\\/g,'\\\\')}','${esc(it.name)}')`}"><span>${it.is_dir ? '📁' : '📄'}</span><span>${esc(it.name)}</span></div>`).join('');
  } catch (e) { box.innerHTML = `<div style="color:#ff7b7b;font-size:12px;">${esc(e.message)}</div>`; }
}
async function openLocalFile(relPath, name) {
  try {
    const r = await fetch('/api/fs/read', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path: relPath }) });
    const d = await r.json(); if (d.error) return showToast(d.error);
    activeLocalFilePath = relPath; document.getElementById('codeEditor').value = d.content;
    document.getElementById('editorFileLabel').textContent = relPath; document.getElementById('ccActiveFilePill').textContent = name;
    updateLineNumbers(); loadFileTree(); switchCCPane('editor');
    if (name.endsWith('.html')) updateHtmlPreview();
  } catch (e) { showToast('Read failed: ' + e.message); }
}
async function saveActiveLocalFile() {
  let target = activeLocalFilePath;
  if (!target) { const name = prompt('Save new file as (inside workspace):', 'script.py'); if (!name) return; target = name; }
  try {
    const r = await fetch('/api/fs/write', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path: target, content: document.getElementById('codeEditor').value }) });
    const d = await r.json(); if (d.error) return showToast(d.error);
    activeLocalFilePath = d.relpath; document.getElementById('editorFileLabel').textContent = d.relpath;
    document.getElementById('ccActiveFilePill').textContent = d.name; loadFileTree(); showToast(`Saved ${d.name} to workspace`);
  } catch (e) { showToast('Save failed: ' + e.message); }
}
async function createNewLocalFile() {
  const name = prompt('New file name (e.g. app.py or index.html):'); if (!name) return;
  const root = document.getElementById('ccRootPath').value || '.', full = root === '.' ? name : root + '/' + name;
  activeLocalFilePath = full; document.getElementById('codeEditor').value = '';
  document.getElementById('editorFileLabel').textContent = full; document.getElementById('ccActiveFilePill').textContent = name;
  updateLineNumbers(); await saveActiveLocalFile();
}
function updateLineNumbers() {
  const lines = document.getElementById('codeEditor').value.split('\n').length;
  let out = ''; for (let i = 1; i <= lines; i++) out += i + '\n';
  document.getElementById('lineGutter').textContent = out;
}
function syncGutterScroll() { document.getElementById('lineGutter').scrollTop = document.getElementById('codeEditor').scrollTop; }
function insertSlash(cmd) { const inp = document.getElementById('ccPromptInput'); inp.value = cmd + inp.value; inp.focus(); }
function renderCCSessions() {
  document.getElementById('ccSessionsList').innerHTML = ccSessions.map(s => `<div class="chat-item ${s.id === activeCCSessionId ? 'active' : ''}" onclick="activeCCSessionId='${s.id}';document.getElementById('ccSessionTitle').textContent='${esc(s.title)}';renderCCSessions();"><span class="chat-dot"></span><span class="chat-title-text">${esc(s.title)}</span></div>`).join('');
}
function newCodeSession() {
  const id = 's_' + Date.now(); ccSessions.unshift({ id, title: 'Session ' + (ccSessions.length + 1) }); activeCCSessionId = id;
  document.getElementById('ccAgentLog').innerHTML = `<div class="cc-agent-msg ai"><strong>New Geode Code Session</strong> started.</div>`;
  renderCCSessions();
}
function switchCCPane(pane, btn) {
  document.querySelectorAll('.cc-subpane').forEach(p => p.classList.remove('active')); document.getElementById('ccpane-' + pane).classList.add('active');
  document.querySelectorAll('.cc-tab-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active'); else document.querySelector(`.cc-tab-btn[data-ccpane="${pane}"]`).classList.add('active');
  if (pane === 'browser') updateHtmlPreview();
}
function buildSimpleDiff(oldStr, newStr) {
  const a = oldStr.split('\n'), b = newStr.split('\n'), max = Math.max(a.length, b.length);
  let html = '';
  for (let i = 0; i < max; i++) {
    if (a[i] === b[i]) html += `<div class="diff-line">  ${esc(a[i] ?? '')}</div>`;
    else { if (a[i] !== undefined) html += `<div class="diff-line diff-del">- ${esc(a[i])}</div>`; if (b[i] !== undefined) html += `<div class="diff-line diff-add">+ ${esc(b[i])}</div>`; }
  }
  return html;
}
async function runCCAgent() {
  const inp = document.getElementById('ccPromptInput'), prompt = inp.value.trim(); if (!prompt) return;
  inp.value = '';
  const log = document.getElementById('ccAgentLog'), tid = 't_' + Date.now();
  log.innerHTML += `<div class="cc-agent-msg user">${esc(prompt)}</div><div class="cc-agent-msg ai" id="${tid}"><div class="thinking-dots"><span></span><span></span><span></span><em style="margin-left:4px;font-style:normal;">Analyzing with ${state.model.label}...</em></div></div>`;
  log.scrollTop = log.scrollHeight;
  const currentCode = document.getElementById('codeEditor').value, fileName = document.getElementById('ccActiveFilePill').textContent, perm = document.getElementById('ccPermMode').value;

  try {
    if (/^\/(review|explain)/i.test(prompt)) {
      const sys = `You are Geode Code, a senior staff software engineer. Perform a concise, high-signal ${prompt.startsWith('/review') ? 'bug, logic, and security code review' : 'technical explanation'} of ${fileName}.`;
      const res = await callPuterNonStream([{ role: 'system', content: sys }, { role: 'user', content: `File: ${fileName}\n\n${currentCode}\n\nRequest: ${prompt}` }], state.model.id);
      document.getElementById(tid).innerHTML = mdToHtml(getPuterText(res));
    } else {
      const sys = `You are Geode Code, an expert agentic coding assistant. Edit or write complete, production-ready code for ${fileName}. Return ONLY the complete updated raw code with NO markdown fences or extra text.`;
      const res = await callPuterNonStream([{ role: 'system', content: sys }, { role: 'user', content: `Current ${fileName}:\n${currentCode}\n\nTask:\n${prompt}` }], state.model.id);
      const updated = getPuterText(res).replace(/^```[a-z]*\n?/i, '').replace(/```$/i, '').trim();
      pendingCCCode = updated; document.getElementById('ccDiffViewer').innerHTML = buildSimpleDiff(currentCode, updated);
      if (perm === 'acceptEdits' || perm === 'auto') {
        document.getElementById('codeEditor').value = updated; updateLineNumbers();
        document.getElementById(tid).innerHTML = `<strong>Applied edits</strong> to <code>${esc(fileName)}</code>. Inspect the diff or click <strong>Save Disk</strong>.`;
        if (fileName.endsWith('.html')) { updateHtmlPreview(); switchCCPane('browser'); } else switchCCPane('diff');
      } else {
        document.getElementById(tid).innerHTML = `<strong>Proposed diff ready</strong> for <code>${esc(fileName)}</code>. Review in the <em>Diff</em> tab and click <strong>Accept Edits</strong>.`;
        switchCCPane('diff');
      }
    }
  } catch (e) { document.getElementById(tid).innerHTML = `<span style="color:#ff7b7b;">Error: ${esc(e.message)}</span>`; }
  log.scrollTop = log.scrollHeight;
}
function acceptCCDiff() { if (!pendingCCCode) return showToast('No pending diff'); document.getElementById('codeEditor').value = pendingCCCode; pendingCCCode = null; updateLineNumbers(); document.getElementById('ccDiffViewer').innerHTML = '<div style="color:#86EFAC;padding:12px;">✓ Changes accepted into editor.</div>'; showToast('Diff accepted'); }
function rejectCCDiff() { pendingCCCode = null; document.getElementById('ccDiffViewer').innerHTML = '<div style="color:var(--text-secondary);padding:12px;">Changes discarded.</div>'; showToast('Diff rejected'); }
async function executeCode() {
  const fname = document.getElementById('ccActiveFilePill').textContent, code = document.getElementById('codeEditor').value, out = document.getElementById('termOutput');
  if (fname.endsWith('.html')) { updateHtmlPreview(); switchCCPane('browser'); return; }
  switchCCPane('terminal'); out.textContent = `Running ${fname} with Python 3...\n`;
  try {
    const r = await fetch('/api/run-code', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code }) });
    const d = await r.json(); out.textContent = (d.stdout || '') + (d.stderr ? '\n[STDERR]\n' + d.stderr : '') || '(Finished with no output)';
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}
async function runGitStatus() { switchCCPane('terminal'); document.getElementById('termCmdInput').value = 'git status'; await runShellCmd(); }
async function runShellCmd() {
  const inp = document.getElementById('termCmdInput'), cmd = inp.value.trim(); if (!cmd) return;
  inp.value = ''; const out = document.getElementById('termOutput'); out.textContent += `\n$ ${cmd}\n`;
  try {
    const r = await fetch('/api/shell', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cmd }) });
    const d = await r.json(); out.textContent += (d.stdout || '') + (d.stderr || '') + (d.error ? d.error + '\n' : '');
  } catch (e) { out.textContent += 'Error: ' + e.message + '\n'; }
  out.scrollTop = out.scrollHeight;
}
function updateHtmlPreview() { document.getElementById('htmlPreview').srcdoc = document.getElementById('codeEditor').value; }

// ==================== LIBRARY, STUDIOS, PLUGINS, PROJECTS, COWORK ====================
function setLibTab(t) { libTab = t; document.querySelectorAll('.lib-tab').forEach(b => b.classList.toggle('active', b.dataset.libtab === t)); document.getElementById('makeNewSection').style.display = t === 'Chats' ? 'none' : 'block'; renderLibrary(); }
function setLibLayout(l) { libLayout = l; document.getElementById('libGridBtn').classList.toggle('active', l === 'grid'); document.getElementById('libListBtn').classList.toggle('active', l === 'list'); renderLibrary(); }
function toggleNewArtifactMenu(e) { e.stopPropagation(); closePopMenus(); const m = document.getElementById('newArtifactMenu'), r = e.currentTarget.getBoundingClientRect(); m.style.left = Math.max(12, r.right - 225) + 'px'; m.style.top = (r.bottom + 6) + 'px'; m.classList.toggle('open'); }
function closePopMenus() { document.getElementById('modelMenu').classList.remove('open'); document.getElementById('newArtifactMenu').classList.remove('open'); document.getElementById('plusMenu').classList.remove('open'); }

function renderLibrary() {
  const q = (document.getElementById('libSearch').value || '').toLowerCase(), typeFilter = document.getElementById('libTypeFilter').value, container = document.getElementById('libraryContent');
  if (libTab === 'Chats') {
    const chats = state.chats.filter(c => c.title.toLowerCase().includes(q));
    container.innerHTML = `<div class="cards-list">${chats.map(c => `<div class="list-row-item" onclick="openChatById('${c.id}')"><div><strong>${esc(c.title)}</strong><div style="font-size:12px;color:var(--text-muted);">${c.messages.length} messages · ${esc(c.updated || 'Recent')}</div></div><span style="font-size:12px;color:var(--text-secondary);">Open →</span></div>`).join('') || '<div style="color:var(--text-muted);padding:20px;">No chats yet.</div>'}</div>`;
    return;
  }
  if (libTab === 'Recents') {
    const combined = [...state.artifacts.map(a => ({ kind: a.type || 'Artifact', id: a.id, title: a.title, updated: a.updated, isChat: false })), ...state.chats.map(c => ({ kind: 'Chat', id: c.id, title: c.title, updated: c.updated || 'Recent', isChat: true }))].filter(x => x.title.toLowerCase().includes(q));
    container.innerHTML = `<div class="cards-list">${combined.map(i => `<div class="list-row-item" onclick="${i.isChat ? `openChatById('${i.id}')` : `openArtifactItem('${i.id}')`}"><div style="display:flex;align-items:center;gap:10px;"><span class="beta-badge">${esc(i.kind)}</span><strong>${esc(i.title)}</strong></div><span style="font-size:12px;color:var(--text-muted);">${esc(i.updated)}</span></div>`).join('')}</div>`;
    return;
  }
  const list = state.artifacts.filter(a => (typeFilter === 'All' || (a.type || 'Code') === typeFilter) && a.title.toLowerCase().includes(q));
  if (libLayout === 'list') {
    container.innerHTML = `<div class="cards-list">${list.map(a => `<div class="list-row-item" onclick="openArtifactItem('${a.id}')"><div style="display:flex;align-items:center;gap:10px;"><span class="beta-badge">${esc(a.type)}</span><strong>${esc(a.title)}</strong></div><span style="font-size:12px;color:var(--text-muted);">${esc(a.updated)}</span></div>`).join('')}</div>`;
    return;
  }
  container.innerHTML = `<div class="cards-grid">${list.map(a => `<div class="artifact-card-box" onclick="openArtifactItem('${a.id}')">${a.type === 'Image' ? `<div class="artifact-code-thumb" style="padding:0;"><img src="${a.content}" style="width:100%;height:100%;object-fit:cover;"/></div>` : `<div class="artifact-code-thumb">${esc(String(a.content).replace(/<[^>]+>/g,' ').slice(0,260))}</div>`}<div class="artifact-caption"><div><div style="font-size:13.5px;font-weight:500;">${esc(a.title)}</div><div style="font-size:12px;color:var(--text-muted);margin-top:3px;">${esc(a.updated)}</div></div><span class="beta-badge">${esc(a.type)}</span></div></div>`).join('')}</div>`;
}
function openArtifactItem(id) {
  const a = state.artifacts.find(x => x.id === id); if (!a) return;
  if (a.type === 'Code') { document.getElementById('codeEditor').value = a.content; switchView('code'); return; }
  openStudio(a.type === 'Image' ? 'Design' : (a.type || 'Docs'), a);
}

function openStudio(type, existing = null) {
  activeStudioType = type; activeStudioId = existing ? existing.id : null;
  document.getElementById('studioBadge').textContent = type;
  document.getElementById('studioTitleInput').value = existing ? existing.title : `Untitled ${type}`;
  document.getElementById('studioModal').classList.add('open');
  const tb = document.getElementById('studioToolbar'), body = document.getElementById('studioBody');

  if (type === 'Docs') {
    tb.innerHTML = `<button class="mini-btn" onclick="document.execCommand('bold')"><b>B</b></button><button class="mini-btn" onclick="document.execCommand('italic')"><i>I</i></button><button class="mini-btn" onclick="document.execCommand('formatBlock',false,'H1')">H1</button><button class="mini-btn" onclick="document.execCommand('insertUnorderedList')">• List</button><button class="mini-btn" onclick="window.print()">Print / PDF</button>`;
    body.innerHTML = `<div class="docs-page"><div class="docs-paper" id="docsPaper" contenteditable="true">${existing ? existing.content : '<h1>Untitled Document</h1><p>Start writing or click <strong>✦ AI Generate</strong> above.</p>'}</div></div>`;
  } else if (type === 'Slides') {
    slidesData = existing ? (tryJson(existing.content) || slidesData) : [{ title: 'Geode Presentation', body: '• Edit any slide directly\n• Click ✦ AI Generate to build a full deck' }];
    activeSlideIdx = 0;
    tb.innerHTML = `<button class="mini-btn" onclick="addSlide()">+ Add Slide</button><button class="mini-btn" onclick="deleteSlide()">Delete</button><button class="mini-btn" onclick="slideTheme++;renderSlidesStudio()">Theme</button><button class="mini-btn" onclick="document.getElementById('slideCanvas').requestFullscreen?.()">▶ Present</button>`;
    body.innerHTML = `<div class="slides-rail" id="slidesRail"></div><div class="slide-stage-wrap"><div class="slide-canvas" id="slideCanvas"></div></div>`;
    renderSlidesStudio();
  } else if (type === 'Sheets') {
    sheetGrid = existing ? (tryJson(existing.content) || {}) : { A1:'Item', B1:'Qty', C1:'Price', D1:'Total', A2:'Server', B2:'2', C2:'25', D2:'=B2*C2', A3:'Total', D3:'=SUM(D2:D2)' };
    tb.innerHTML = `<span style="font-size:12px;color:var(--text-secondary);">Formulas: <code>=SUM(D2:D5)</code>, <code>=AVG(...)</code>, <code>=B2*C2</code></span>`;
    body.innerHTML = `<div class="sheets-wrap" id="sheetsWrap"></div>`;
    renderSheetsStudio();
  } else if (type === 'Design') {
    if (existing && existing.type === 'Image') designState.bgUrl = existing.content;
    else if (existing) designState = tryJson(existing.content) || designState;
    tb.innerHTML = `<span style="font-size:12px;color:var(--text-secondary);">Design Studio + Pollinations.ai Backgrounds</span>`;
    body.innerHTML = `<div class="design-sidebar"><label style="font-size:12px;color:var(--text-secondary);">Headline</label><input class="plugin-search" style="min-width:0;" id="desTitle" value="${esc(designState.title)}" oninput="designState.title=this.value;drawDesignCanvas()"/><label style="font-size:12px;color:var(--text-secondary);">Subtitle</label><input class="plugin-search" style="min-width:0;" id="desSub" value="${esc(designState.subtitle)}" oninput="designState.subtitle=this.value;drawDesignCanvas()"/><input type="color" value="${designState.accent}" oninput="designState.accent=this.value;drawDesignCanvas()"/><input class="plugin-search" style="min-width:0;" id="desPrompt" placeholder="Pollinations background prompt..."/><button class="btn-accent" onclick="genDesignBg()">✦ Generate BG</button></div><div class="canvas-workspace"><canvas id="designCanvas" width="800" height="500" style="max-width:100%;border-radius:12px;"></canvas></div>`;
    drawDesignCanvas();
  } else if (type === 'Whiteboard') {
    tb.innerHTML = `<button class="mini-btn" onclick="wbTool='pen'">Pen</button><button class="mini-btn" onclick="wbTool='rect'">Rect</button><button class="mini-btn" onclick="wbTool='circle'">Circle</button><button class="mini-btn" onclick="wbTool='eraser'">Eraser</button><input type="color" value="#D97757" onchange="wbColor=this.value"/><input type="range" min="1" max="16" value="3" onchange="wbSize=+this.value"/><button class="mini-btn" onclick="clearWhiteboard()">Clear</button>`;
    body.innerHTML = `<div class="canvas-workspace"><canvas id="wbCanvas" width="1100" height="620" style="background:#161615;border:1px solid var(--border-composer);border-radius:12px;cursor:crosshair;max-width:100%;"></canvas></div>`;
    initWhiteboard(existing ? existing.content : null);
  }
}
function closeStudio() { document.getElementById('studioModal').classList.remove('open'); }
function tryJson(s) { try { return JSON.parse(s); } catch { return null; } }

const SLIDE_THEMES = [{ bg:'linear-gradient(135deg,#1E1E1C,#2A2622)', fg:'#ECEBE6' }, { bg:'linear-gradient(135deg,#0F172A,#1E3A8A)', fg:'#F8FAFC' }, { bg:'linear-gradient(135deg,#F5F3EE,#E5E0D5)', fg:'#1A1A18' }];
function renderSlidesStudio() {
  document.getElementById('slidesRail').innerHTML = slidesData.map((s, i) => `<div class="slide-thumb ${i === activeSlideIdx ? 'active' : ''}" onclick="activeSlideIdx=${i};renderSlidesStudio()"><strong>${i+1}. ${esc(s.title)}</strong></div>`).join('');
  const cur = slidesData[activeSlideIdx], th = SLIDE_THEMES[slideTheme % SLIDE_THEMES.length], c = document.getElementById('slideCanvas');
  c.style.background = th.bg; c.style.color = th.fg;
  c.innerHTML = `<input class="slide-h1" value="${esc(cur.title)}" oninput="slidesData[${activeSlideIdx}].title=this.value"/><textarea class="slide-body-edit" oninput="slidesData[${activeSlideIdx}].body=this.value">${esc(cur.body)}</textarea>`;
}
function addSlide() { slidesData.push({ title: 'New Slide', body: '• Key point' }); activeSlideIdx = slidesData.length - 1; renderSlidesStudio(); }
function deleteSlide() { if (slidesData.length > 1) { slidesData.splice(activeSlideIdx, 1); activeSlideIdx = Math.max(0, activeSlideIdx - 1); renderSlidesStudio(); } }

function evalCell(val, depth = 0) {
  if (typeof val !== 'string' || !val.startsWith('=') || depth > 5) return val ?? '';
  let expr = val.slice(1).toUpperCase().trim();
  expr = expr.replace(/(SUM|AVG)\(([A-H])(\d+):([A-H])(\d+)\)/g, (_, fn, c1, r1, c2, r2) => {
    const nums = [];
    for (let c = c1.charCodeAt(0); c <= c2.charCodeAt(0); c++) for (let r = +r1; r <= +r2; r++) {
      const v = parseFloat(evalCell(sheetGrid[String.fromCharCode(c) + r] || '0', depth + 1)); if (!isNaN(v)) nums.push(v);
    }
    const sum = nums.reduce((a, b) => a + b, 0); return fn === 'AVG' ? (nums.length ? sum / nums.length : 0) : sum;
  });
  expr = expr.replace(/([A-H])(\d+)/g, (_, c, r) => { const v = parseFloat(evalCell(sheetGrid[c + r] || '0', depth + 1)); return isNaN(v) ? 0 : v; });
  try { return Function('"use strict";return (' + expr + ')')(); } catch { return '#ERR'; }
}
function renderSheetsStudio() {
  const cols = ['A','B','C','D','E','F','G','H'];
  let html = `<table class="sheet-table"><thead><tr><th style="width:40px;">#</th>${cols.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>`;
  for (let r = 1; r <= 14; r++) {
    html += `<tr><th>${r}</th>`;
    cols.forEach(c => { const k = c + r, raw = sheetGrid[k] ?? ''; html += `<td><input class="sheet-cell" value="${esc(evalCell(raw))}" onfocus="this.value='${esc(raw)}'" onblur="sheetGrid['${k}']=this.value;renderSheetsStudio()"/></td>`; });
    html += `</tr>`;
  }
  document.getElementById('sheetsWrap').innerHTML = html + `</tbody></table>`;
}

function drawDesignCanvas() {
  const canvas = document.getElementById('designCanvas'); if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const overlay = () => { ctx.fillStyle='rgba(0,0,0,0.42)'; ctx.fillRect(0,0,800,500); ctx.fillStyle=designState.accent; ctx.fillRect(54,165,64,6); ctx.fillStyle='#fff'; ctx.font='600 52px "Source Serif 4",Georgia,serif'; ctx.fillText(designState.title,54,240); ctx.fillStyle='#E2E8F0'; ctx.font='400 22px Inter,sans-serif'; ctx.fillText(designState.subtitle,54,290); };
  if (designState.bgUrl) { const img = new Image(); img.crossOrigin='anonymous'; img.onload=()=>{ctx.drawImage(img,0,0,800,500);overlay();}; img.onerror=()=>{ctx.fillStyle='#1E293B';ctx.fillRect(0,0,800,500);overlay();}; img.src=designState.bgUrl; }
  else { const g = ctx.createLinearGradient(0,0,800,500); g.addColorStop(0,'#1E293B'); g.addColorStop(1,'#0F172A'); ctx.fillStyle=g; ctx.fillRect(0,0,800,500); overlay(); }
}
function genDesignBg() { const p = document.getElementById('desPrompt').value.trim(); if (!p) return; showToast('Generating via Pollinations...'); designState.bgUrl = buildPollinationsUrl(p); drawDesignCanvas(); }

function initWhiteboard(dataUrl) {
  const c = document.getElementById('wbCanvas'), ctx = c.getContext('2d');
  ctx.fillStyle = '#161615'; ctx.fillRect(0, 0, c.width, c.height);
  if (dataUrl && dataUrl.startsWith('data:image')) { const img = new Image(); img.onload = () => ctx.drawImage(img, 0, 0); img.src = dataUrl; }
  let sx = 0, sy = 0, snap = null;
  const pos = e => { const r = c.getBoundingClientRect(); return [(e.clientX - r.left) * (c.width / r.width), (e.clientY - r.top) * (c.height / r.height)]; };
  c.onmousedown = e => { wbDrawing = true; [sx, sy] = pos(e); snap = ctx.getImageData(0, 0, c.width, c.height); ctx.beginPath(); ctx.moveTo(sx, sy); };
  c.onmousemove = e => {
    if (!wbDrawing) return; const [x, y] = pos(e);
    ctx.strokeStyle = wbTool === 'eraser' ? '#161615' : wbColor; ctx.lineWidth = wbTool === 'eraser' ? wbSize * 5 : wbSize; ctx.lineCap = 'round';
    if (wbTool === 'pen' || wbTool === 'eraser') { ctx.lineTo(x, y); ctx.stroke(); }
    else { ctx.putImageData(snap, 0, 0); ctx.beginPath(); if (wbTool === 'rect') ctx.strokeRect(sx, sy, x - sx, y - sy); if (wbTool === 'circle') { ctx.arc(sx, sy, Math.hypot(x - sx, y - sy), 0, Math.PI * 2); ctx.stroke(); } }
  };
  c.onmouseup = () => { wbDrawing = false; };
}
function clearWhiteboard() { const c = document.getElementById('wbCanvas'); const ctx = c.getContext('2d'); ctx.fillStyle = '#161615'; ctx.fillRect(0, 0, c.width, c.height); }

async function studioAIAssist() {
  const topic = prompt(`What should ${state.model.label} generate for this ${activeStudioType}?`); if (!topic) return;
  showToast(`Generating ${activeStudioType}...`);
  try {
    if (activeStudioType === 'Docs') {
      const r = await callPuterNonStream(`Write clean HTML body tags (h1, h2, p, ul, li) about: ${topic}`, state.model.id);
      document.getElementById('docsPaper').innerHTML = getPuterText(r).replace(/^```[a-z]*\n?/i,'').replace(/```$/,'');
    } else if (activeStudioType === 'Slides') {
      const r = await callPuterNonStream(`Return ONLY a JSON array of 4 slide objects [{"title":"...","body":"• ..."}] about: ${topic}`, state.model.id);
      const parsed = tryJson(getPuterText(r).replace(/^```[a-z]*\n?/i,'').replace(/```$/,''));
      if (Array.isArray(parsed) && parsed.length) { slidesData = parsed; activeSlideIdx = 0; renderSlidesStudio(); }
    } else if (activeStudioType === 'Sheets') {
      const r = await callPuterNonStream(`Return ONLY a flat JSON object of cells {"A1":"...","B1":"..."} for: ${topic}`, state.model.id);
      const parsed = tryJson(getPuterText(r).replace(/^```[a-z]*\n?/i,'').replace(/```$/,''));
      if (parsed) { sheetGrid = parsed; renderSheetsStudio(); }
    } else if (activeStudioType === 'Design') {
      designState.title = topic.slice(0, 28).toUpperCase(); designState.bgUrl = buildPollinationsUrl(topic + ', graphic design background');
      document.getElementById('desTitle').value = designState.title; drawDesignCanvas();
    }
    showToast('Generated!');
  } catch (e) { showToast('AI error: ' + e.message); }
}

function saveStudioToLibrary() {
  const title = document.getElementById('studioTitleInput').value.trim() || `Untitled ${activeStudioType}`;
  let content = '';
  if (activeStudioType === 'Docs') content = document.getElementById('docsPaper').innerHTML;
  else if (activeStudioType === 'Slides') content = JSON.stringify(slidesData);
  else if (activeStudioType === 'Sheets') content = JSON.stringify(sheetGrid);
  else if (activeStudioType === 'Design') content = JSON.stringify(designState);
  else if (activeStudioType === 'Whiteboard') content = document.getElementById('wbCanvas').toDataURL('image/png');
  if (activeStudioId) { const i = state.artifacts.findIndex(a => a.id === activeStudioId); if (i >= 0) state.artifacts[i] = { ...state.artifacts[i], title, content, updated: 'Edited just now' }; }
  else { activeStudioId = 'a_' + Date.now(); state.artifacts.unshift({ id: activeStudioId, type: activeStudioType, title, updated: 'Edited just now', content }); }
  saveState(); renderLibrary(); showToast(`Saved "${title}"`);
}
function exportStudioFile() {
  const title = (document.getElementById('studioTitleInput').value || 'export').replace(/[^a-z0-9_-]/gi, '_');
  if (activeStudioType === 'Design' || activeStudioType === 'Whiteboard') { const c = document.getElementById(activeStudioType === 'Design' ? 'designCanvas' : 'wbCanvas'); const a = document.createElement('a'); a.href = c.toDataURL('image/png'); a.download = title + '.png'; a.click(); return; }
  if (activeStudioType === 'Sheets') { const cols = ['A','B','C','D','E','F','G','H']; let csv = ''; for (let r = 1; r <= 14; r++) csv += cols.map(c => `"${String(evalCell(sheetGrid[c+r]||'')).replace(/"/g,'""')}"`).join(',') + '\n'; downloadText(title + '.csv', csv); return; }
  if (activeStudioType === 'Docs') { downloadText(title + '.html', document.getElementById('docsPaper').innerHTML); return; }
  if (activeStudioType === 'Slides') { downloadText(title + '.json', JSON.stringify(slidesData, null, 2)); }
}
function downloadText(f, t) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([t], { type: 'text/plain' })); a.download = f; a.click(); }

function setPluginFilter(f, btn) { pluginFilter = f; btn.parentElement.querySelectorAll('.mode-pill').forEach(b => b.classList.remove('active')); btn.classList.add('active'); renderPlugins(); }
function renderPlugins() {
  const q = (document.getElementById('pluginSearch').value || '').toLowerCase(), active = state.plugins.filter(p => p.on);
  document.getElementById('activePluginsCount').textContent = `${active.length} active`;
  document.getElementById('yourPluginsSummary').textContent = active.length ? 'Included: ' + active.map(p => p.name).join(', ') : 'No plugins enabled yet.';
  const filtered = state.plugins.filter(p => (pluginFilter === 'All' || p.type === pluginFilter) && (!pluginCat || p.cat === pluginCat) && (p.name.toLowerCase().includes(q) || p.desc.toLowerCase().includes(q)));
  document.getElementById('pluginsSections').innerHTML = ['Popular plugins', 'Popular workflows'].map(sec => {
    const items = filtered.filter(p => p.sec === sec); if (!items.length) return '';
    return `<div class="plugin-sec-head"><span>${sec}</span><span style="font-size:12px;color:var(--text-secondary);font-weight:400;">${items.length} available</span></div><div class="plugins-2col">${items.map(p => `<div class="plugin-item"><div class="plugin-logo">${BRAND_ICONS[p.id] || BRAND_ICONS['frontend-design']}</div><div class="plugin-body"><div class="plugin-title">${esc(p.name)} <span class="verified-dot">✓</span></div><div class="plugin-desc">${esc(p.desc)}</div><div class="plugin-sub">${p.type} · By ${esc(p.by)}</div></div><div class="plugin-actions">${p.on ? `<button class="plugin-toggle" onclick="usePluginNow('${p.id}')">Use</button>` : ''}<button class="plugin-toggle ${p.on ? 'on' : ''}" onclick="togglePlugin('${p.id}')">${p.on ? 'Enabled' : 'Add'}</button></div></div>`).join('')}</div>`;
  }).join('');
  document.getElementById('pluginCatsGrid').innerHTML = PLUGIN_CATS.map(c => `<button class="cat-btn ${pluginCat === c ? 'active' : ''}" onclick="pluginCat=(pluginCat==='${c}'?'':'${c}');renderPlugins()">${esc(c)}</button>`).join('');
}
function togglePlugin(id) { const p = state.plugins.find(x => x.id === id); if (!p) return; p.on = !p.on; saveState(); renderPlugins(); showToast(p.on ? `Enabled ${p.name}` : `Disabled ${p.name}`); }
function usePluginNow(id) {
  const p = state.plugins.find(x => x.id === id); if (!p) return;
  if (id === 'pollinations') { switchView('chat'); if (!imageGenMode) toggleImageGenMode(); return; }
  if (id === 'local-py' || id === 'github' || id === 'superpowers') { switchView('code'); return; }
  if (id === 'google-sheets') { openStudio('Sheets'); return; }
  if (id === 'google-docs') { openStudio('Docs'); return; }
  if (id === 'canva' || id === 'figma') { openStudio('Design'); return; }
  launchPrompt(`Use the ${p.name} plugin (${p.desc}) to help me.`);
}
function addCustomPlugin() {
  const name = prompt('Plugin or MCP tool name:'); if (!name) return;
  const desc = prompt('Description:') || 'Custom local plugin';
  state.plugins.unshift({ id: 'cp_' + Date.now(), sec: 'Popular workflows', name, desc, type: 'Skill', by: state.user.name, cat: 'Automation & workflows', on: true });
  saveState(); renderPlugins(); showToast(`Added "${name}"`);
}

function setMode(m) {
  workMode = m;
  document.getElementById('pillChat').classList.toggle('active', m === 'chat');
  document.getElementById('pillCowork').classList.toggle('active', m === 'cowork');
  document.getElementById('coworkPanel').classList.toggle('show', m === 'cowork');
}
async function scanLocalFolder() {
  const path = document.getElementById('coworkPathInput').value || '.', log = document.getElementById('coworkLog');
  log.textContent = 'Scanning folder...';
  try {
    const r = await fetch('/api/cowork/scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path }) });
    const d = await r.json(); if (d.error) throw new Error(d.error);
    log.innerHTML = `<div style="color:#86EFAC;">✓ Indexed ${d.files.length} items in ${esc(d.resolved)}</div>`;
    attachments.push({ name: 'cowork_folder_index.txt', content: d.files.join('\n') }); renderChips();
  } catch (e) { log.innerHTML = `<div style="color:#ff7b7b;">✕ ${esc(e.message)}</div>`; }
}

function saveNewProject() { const t = document.getElementById('newProjTitle').value.trim(), ins = document.getElementById('newProjInstr').value.trim(); if (!t) return; state.projects.unshift({ id: 'p_' + Date.now(), title: t, instr: ins }); saveState(); closeModal('newProjectModal'); renderProjects(); showToast(`Created "${t}"`); }
function sortProjects() { state.projects.reverse(); saveState(); renderProjects(); }
function renderProjects() {
  const box = document.getElementById('projectsBody');
  if (!state.projects.length) { box.innerHTML = `<div class="projects-empty"><h3>Looking to start a project?</h3><p>Upload materials, set custom instructions, and organize conversations in one space.</p><button class="btn-dark" onclick="openModal('newProjectModal')">New project</button></div>`; return; }
  box.innerHTML = `<div class="cards-grid">${state.projects.map(p => `<div class="surface-card" onclick="launchPrompt('Project: ${esc(p.title)}. Instructions: ${esc(p.instr)}')"><strong style="font-size:15px;">${esc(p.title)}</strong><p style="font-size:12.5px;color:var(--text-secondary);margin-top:6px;">${esc(p.instr || 'Custom project workspace')}</p></div>`).join('')}</div>`;
}

function openModal(id) { document.getElementById(id).classList.add('open'); }
function closeModal(id) { document.getElementById(id).classList.remove('open'); }
function openSearchPalette(tab) { openModal('searchModal'); if (tab) { palTab = tab; document.querySelectorAll('.pal-tab').forEach(b => b.classList.toggle('active', b.textContent === tab)); } palIndex = 0; document.getElementById('paletteInput').value = ''; renderSearchPalette(); setTimeout(() => document.getElementById('paletteInput').focus(), 40); }
function setPalTab(t, btn) { palTab = t; palIndex = 0; document.querySelectorAll('.pal-tab').forEach(b => b.classList.remove('active')); btn.classList.add('active'); renderSearchPalette(); }
function renderSearchPalette() {
  const q = (document.getElementById('paletteInput').value || '').toLowerCase();
  let items = [];
  if (palTab === 'All' || palTab === 'Chats') items.push(...state.chats.map(c => ({ label: c.title, kind: 'Chat', act: () => openChatById(c.id) })));
  if (palTab === 'All' || palTab === 'Artifacts') items.push(...state.artifacts.map(a => ({ label: a.title, kind: a.type, act: () => openArtifactItem(a.id) })));
  if (palTab === 'All' || palTab === 'Projects') items.push(...state.projects.map(p => ({ label: p.title, kind: 'Project', act: () => switchView('projects') })));
  if (palTab === 'Sessions') items.push(...ccSessions.map(s => ({ label: s.title, kind: 'Code', act: () => switchView('code') })));
  items = items.filter(x => x.label.toLowerCase().includes(q)); window._palItems = items;
  let html = `<div class="palette-group-label">${palTab} (${items.length})</div>`;
  items.slice(0, 10).forEach((it, idx) => { html += `<div class="palette-row ${idx === palIndex ? 'focused' : ''}" onclick="closeModal('searchModal');window._palItems[${idx}].act();"><div style="display:flex;align-items:center;gap:10px;min-width:0;"><span class="beta-badge">${esc(it.kind)}</span><span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(it.label)}</span></div>${idx === palIndex ? '<span class="enter-badge">↵</span>' : ''}</div>`; });
  document.getElementById('paletteList').innerHTML = html;
}

function toggleModelDropdown(e) { e.stopPropagation(); closePopMenus(); const m = document.getElementById('modelMenu'), r = e.currentTarget.getBoundingClientRect(); m.style.left = Math.max(12, Math.min(r.left - 50, window.innerWidth - 315)) + 'px'; m.style.top = Math.max(12, r.top - 410) + 'px'; m.classList.add('open'); }
function selectModel(id, label) { state.model.id = id; state.model.label = label; saveState(); syncUI(); closePopMenus(); }
function selectEffort(e) { state.model.effort = e; saveState(); syncUI(); }
document.addEventListener('click', closePopMenus);

function openAccountModal() { document.getElementById('accNameInput').value = state.user.name || ''; document.getElementById('pollinationsKeyInput').value = state.user.pollinationsKey || ''; openModal('accountModal'); }
function saveProfile() { const v = document.getElementById('accNameInput').value.trim(); if (v) state.user.name = v; state.user.pollinationsKey = document.getElementById('pollinationsKeyInput').value.trim(); saveState(); syncUI(); closeModal('accountModal'); showToast('Settings saved'); }
async function loginPuter() {
  try { await puter.auth.signIn(); const u = await puter.auth.getUser(); if (u && u.username) { state.user.name = u.username; saveState(); syncUI(); document.getElementById('puterStatusMsg').textContent = `Signed in as ${u.username}`; showToast(`Signed in as ${u.username}`); } }
  catch { document.getElementById('puterStatusMsg').textContent = 'Sign-in cancelled.'; }
}

function launchPrompt(p) { startNewChat(); document.getElementById('composerInput').value = p; sendChatMessage(); }
function pickModelAndChat(id, label) { selectModel(id, label); startNewChat(); }

function toggleDictation() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition; if (!SR) return showToast('Speech recognition unavailable');
  const btn = document.getElementById('micBtn');
  if (recognizer) { recognizer.stop(); recognizer = null; btn.classList.remove('recording'); return; }
  recognizer = new SR(); recognizer.lang = 'en-US'; btn.classList.add('recording');
  recognizer.onresult = (e) => { const inp = document.getElementById('composerInput'); inp.value = (inp.value + ' ' + e.results[0][0].transcript).trim(); updateSendVisibility(); };
  recognizer.onend = () => { recognizer = null; btn.classList.remove('recording'); };
  recognizer.start();
}
function toggleVoiceReadout() { voiceReadout = !voiceReadout; document.getElementById('waveBtn').style.color = voiceReadout ? 'var(--accent)' : ''; showToast(voiceReadout ? 'Voice read-aloud ON' : 'Voice read-aloud OFF'); }

function mdToHtml(md) {
  let h = esc(md);
  h = h.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => {
    const lg = lang || 'code';
    return `<pre><div class="code-bar"><span>${lg}</span><div class="code-bar-actions"><button class="mini-btn" onclick="copyPre(this)">Copy</button><button class="mini-btn" onclick="sendToCodeIDE(this,'${lg}')">Open in Code</button></div></div><code>${code}</code></pre>`;
  });
  h = h.replace(/`([^`]+)`/g, '<code class="inline">$1</code>');
  h = h.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  h = h.replace(/\n\n/g, '</p><p>').replace(/\n/g, '<br/>');
  return '<p>' + h + '</p>';
}
function copyPre(btn) { navigator.clipboard.writeText(btn.closest('pre').querySelector('code').innerText); btn.textContent = 'Copied'; setTimeout(() => btn.textContent = 'Copy', 1300); }
function sendToCodeIDE(btn, lang) {
  document.getElementById('codeEditor').value = btn.closest('pre').querySelector('code').innerText;
  document.getElementById('ccActiveFilePill').textContent = lang.toLowerCase().includes('html') ? 'index.html' : 'main.py';
  switchView('code'); updateLineNumbers();
  if (lang.toLowerCase().includes('html')) { updateHtmlPreview(); switchCCPane('browser'); }
}

const cInp = document.getElementById('composerInput');
function updateSendVisibility() {
  const hasText = cInp.value.trim().length > 0;
  document.getElementById('stopBtn').classList.toggle('show', isGenerating);
  document.getElementById('sendBtn').classList.toggle('show', !isGenerating && hasText);
  document.getElementById('waveBtn').style.display = (!isGenerating && !hasText) ? 'flex' : 'none';
}
cInp.addEventListener('input', () => { cInp.style.height = 'auto'; cInp.style.height = Math.min(cInp.scrollHeight, 200) + 'px'; updateSendVisibility(); });
cInp.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendChatMessage(); } });
document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openSearchPalette(); }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's' && document.getElementById('view-code').classList.contains('active')) { e.preventDefault(); saveActiveLocalFile(); }
  if (e.key === 'Escape') { document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open')); closePopMenus(); }
  if (document.getElementById('searchModal').classList.contains('open') && window._palItems) {
    if (e.key === 'ArrowDown') { e.preventDefault(); palIndex = Math.min(palIndex + 1, window._palItems.length - 1); renderSearchPalette(); }
    if (e.key === 'ArrowUp') { e.preventDefault(); palIndex = Math.max(palIndex - 1, 0); renderSearchPalette(); }
    if (e.key === 'Enter' && window._palItems[palIndex]) { e.preventDefault(); closeModal('searchModal'); window._palItems[palIndex].act(); }
  }
});

syncUI();
renderSidebarChats();
renderChatView();
</script>
</body>
</html>
"""


def safe_workspace_path(rel_or_abs: str) -> Path:
    """Resolve path safely inside WORKSPACE_ROOT to prevent path traversal."""
    candidate = Path(rel_or_abs or ".")
    resolved = (candidate if candidate.is_absolute() else (WORKSPACE_ROOT / candidate)).resolve()
    try:
        resolved.relative_to(WORKSPACE_ROOT)
    except ValueError as exc:
        raise PermissionError(f"Path outside workspace root ({WORKSPACE_ROOT})") from exc
    return resolved


class GeodeServer(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            body = HTML_CONTENT.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/pollinations-image":
            qs = urllib.parse.parse_qs(parsed.query)
            prompt = qs.get("prompt", ["minimalist geometric art"])[0]
            seed = qs.get("seed", ["42"])[0]
            key = qs.get("key", [""])[0] or os.environ.get("POLLINATIONS_API_KEY", "")
            enc = urllib.parse.quote(prompt)

            urls = []
            if key:
                urls.append(f"https://gen.pollinations.ai/image/{enc}?width=1024&height=1024&seed={seed}&nologo=true&key={urllib.parse.quote(key)}")
            urls.append(f"https://image.pollinations.ai/prompt/{enc}?width=768&height=768&seed={seed}&nologo=true")

            for url in urls:
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "GeodeOSS/1.0"})
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        img_bytes = resp.read()
                        ctype = resp.headers.get("Content-Type", "image/jpeg")
                        self.send_response(200)
                        self.send_header("Content-Type", ctype)
                        self.send_header("Content-Length", str(len(img_bytes)))
                        self.end_headers()
                        self.wfile.write(img_bytes)
                        return
                except Exception:
                    continue
            self.send_error(502, "Pollinations image generation failed.")
            return

        self.send_error(404)

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(size).decode("utf-8") if size else "{}"
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return self._json({"error": "Invalid JSON"}, 400)

        if self.path == "/api/fs/tree":
            try:
                target = safe_workspace_path(data.get("path", "."))
            except PermissionError as exc:
                return self._json({"error": str(exc)}, 403)
            if not target.exists() or not target.is_dir():
                return self._json({"error": "Folder not found"}, 404)
            items = []
            if target != WORKSPACE_ROOT:
                rel_parent = str(target.parent.relative_to(WORKSPACE_ROOT)) or "."
                items.append({"name": "..", "path": rel_parent, "is_dir": True})
            for p in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:120]:
                if p.name.startswith(".") and p.name not in (".env.example", ".gitignore"):
                    continue
                items.append({"name": p.name, "path": str(p.relative_to(WORKSPACE_ROOT)), "is_dir": p.is_dir()})
            return self._json({"resolved": str(target.relative_to(WORKSPACE_ROOT)) or ".", "items": items})

        if self.path == "/api/fs/read":
            try:
                p = safe_workspace_path(data.get("path", ""))
            except PermissionError as exc:
                return self._json({"error": str(exc)}, 403)
            if not p.exists() or not p.is_file():
                return self._json({"error": "File not found"}, 404)
            try:
                return self._json({"content": p.read_text(encoding="utf-8", errors="replace")[:200000]})
            except Exception as exc:
                return self._json({"error": str(exc)}, 400)

        if self.path == "/api/fs/write":
            try:
                p = safe_workspace_path(data.get("path", ""))
            except PermissionError as exc:
                return self._json({"error": str(exc)}, 403)
            try:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(data.get("content", ""), encoding="utf-8")
                return self._json({"relpath": str(p.relative_to(WORKSPACE_ROOT)), "name": p.name})
            except Exception as exc:
                return self._json({"error": str(exc)}, 400)

        if self.path == "/api/run-code":
            if not ALLOW_SHELL:
                return self._json({"stderr": "Local code execution disabled via --disable-shell.", "returncode": -1}, 403)
            code = data.get("code", "")
            with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
                f.write(code)
                tmp_path = f.name
            try:
                proc = subprocess.run([sys.executable, tmp_path], cwd=str(WORKSPACE_ROOT), capture_output=True, text=True, timeout=15)
                return self._json({"stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode})
            except subprocess.TimeoutExpired:
                return self._json({"stderr": "Execution timed out (15s limit).", "returncode": -1})
            except Exception as exc:
                return self._json({"stderr": str(exc), "returncode": -1})
            finally:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        if self.path == "/api/shell":
            if not ALLOW_SHELL:
                return self._json({"error": "Terminal disabled via --disable-shell."}, 403)
            cmd = data.get("cmd", "").strip()
            if not cmd:
                return self._json({"stdout": "", "stderr": ""})
            try:
                proc = subprocess.run(cmd, shell=True, cwd=str(WORKSPACE_ROOT), capture_output=True, text=True, timeout=15)
                return self._json({"stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode})
            except subprocess.TimeoutExpired:
                return self._json({"stderr": "Command timed out (15s).\n"})
            except Exception as exc:
                return self._json({"stderr": str(exc) + "\n"})

        if self.path == "/api/cowork/scan":
            try:
                target = safe_workspace_path(data.get("path", "."))
            except PermissionError as exc:
                return self._json({"error": str(exc)}, 403)
            if not target.exists() or not target.is_dir():
                return self._json({"error": "Folder not found"}, 404)
            items = [f"{'[DIR]  ' if p.is_dir() else '[FILE] '}{p.name}" for p in sorted(target.iterdir())[:100]]
            return self._json({"resolved": str(target.relative_to(WORKSPACE_ROOT)) or ".", "files": items})

        if self.path == "/api/fetch-url":
            url = data.get("url", "")
            parsed = urllib.parse.urlparse(url)
            if parsed.scheme not in ("http", "https"):
                return self._json({"error": "Only http/https URLs allowed"}, 400)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "GeodeOSS/1.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    html = resp.read().decode("utf-8", errors="ignore")
                text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>", " ", html)
                text = re.sub(r"\s+", " ", text).strip()
                return self._json({"text": text[:6000]})
            except Exception as exc:
                return self._json({"error": str(exc)}, 400)

        self.send_error(404)


def parse_args():
    parser = argparse.ArgumentParser(description="Geode — Open-Source Local AI Workspace")
    parser.add_argument("--host", default=os.environ.get("GEODE_HOST", "127.0.0.1"), help="Host to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("GEODE_PORT", "8765")), help="Port to bind (default: 8765)")
    parser.add_argument("--workspace", default=os.environ.get("GEODE_WORKSPACE", "."), help="Workspace directory for Geode Code & Cowork")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the browser")
    parser.add_argument("--disable-shell", action="store_true", help="Disable local Python/shell execution endpoints")
    return parser.parse_args()


def main():
    global WORKSPACE_ROOT, ALLOW_SHELL
    args = parse_args()
    WORKSPACE_ROOT = Path(args.workspace).expanduser().resolve()
    ALLOW_SHELL = not args.disable_shell

    httpd = ThreadingHTTPServer((args.host, args.port), GeodeServer)
    url = f"http://{args.host}:{args.port}/"
    print(f"Geode Open-Source Server running at {url}")
    print(f"Workspace root: {WORKSPACE_ROOT}")
    print("Press Ctrl+C to stop.")

    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Geode Server...")
        httpd.server_close()


if __name__ == "__main__":
    main()
