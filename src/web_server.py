"""轻量级本地网页看板服务器（仅依赖标准库 http.server）。"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import webbrowser

from src.config_loader import load_settings
from src.pipeline import run_pipeline


def create_dashboard_handler(
    project_root: Path,
    selected_topics: list[str] | None = None,
    days_override: int | None = None,
) -> type[BaseHTTPRequestHandler]:
    """创建绑定了项目上下文的 HTTP 请求处理器。"""
    refresh_lock = threading.Lock()

    class DashboardHandler(BaseHTTPRequestHandler):
        def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _ensure_dashboard_files(self) -> Path:
            cfg = load_settings(project_root / "config")
            out_dir = project_root / cfg.output_dir
            index_path = out_dir / "index.html"
            if not index_path.exists():
                with refresh_lock:
                    if not index_path.exists():
                        run_pipeline(
                            project_root=project_root,
                            selected_topics=selected_topics,
                            days_override=days_override,
                            auto_open_override=False,
                        )
            return index_path

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            cfg = load_settings(project_root / "config")
            out_dir = project_root / cfg.output_dir

            if path in ("/", "/index.html"):
                index_path = self._ensure_dashboard_files()
                self._send_bytes(
                    200,
                    "text/html; charset=utf-8",
                    index_path.read_bytes(),
                )
                return

            if path == "/api/latest":
                json_path = out_dir / "latest.json"
                if not json_path.exists():
                    self._ensure_dashboard_files()
                if json_path.exists():
                    self._send_bytes(
                        200,
                        "application/json; charset=utf-8",
                        json_path.read_bytes(),
                    )
                else:
                    self._send_bytes(
                        404,
                        "application/json; charset=utf-8",
                        json.dumps({"error": "latest.json not found"}).encode("utf-8"),
                    )
                return

            self._send_bytes(404, "text/plain; charset=utf-8", b"Not Found")

        def do_POST(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path != "/api/refresh":
                self._send_bytes(404, "application/json; charset=utf-8", b'{"ok": false}')
                return

            try:
                with refresh_lock:
                    report, _ = run_pipeline(
                        project_root=project_root,
                        selected_topics=selected_topics,
                        days_override=days_override,
                        auto_open_override=False,
                    )
                payload = {
                    "ok": True,
                    "total_news_count": report.total_news_count,
                    "generated_at": report.generated_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
                self._send_bytes(
                    200,
                    "application/json; charset=utf-8",
                    json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                )
            except Exception as exc:  # noqa: BLE001
                err_payload = {"ok": False, "error": str(exc)}
                self._send_bytes(
                    500,
                    "application/json; charset=utf-8",
                    json.dumps(err_payload, ensure_ascii=False).encode("utf-8"),
                )

        def log_message(self, format: str, *args: object) -> None:
            # 保持终端输出简洁
            return

    return DashboardHandler


def serve_dashboard(
    project_root: Path,
    host: str = "127.0.0.1",
    port: int = 8000,
    selected_topics: list[str] | None = None,
    days_override: int | None = None,
    open_browser: bool = False,
) -> None:
    """启动本地网页看板服务（首次访问自动生成，支持网页内一键刷新覆盖旧数据）。"""
    # 启动时先刷新一次最新数据，覆盖旧数据
    run_pipeline(
        project_root=project_root,
        selected_topics=selected_topics,
        days_override=days_override,
        auto_open_override=False,
    )

    handler = create_dashboard_handler(
        project_root=project_root,
        selected_topics=selected_topics,
        days_override=days_override,
    )
    server = ThreadingHTTPServer((host, port), handler)
    url = f"http://{host}:{port}"
    print(f"\n🌐 网页看板已启动: {url} （按 Ctrl+C 停止）")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 网页看板服务已停止。")
    finally:
        server.server_close()
