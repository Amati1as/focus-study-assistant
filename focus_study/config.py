"""配置加载：读取项目根目录下的 config.json（不存在时从 config.example.json 生成）。"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_ROOT / "web"
CONFIG_FILE = Path(os.environ.get("FOCUS_STUDY_CONFIG", PROJECT_ROOT / "config.json"))
EXAMPLE_CONFIG_FILE = PROJECT_ROOT / "config.example.json"


@dataclass
class AppEntry:
    key: str
    name: str
    command: list[str] | str
    icon: str = "📘"

    def public(self) -> dict:
        """暴露给前端的信息（不包含本机路径）。"""
        return {"key": self.key, "name": self.name, "icon": self.icon}

    def editable(self) -> dict:
        """供本地管理界面编辑的完整工具信息。"""
        return {
            "key": self.key,
            "name": self.name,
            "icon": self.icon,
            "target": command_to_target(self.command),
        }


def command_to_target(command: list[str] | str) -> str:
    """将配置中的 command 转换为单行可编辑目标字符串。"""
    if isinstance(command, str):
        return command
    if len(command) == 1:
        return command[0]
    return " ".join(f'"{part}"' if any(ch.isspace() for ch in part) else part for part in command)


def parse_target_to_command(target: str) -> list[str] | str:
    """将用户输入的目标路径/命令/网址解析为内部 command 格式。"""
    cleaned = target.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
        cleaned = cleaned[1:-1].strip()
    if not cleaned:
        raise ValueError("启动目标不能为空")

    lower = cleaned.lower()
    if lower.startswith(("http://", "https://", "shell:")):
        return cleaned

    if lower.endswith(".exe") and (Path(cleaned).exists() or ":" in cleaned or "\\" in cleaned or "/" in cleaned):
        return [cleaned]

    if Path(cleaned).exists() or lower.endswith(".lnk"):
        return cleaned

    if any(ch.isspace() for ch in cleaned):
        try:
            parts = shlex.split(cleaned, posix=False)
        except ValueError:
            parts = []
        tokens = [
            p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in ('"', "'") else p
            for p in parts
        ]
        if tokens and (tokens[0].lower() == "explorer" or shutil.which(tokens[0])):
            return tokens

    return cleaned


def generate_app_key(name: str, existing_keys: set[str]) -> str:
    """根据工具名称生成唯一 key。"""
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "tool"
    candidate = base
    idx = 2
    while candidate in existing_keys:
        candidate = f"{base}-{idx}"
        idx += 1
    return candidate


@dataclass
class Config:
    port: int = 18921
    browser: str = "auto"  # auto | edge | chrome | default
    kiosk: bool = True
    apps: list[AppEntry] = field(default_factory=list)
    config_path: Path | None = None

    def find_app(self, key: str) -> AppEntry | None:
        return next((a for a in self.apps if a.key == key), None)


def load_config(config_path: Path | None = None) -> Config:
    target = config_path or Path(os.environ.get("FOCUS_STUDY_CONFIG", CONFIG_FILE))
    if not target.exists() and EXAMPLE_CONFIG_FILE.exists() and target == CONFIG_FILE:
        shutil.copyfile(EXAMPLE_CONFIG_FILE, target)

    data: dict = {}
    if target.exists():
        with target.open(encoding="utf-8") as f:
            data = json.load(f)

    apps = [
        AppEntry(
            key=str(a["key"]),
            name=str(a.get("name", a["key"])),
            command=a["command"],
            icon=str(a.get("icon", "📘")),
        )
        for a in data.get("apps", [])
        if "key" in a and "command" in a
    ]
    return Config(
        port=int(data.get("port", 18921)),
        browser=str(data.get("browser", "auto")).lower(),
        kiosk=bool(data.get("kiosk", True)),
        apps=apps,
        config_path=target,
    )


def save_config(config: Config, config_path: Path | None = None) -> None:
    """将当前配置写回磁盘。"""
    target = config_path or config.config_path or Path(os.environ.get("FOCUS_STUDY_CONFIG", CONFIG_FILE))
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "port": config.port,
        "browser": config.browser,
        "kiosk": config.kiosk,
        "apps": [
            {
                "key": a.key,
                "name": a.name,
                "icon": a.icon,
                "command": a.command,
            }
            for a in config.apps
        ],
    }
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
