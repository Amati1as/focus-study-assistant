"""本地 HTTP 服务：提供网页、学习工具列表、启动工具与退出接口。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

from .config import (
    WEB_DIR,
    AppEntry,
    Config,
    generate_app_key,
    parse_target_to_command,
    save_config,
)

# 前端请求必须携带此请求头：跨站网页无法在不触发 CORS 预检的情况下伪造它，
# 从而防止其他网站偷偷调用本地接口。
API_HEADER = "X-Focus-Study"


def launch_app(app: AppEntry) -> tuple[bool, str]:
    """启动一个学习工具，返回 (是否成功, 提示信息)。"""
    cmd = app.command
    try:
        if isinstance(cmd, str):
            # 字符串：交给系统打开（可以是 .exe / .lnk / 网址 / 文件）
            if hasattr(os, "startfile"):
                os.startfile(cmd)  # type: ignore[attr-defined]
            else:
                opener = "open" if sys.platform == "darwin" else "xdg-open"
                subprocess.Popen([opener, cmd], shell=False)
            return True, "ok"

        if not cmd:
            return False, "未配置启动命令"

        exe = cmd[0]
        if not (Path(exe).exists() or shutil.which(exe)):
            return False, f"找不到程序：{exe}"
        subprocess.Popen(cmd, shell=False, cwd=str(Path(exe).parent) if Path(exe).exists() else None)
        return True, "ok"
    except OSError as e:
        return False, str(e)


def pick_file() -> tuple[bool, str | None, str | None]:
    """呼出原生文件选择对话框，返回 (是否成功, 选中的路径或 None, 错误信息)。"""
    script = (
        "import sys, tkinter as tk\n"
        "from tkinter import filedialog\n"
        "from pathlib import Path\n"
        "root = tk.Tk()\n"
        "root.withdraw()\n"
        "root.attributes('-topmost', True)\n"
        "root.lift()\n"
        "root.focus_force()\n"
        "selected = filedialog.askopenfilename(\n"
        "    parent=root,\n"
        "    title='选择学习工具程序或快捷方式',\n"
        "    filetypes=[('应用程序与快捷方式', '*.exe;*.lnk;*.bat;*.cmd'), ('所有文件', '*.*')],\n"
        ")\n"
        "Path(sys.argv[1]).write_text(selected or '', encoding='utf-8')\n"
        "root.destroy()\n"
    )
    kwargs: dict = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    try:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "picked.txt"
            res = subprocess.run(
                [sys.executable, "-c", script, str(out_file)],
                capture_output=True,
                timeout=180,
                **kwargs,
            )
            if res.returncode != 0 or not out_file.exists():
                return False, None, "当前环境不支持文件选择器，请手动粘贴路径或网址"
            picked = out_file.read_text(encoding="utf-8").strip()
            return True, (picked or None), None
    except (OSError, subprocess.SubprocessError):
        return False, None, "当前环境不支持文件选择器，请手动粘贴路径或网址"


class FocusStudyHandler(SimpleHTTPRequestHandler):
    config: Config
    config_lock: threading.Lock
    on_quit: Callable[[], None]
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".svg": "image/svg+xml",
        ".ico": "image/x-icon",
    }

    def log_message(self, format, *args):  # noqa: A002 - 保持安静
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    # ---------- helpers ----------
    def _json(self, status: int, payload) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        return self.headers.get(API_HEADER) == "1"

    def _read_json_body(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length <= 0 or length > 65536:
            return None
        try:
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None
        return data if isinstance(data, dict) else None

    # ---------- routes ----------
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/apps":
            if not self._authorized():
                return self._json(403, {"ok": False, "error": "forbidden"})
            with self.config_lock:
                payload = [a.public() for a in self.config.apps]
            return self._json(200, payload)
        if path == "/api/apps/manage":
            if not self._authorized():
                return self._json(403, {"ok": False, "error": "forbidden"})
            with self.config_lock:
                payload = [a.editable() for a in self.config.apps]
            return self._json(200, payload)
        if path.startswith("/api/"):
            return self._json(404, {"ok": False, "error": "not found"})
        super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if not self._authorized():
            return self._json(403, {"ok": False, "error": "forbidden"})

        if parsed.path == "/api/apps":
            body = self._read_json_body()
            if body is None:
                return self._json(400, {"ok": False, "error": "请求格式无效"})
            name = str(body.get("name", "")).strip()
            target = str(body.get("target", "")).strip()
            icon = str(body.get("icon", "")).strip() or "📘"
            key = str(body.get("key", "")).strip() or None
            if not name:
                return self._json(400, {"ok": False, "error": "请填写工具名称"})
            try:
                cmd = parse_target_to_command(target)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)})

            with self.config_lock:
                existing = self.config.find_app(key) if key else None
                if existing is not None:
                    existing.name = name
                    existing.icon = icon
                    existing.command = cmd
                    entry = existing
                else:
                    new_key = generate_app_key(name, {a.key for a in self.config.apps})
                    entry = AppEntry(key=new_key, name=name, command=cmd, icon=icon)
                    self.config.apps.append(entry)
                save_config(self.config)
                apps_payload = [a.editable() for a in self.config.apps]
            return self._json(200, {"ok": True, "app": entry.editable(), "apps": apps_payload})

        if parsed.path == "/api/pick-file":
            ok, picked, err = pick_file()
            if not ok:
                return self._json(500, {"ok": False, "error": err})
            return self._json(200, {"ok": True, "path": picked, "cancelled": picked is None})

        if parsed.path == "/api/launch":
            key = urllib.parse.parse_qs(parsed.query).get("app", [""])[0]
            with self.config_lock:
                app = self.config.find_app(key)
            if app is None:
                return self._json(404, {"ok": False, "error": "未知的学习工具"})
            ok, msg = launch_app(app)
            return self._json(200 if ok else 500, {"ok": ok, "error": None if ok else msg})

        if parsed.path == "/api/quit":
            self._json(200, {"ok": True})
            threading.Thread(target=self.on_quit, daemon=True).start()
            return

        self._json(404, {"ok": False, "error": "not found"})

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        if not self._authorized():
            return self._json(403, {"ok": False, "error": "forbidden"})

        if parsed.path == "/api/apps":
            key = urllib.parse.parse_qs(parsed.query).get("app", [""])[0]
            with self.config_lock:
                idx = next((i for i, a in enumerate(self.config.apps) if a.key == key), -1)
                if idx < 0:
                    return self._json(404, {"ok": False, "error": "未知的学习工具"})
                self.config.apps.pop(idx)
                save_config(self.config)
                apps_payload = [a.editable() for a in self.config.apps]
            return self._json(200, {"ok": True, "apps": apps_payload})

        self._json(404, {"ok": False, "error": "not found"})


class _LocalHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = False


def create_server(config: Config, on_quit: Callable[[], None]) -> ThreadingHTTPServer:
    handler_cls = type(
        "BoundFocusStudyHandler",
        (FocusStudyHandler,),
        {
            "config": config,
            "config_lock": threading.Lock(),
            "on_quit": staticmethod(on_quit),
        },
    )
    handler = partial(handler_cls, directory=str(WEB_DIR))
    return _LocalHTTPServer(("127.0.0.1", config.port), handler)
