# Geode — Open-Source Local AI Workspace & Developer IDE

> **A single-file, zero-dependency Python 3 server with a full Claude-inspired dark AI workspace, 5 interactive creative studios, a local agentic IDE, autonomous Cowork mode, and free multi-model AI via Puter.js.**

[![License: MIT](https://img.shields.io/badge/License-MIT-D97757.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencies-Zero-16A34A.svg)](#quick-start)

---

## ✨ Features

* **Single-File, Zero Dependencies** — Everything runs inside `geode_app.py` using Python's built-in standard library. No `pip install`, no Docker, no cloud setup.
* **Frontier & Fast Models (via Puter.js)** — Switch seamlessly between `Fable 5.2`, `Opus 5.6`, `Sonnet 5.6`, `GPT-6.3 Astra`, `Haiku 5.5`, `GPT-6 Luna`, `Qwen 3.8 Flash`, and `DeepSeek V4.1 Flash` with adjustable reasoning effort (`Low` / `Medium` / `High`). Sign in with your Puter account right inside the app—zero API keys or monthly plans required.
* **5 Built-In Interactive Studios** — Create, AI-generate, save, and export directly from **Your Library**:
  * **Docs** (rich-text editor + Print/PDF export)
  * **Slides** (multi-slide deck builder, themes, fullscreen presenter)
  * **Sheets** (spreadsheet with live `=SUM`, `=AVG`, and arithmetic formulas + CSV export)
  * **Design** (canvas poster studio with Pollinations.ai AI backgrounds + PNG export)
  * **Whiteboard** (freehand drawing, shapes, eraser + PNG export)
* **Geode Code (Local Agentic IDE)** — File explorer, parallel sessions, slash commands (`/review`, `/fix`, `/test`, `/refactor`, `/explain`), live unified diff viewer, 4 permission modes (`Ask`, `Accept edits`, `Plan`, `Auto`), live HTML preview, and integrated Python/Git terminal.
* **Cowork Autonomous Mode** — Point Geode at any folder in your workspace to index files and run multi-step autonomous tasks.
* **Multimodal & Privacy First** — Native Pollinations.ai image generation, live web URL fetcher, hands-free voice dictation & read-aloud, `Ctrl+K` command palette, 14+ toggleable plugins, and **Ghost Mode** (temporary chats with zero saved history).
* **Sandboxed Workspace Security** — All file operations are restricted to `--workspace`. Lock down terminal execution anytime with `--disable-shell`.

---

## ⚡ Quick Start

Requires **Python 3.8+**. No external packages needed.

```bash
git clone https://github.com/Kushagra-Official/Geode.git
cd Geode
python geode_app.py
```

Your browser will automatically open at `http://127.0.0.1:8765/`.

### CLI Options

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--host` | `127.0.0.1` | Host interface to bind (`GEODE_HOST`) |
| `--port` | `8765` | Port to listen on (`GEODE_PORT`) |
| `--workspace` | `.` | Root directory for Geode Code & Cowork (`GEODE_WORKSPACE`) |
| `--no-browser` | `false` | Don't auto-open the browser on launch |
| `--disable-shell` | `false` | Disable local Python execution and terminal endpoints |

**Examples:**

```bash
# Run on a custom port pointing to a specific project folder
python geode_app.py --port 9000 --workspace ./my-project

# Run in safe read/edit-only mode with shell execution disabled
python geode_app.py --disable-shell --no-browser
```

---

## 🙏 Powered by Puter.js

Geode uses [Puter.js](https://puter.com) to provide seamless multi-model AI access directly from the browser without managing API keys or subscriptions. When first using AI features, click your profile in the bottom-left corner and select **Sign in with Puter.com Cloud**.

---

## ⚠️ Disclaimer

Geode is an independent, open-source local AI workspace and UI concept released under the **MIT License**. It is **not** affiliated with, endorsed by, or connected to Anthropic or Claude.

---

## 🤝 Contributing

Contributions, bug reports, and feature ideas are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## 📄 License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Geode Contributors.
