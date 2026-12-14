"""查找并以沉浸（Kiosk）模式启动浏览器。"""
from __future__ import annotations

import os
import subprocess
import webbrowser
from pathlib import Path

PROFILE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FocusStudy" / "browser-profile"

_CANDIDATES = {
    "edge": [
        r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
        r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
        r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe",
    ],
    "chrome": [
        r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
        r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
        r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
    ],
}


def find_browser(preference: str = "auto") -> tuple[str, str] | None:
    order = [preference] if preference in _CANDIDATES else ["edge", "chrome"]
    for name in order:
        for raw in _CANDIDATES[name]:
            path = os.path.expandvars(raw)
            if os.path.isfile(path):
                return name, path
    return None


def open_browser(url: str, preference: str = "auto", kiosk: bool = True) -> subprocess.Popen | None:
    """打开浏览器。返回浏览器进程（可用于等待 / 关闭），使用系统默认浏览器时返回 None。"""
    found = None if preference == "default" else find_browser(preference)
    if not found:
        webbrowser.open(url)
        return None

    name, exe = found
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    # 独立的浏览器配置目录：不影响日常浏览器，且窗口关闭时进程会随之退出
    args = [
        exe,
        f"--user-data-dir={PROFILE_DIR}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=Translate",
    ]
    if kiosk:
        args += ["--kiosk", url]
        if name == "edge":
            args += ["--edge-kiosk-type=fullscreen"]
    else:
        args += [f"--app={url}", "--start-maximized"]
    return subprocess.Popen(args)
