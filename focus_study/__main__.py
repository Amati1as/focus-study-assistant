"""入口：python -m focus_study"""
from __future__ import annotations

import argparse
import sys
import threading
import time
import urllib.request

from . import __app_name__, __version__
from .browser import open_browser
from .config import load_config
from .server import create_server


def _already_running(port: int) -> bool:
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/apps", headers={"X-Focus-Study": "1"}
        )
        with urllib.request.urlopen(req, timeout=1) as r:
            return r.status == 200
    except OSError:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="focus_study", description=__app_name__)
    parser.add_argument("--no-kiosk", action="store_true", help="以普通窗口模式打开（便于调试）")
    parser.add_argument("--no-browser", action="store_true", help="只启动本地服务，不打开浏览器")
    parser.add_argument("--port", type=int, help="覆盖配置中的端口")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    config = load_config()
    if args.port:
        config.port = args.port
    kiosk = config.kiosk and not args.no_kiosk
    url = f"http://127.0.0.1:{config.port}/"

    # 已经在运行：直接再打开一次窗口即可
    if _already_running(config.port):
        if not args.no_browser:
            open_browser(url, config.browser, kiosk)
        return 0

    stop = threading.Event()
    browser_proc = None

    def on_quit() -> None:
        if browser_proc and browser_proc.poll() is None:
            browser_proc.terminate()
        stop.set()

    try:
        httpd = create_server(config, on_quit)
    except OSError as e:
        if sys.stderr:
            print(f"[{__app_name__}] 端口 {config.port} 被占用：{e}", file=sys.stderr)
        return 1

    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    if sys.stdout:
        print(f"[{__app_name__}] v{__version__} 正在运行：{url}")

    if not args.no_browser:
        browser_proc = open_browser(url, config.browser, kiosk)
        if browser_proc:
            # 浏览器窗口被关闭（例如 Alt+F4）时，服务也随之退出。
            # 若进程秒退（把窗口交给了已有实例），则改为等待网页里的「退出」。
            def watch_browser(proc=browser_proc, started=time.monotonic()) -> None:
                proc.wait()
                if time.monotonic() - started > 5:
                    stop.set()

            threading.Thread(target=watch_browser, daemon=True).start()

    try:
        stop.wait()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
