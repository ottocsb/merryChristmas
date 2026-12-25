"""将浏览器里核对过的回复一次性写入本机目录，不接收登录信息。"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from draw import MODES

PAGE = """<!doctype html><meta charset="utf-8"><title>圣诞抽奖 · 本机导入</title>
<h1>导入已核对的回复</h1><textarea rows="12" cols="85" placeholder="粘贴 JSON"></textarea>
<button onclick="save()">保存到本机</button>
<script>
async function save() {
  const response = await fetch('/', {method:'POST',body:document.querySelector('textarea').value})
  document.querySelector('h1').textContent = await response.text()
}
</script>"""


class Import(BaseHTTPRequestHandler):
    def respond(self, text, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self):
        self.respond(PAGE)

    def do_POST(self):
        if self.headers.get("Origin") != "http://127.0.0.1:18742":
            return self.respond("来源错误", 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 10_000_000:
                raise ValueError
            rows = json.loads(self.rfile.read(size))
            if not isinstance(rows, list) or not rows or not all(
                isinstance(r, list) and len(r)==4 and all(isinstance(s,str) for s in r)
                for r in rows
            ):
                raise ValueError
        except ValueError:
            return self.respond("检查数据格式", 400)
        with target.open("x", encoding="utf8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        self.server.done = True
        self.respond(f"已保存 {len(rows)} 条回复")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode not in MODES:
        raise ValueError("模式应为 demo 或 final")
    target = Path(mode, "source.json")
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        raise FileExistsError(target)
    with HTTPServer(("127.0.0.1", 18742), Import) as server:
        server.timeout = 600
        server.handle_timeout = lambda: setattr(server, "done", True)
        print("http://127.0.0.1:18742/", flush=True)
        while not getattr(server, "done", False):
            server.handle_request()
