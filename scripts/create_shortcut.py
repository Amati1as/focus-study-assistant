"""在 Windows 上生成「专注学习助手」桌面快捷方式（零第三方依赖）。

用法：
    python scripts/create_shortcut.py
    python scripts/create_shortcut.py --output "D:\\Desktop\\专注学习助手.lnk"
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def default_shortcut_path() -> Path:
    desktop = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
    return desktop / "专注学习助手.lnk"


def _resolve_target() -> tuple[str, str]:
    """优先使用 pythonw.exe 直接启动，彻底避免闪烁命令行黑框。"""
    candidate = Path(sys.executable).with_name("pythonw.exe")
    if candidate.is_file():
        return str(candidate), "-m focus_study"
    found = shutil.which("pythonw")
    if found:
        return found, "-m focus_study"
    vbs = ROOT / "start.vbs"
    if vbs.is_file():
        return str(vbs), ""
    bat = ROOT / "start.bat"
    if bat.is_file():
        return str(bat), ""
    raise SystemExit("找不到 pythonw.exe 或启动脚本")


def create_shortcut(output: Path) -> None:
    if sys.platform != "win32":
        raise SystemExit("create_shortcut.py 仅支持 Windows")

    target_path, arguments = _resolve_target()
    icon = ROOT / "assets" / "icon.ico"

    output.parent.mkdir(parents=True, exist_ok=True)

    def ps_escape(s: str) -> str:
        return s.replace("'", "''")

    script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$sc = $ws.CreateShortcut('{ps_escape(str(output))}'); "
        f"$sc.TargetPath = '{ps_escape(target_path)}'; "
        f"$sc.Arguments = '{ps_escape(arguments)}'; "
        f"$sc.WorkingDirectory = '{ps_escape(str(ROOT))}'; "
        f"$sc.IconLocation = '{ps_escape(str(icon))},0'; "
        "$sc.Description = '专注学习助手'; "
        "$sc.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="创建专注学习助手 Windows 快捷方式")
    parser.add_argument(
        "--output",
        type=Path,
        default=default_shortcut_path(),
        help="快捷方式保存路径（默认：桌面/专注学习助手.lnk）",
    )
    args = parser.parse_args()
    create_shortcut(args.output)
    print(f"已创建快捷方式：{args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
