from __future__ import annotations

import html
import shutil
import sys
import time
from dataclasses import dataclass
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .config import PRESETS
from .pipeline import enhance_video


@dataclass
class GuiState:
    input_path: str
    output_path: str
    preset: str
    scale: str
    keep_resolution: bool
    status: str = "就绪"
    command: str = ""
    token: int = 0


ROOT = Path.cwd()
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(parents=True, exist_ok=True)

state = GuiState(
    input_path=str((ROOT / "samples" / "a.mp4").resolve()),
    output_path=str((ROOT / "outputs" / "a_hd_gui.mp4").resolve()),
    preset="balanced",
    scale="2.0",
    keep_resolution=True,
)


class GuiHandler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._render_index()
            return
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionResetError):
            # Browser stopped reading a large media response. Safe to ignore.
            return

    def do_POST(self) -> None:
        if self.path != "/enhance":
            self.send_error(404, "Not Found")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length).decode("utf-8")
            form = parse_qs(body)

            state.input_path = form.get("input_path", [state.input_path])[0].strip()
            state.output_path = form.get("output_path", [state.output_path])[0].strip()
            state.preset = form.get("preset", [state.preset])[0].strip()
            state.scale = form.get("scale", [state.scale])[0].strip()
            state.keep_resolution = form.get("keep_resolution", ["off"])[0] == "on"
            if state.preset not in PRESETS:
                raise ValueError(f"不支持的预设: {state.preset}")

            summary = enhance_video(
                input_file=Path(state.input_path),
                output_file=Path(state.output_path),
                preset_name=state.preset,
                scale=float(state.scale),
                keep_resolution=state.keep_resolution,
            )
            state.status = f"完成: {summary['output_meta']} -> {summary['output']}"
            state.command = summary["command"]
            state.token = int(time.time())
        except Exception as exc:
            state.status = f"失败: {exc}"
            state.token = int(time.time())

        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def _preview_url(self, raw_path: str, slot: str, token: int) -> str:
        path = Path(raw_path).expanduser().resolve()
        if not path.exists():
            return ""
        try:
            rel = path.relative_to(ROOT)
            return f"/{rel.as_posix()}?v={token}"
        except ValueError:
            preview_target = OUTPUTS / f"_preview_{slot}.mp4"
            shutil.copyfile(path, preview_target)
            return f"/outputs/{preview_target.name}?v={token}"

    def _render_index(self) -> None:
        token = state.token or int(time.time())
        input_url = self._preview_url(state.input_path, "input", token)
        output_url = self._preview_url(state.output_path, "output", token)
        options = "".join(
            [
                f"<option value='{name}' {'selected' if name == state.preset else ''}>{name}</option>"
                for name in PRESETS
            ]
        )

        page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Video HD Enhancer GUI</title>
  <style>
    :root {{
      --bg: #f7f8fb;
      --fg: #1d2433;
      --card: #ffffff;
      --line: #dbe2ef;
      --ok: #0d9f6e;
      --btn: #1f5cff;
    }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: var(--bg); color: var(--fg); }}
    .wrap {{ max-width: 980px; margin: 24px auto; padding: 0 14px; }}
    .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 14px; margin-bottom: 14px; }}
    .row {{ display: grid; grid-template-columns: 110px 1fr; gap: 8px; margin-bottom: 10px; align-items: center; }}
    input:not([type='checkbox']), select {{ padding: 8px; border: 1px solid var(--line); border-radius: 8px; width: 100%; box-sizing: border-box; }}
    button {{ background: var(--btn); color: #fff; border: 0; border-radius: 8px; padding: 10px 14px; cursor: pointer; }}
    .status {{ color: var(--ok); font-weight: 600; margin-bottom: 8px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    video {{ width: 100%; background: #000; border-radius: 8px; max-height: 430px; }}
    pre {{ white-space: pre-wrap; word-break: break-all; background: #f1f5fb; border-radius: 8px; padding: 10px; }}
    @media (max-width: 900px) {{
      .grid {{ grid-template-columns: 1fr; }}
      .row {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h2>视频高清化 GUI</h2>
      <div class="status">{html.escape(state.status)}</div>
      <form method="post" action="/enhance">
        <div class="row">
          <label>输入路径</label>
          <input name="input_path" value="{html.escape(state.input_path)}" />
        </div>
        <div class="row">
          <label>输出路径</label>
          <input name="output_path" value="{html.escape(state.output_path)}" />
        </div>
        <div class="row">
          <label>预设</label>
          <select name="preset">{options}</select>
        </div>
        <div class="row">
          <label>放大倍数</label>
          <input name="scale" value="{html.escape(state.scale)}" />
        </div>
        <div class="row">
          <label>保持分辨率</label>
          <input type="checkbox" name="keep_resolution" {"checked" if state.keep_resolution else ""} />
        </div>
        <button type="submit">开始高清化</button>
      </form>
      <p>首次建议输入：<code>{html.escape(str((ROOT / "samples" / "a.mp4").resolve()))}</code></p>
      <pre>{html.escape(state.command)}</pre>
    </div>

    <div class="card grid">
      <div>
        <h3>原视频预览</h3>
        <video controls src="{html.escape(input_url)}"></video>
      </div>
      <div>
        <h3>高清后预览</h3>
        <video controls src="{html.escape(output_url)}"></video>
      </div>
    </div>
  </div>
</body>
</html>
"""
        encoded = page.encode("utf-8")
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)
        except (BrokenPipeError, ConnectionResetError):
            return


class QuietThreadingHTTPServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError)):
            return
        super().handle_error(request, client_address)


def main() -> None:
    host = "127.0.0.1"
    port = 7860
    print(f"GUI running at: http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    server = QuietThreadingHTTPServer((host, port), GuiHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
