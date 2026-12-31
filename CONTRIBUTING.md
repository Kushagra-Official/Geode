# Contributing to Geode

Thank you for your interest in contributing to Geode!

## Guiding Principles
1. **Zero external dependencies** — Keep `geode_app.py` runnable with Python 3 standard library only.
2. **Single-file simplicity** — The core server and frontend live in `geode_app.py` so anyone can run it with a single command.
3. **Security first** — Always route file paths through `safe_workspace_path()` and respect the `--disable-shell` flag.

## How to Submit Changes
1. Fork the repository and create a new branch (`git checkout -b feat/your-feature`).
2. Test locally with `python geode_app.py --workspace ./examples`.
3. Open a Pull Request describing what you changed and why.
