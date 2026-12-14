"""专注学习助手服务端与配置测试。"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from focus_study.config import (
    AppEntry,
    Config,
    command_to_target,
    load_config,
    parse_target_to_command,
)
from focus_study.server import API_HEADER, create_server


class TestConfig(unittest.TestCase):
    def test_app_entry_public_omits_command(self) -> None:
        entry = AppEntry(key="demo", name="示例", command=["C:\\secret\\app.exe"], icon="📘")
        self.assertEqual(entry.public(), {"key": "demo", "name": "示例", "icon": "📘"})
        self.assertNotIn("command", entry.public())

    def test_load_config_from_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "custom.json"
            cfg_path.write_text(
                json.dumps(
                    {
                        "port": 23456,
                        "browser": "Edge",
                        "kiosk": False,
                        "apps": [
                            {"key": "note", "name": "记事本", "icon": "📝", "command": ["notepad.exe"]},
                            {"key": "invalid_missing_cmd"},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            old = os.environ.get("FOCUS_STUDY_CONFIG")
            os.environ["FOCUS_STUDY_CONFIG"] = str(cfg_path)
            try:
                cfg = load_config()
            finally:
                if old is None:
                    os.environ.pop("FOCUS_STUDY_CONFIG", None)
                else:
                    os.environ["FOCUS_STUDY_CONFIG"] = old

            self.assertEqual(cfg.port, 23456)
            self.assertEqual(cfg.browser, "edge")
            self.assertFalse(cfg.kiosk)
            self.assertEqual(len(cfg.apps), 1)
            self.assertIsNotNone(cfg.find_app("note"))
            self.assertIsNone(cfg.find_app("invalid_missing_cmd"))

    def test_target_round_trip(self) -> None:
        self.assertEqual(parse_target_to_command("https://example.com"), "https://example.com")
        self.assertEqual(
            parse_target_to_command(r'"C:\Program Files\Demo\demo.exe"'),
            [r"C:\Program Files\Demo\demo.exe"],
        )
        self.assertEqual(
            parse_target_to_command(r"explorer shell:appsFolder\MyStudyApp"),
            ["explorer", r"shell:appsFolder\MyStudyApp"],
        )
        self.assertEqual(command_to_target(["notepad.exe"]), "notepad.exe")
        self.assertEqual(
            command_to_target(["explorer", r"shell:appsFolder\MyStudyApp"]),
            r"explorer shell:appsFolder\MyStudyApp",
        )


class TestServer(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.cfg_path = Path(self.tmp_dir.name) / "config.json"
        self.quit_event = threading.Event()
        self.config = Config(
            port=0,
            apps=[
                AppEntry(key="note", name="记事本", command=["notepad.exe"], icon="📝"),
            ],
            config_path=self.cfg_path,
        )
        self.httpd = create_server(self.config, self.quit_event.set)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self.tmp_dir.cleanup()

    def _request(
        self,
        path: str,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        json_body: dict | None = None,
    ) -> tuple[int, bytes]:
        hdrs = dict(headers or {})
        data = None
        if json_body is not None:
            data = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json; charset=utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            method=method,
            headers=hdrs,
        )
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            try:
                return e.code, e.read()
            finally:
                e.close()

    def test_static_pages_and_icon(self) -> None:
        status, body = self._request("/")
        self.assertEqual(status, 200)
        self.assertIn("专注学习助手", body.decode("utf-8"))

        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/assets/icon.svg")
        with urllib.request.urlopen(req, timeout=3) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("image/svg+xml", resp.headers.get("Content-Type", ""))
            self.assertIn("<svg", resp.read().decode("utf-8"))

    def test_api_apps_auth_and_payload(self) -> None:
        status, _ = self._request("/api/apps")
        self.assertEqual(status, 403)

        status, body = self._request("/api/apps", headers={API_HEADER: "1"})
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(data, [{"key": "note", "name": "记事本", "icon": "📝"}])

    def test_api_manage_add_edit_delete_persists(self) -> None:
        status, _ = self._request("/api/apps/manage")
        self.assertEqual(status, 403)

        status, body = self._request("/api/apps/manage", headers={API_HEADER: "1"})
        self.assertEqual(status, 200)
        self.assertEqual(
            json.loads(body.decode("utf-8")),
            [{"key": "note", "name": "记事本", "icon": "📝", "target": "notepad.exe"}],
        )

        # Add
        status, body = self._request(
            "/api/apps",
            method="POST",
            headers={API_HEADER: "1"},
            json_body={"name": "在线词典", "icon": "🌐", "target": "https://dict.example.com"},
        )
        self.assertEqual(status, 200)
        res_add = json.loads(body.decode("utf-8"))
        self.assertTrue(res_add["ok"])
        added_key = res_add["app"]["key"]
        self.assertEqual(len(res_add["apps"]), 2)
        self.assertTrue(self.cfg_path.exists())

        # Edit
        status, body = self._request(
            "/api/apps",
            method="POST",
            headers={API_HEADER: "1"},
            json_body={
                "key": added_key,
                "name": "柯林斯词典",
                "icon": "📚",
                "target": "https://collins.example.com",
            },
        )
        self.assertEqual(status, 200)
        res_edit = json.loads(body.decode("utf-8"))
        self.assertEqual(res_edit["app"]["name"], "柯林斯词典")
        self.assertEqual(len(res_edit["apps"]), 2)

        # Delete
        status, body = self._request(
            f"/api/apps?app={added_key}",
            method="DELETE",
            headers={API_HEADER: "1"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body.decode("utf-8"))["apps"]), 1)

        # Delete missing -> 404
        status, _ = self._request(
            f"/api/apps?app={added_key}",
            method="DELETE",
            headers={API_HEADER: "1"},
        )
        self.assertEqual(status, 404)

        saved = load_config(self.cfg_path)
        self.assertEqual([a.key for a in saved.apps], ["note"])

    def test_api_launch_unknown(self) -> None:
        status, _ = self._request("/api/launch?app=unknown", method="POST")
        self.assertEqual(status, 403)

        status, body = self._request(
            "/api/launch?app=unknown", method="POST", headers={API_HEADER: "1"}
        )
        self.assertEqual(status, 404)
        self.assertFalse(json.loads(body.decode("utf-8"))["ok"])

    def test_api_quit_triggers_callback(self) -> None:
        status, body = self._request("/api/quit", method="POST", headers={API_HEADER: "1"})
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body.decode("utf-8"))["ok"])
        self.assertTrue(self.quit_event.wait(timeout=2))


if __name__ == "__main__":
    unittest.main()
