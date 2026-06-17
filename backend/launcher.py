#!/usr/bin/env python3
from __future__ import annotations

import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import uvicorn

from backend.app.config import HOST, PORT
from backend.app.main import app


def open_browser():
    time.sleep(1.2)
    try:
        webbrowser.open(f"http://{HOST}:{PORT}")
    except:
        pass


def main():
    print("\n" + "=" * 60)
    print("   🛡️  Linux 应急响应助手 ")
    print("=" * 60)
    print(f"   监听地址: http://{HOST}:{PORT}")
    print(f"   按 Ctrl+C 退出")
    print("=" * 60 + "\n")

    threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run(app, host=HOST, port=PORT, log_level="info", access_log=False)


if __name__ == "__main__":
    main()
