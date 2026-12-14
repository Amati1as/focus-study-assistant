"""由 assets/icon.svg 生成 icon.png 与多尺寸 icon.ico。

依赖：Pillow（pip install pillow）以及本机的 Microsoft Edge / Chrome（用于渲染 SVG）。
用法：python scripts/build_icons.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from focus_study.browser import find_browser  # noqa: E402

ASSETS = ROOT / "assets"
SVG = ASSETS / "icon.svg"
SIZE = 1024
ICO_SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]


def render_svg(svg: Path, out: Path, size: int) -> None:
    found = find_browser()
    if not found:
        raise SystemExit("需要 Edge 或 Chrome 来渲染 SVG")
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "icon.html"
        html.write_text(
            f"<html><body style='margin:0;background:transparent'>"
            f"<img src='{svg.as_uri()}' width='{size}' height='{size}' style='display:block'>"
            f"</body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [
                found[1], "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--default-background-color=00000000", f"--user-data-dir={tmp}\\p",
                f"--window-size={size},{size}", f"--screenshot={out}", html.as_uri(),
            ],
            check=True, capture_output=True, timeout=60,
        )


def main() -> None:
    web_assets = ROOT / "web" / "assets"
    web_assets.mkdir(parents=True, exist_ok=True)
    png = ASSETS / "icon.png"
    render_svg(SVG, png, SIZE)
    img = Image.open(png).convert("RGBA")
    img.resize((512, 512), Image.LANCZOS).save(png)
    img.save(ASSETS / "icon.ico", sizes=[(s, s) for s in ICO_SIZES])
    img.resize((180, 180), Image.LANCZOS).save(web_assets / "apple-touch-icon.png")
    shutil.copyfile(SVG, web_assets / "icon.svg")
    shutil.copyfile(ASSETS / "icon.ico", ROOT / "web" / "favicon.ico")
    print("已生成：", png, ASSETS / "icon.ico")


if __name__ == "__main__":
    main()
