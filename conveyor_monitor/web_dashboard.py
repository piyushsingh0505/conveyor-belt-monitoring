import argparse
import json
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

from conveyor_monitor.pipeline import run


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Conveyor Monitor</title>
  <style>
    :root { --bg:#070d1c; --panel:#101a31; --panel2:#0b1428; --text:#f2f6ff; --muted:#9da9c5; --grid:#243252; }
    * { box-sizing:border-box; }
    body { margin:0; min-height:100vh; color:var(--text); background:radial-gradient(circle at 15% 0%,#162347 0,#070d1c 38%,#050914 100%); font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
    .shell { max-width:1700px; margin:0 auto; padding:24px; }
    .cards { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:18px; margin-bottom:22px; }
    .card { min-height:148px; padding:20px 24px; border-radius:22px; background:linear-gradient(135deg,rgba(18,31,57,.96),rgba(8,15,31,.96)); border:1px solid var(--accent); box-shadow:0 0 0 1px color-mix(in srgb,var(--accent) 22%,transparent),0 14px 36px rgba(0,0,0,.24); position:relative; overflow:hidden; }
    .card:after { content:""; position:absolute; width:150px; height:150px; border-radius:50%; background:var(--accent); opacity:.09; right:-45px; top:-55px; }
    .eyebrow { color:var(--muted); font-weight:700; letter-spacing:.09em; text-transform:uppercase; font-size:13px; }
    .value { margin-top:13px; color:var(--accent); font-size:clamp(30px,3vw,52px); font-weight:800; letter-spacing:-.04em; white-space:nowrap; }
    .mini { margin-top:4px; color:#b8c6df; font-size:13px; font-weight:700; }
    .unit { font-size:.48em; letter-spacing:-.01em; color:#dbe6ff; font-weight:700; }
    .main { display:grid; grid-template-columns:1fr; gap:22px; align-items:stretch; }
    .panel { background:linear-gradient(145deg,rgba(16,26,49,.95),rgba(8,15,30,.94)); border:1px solid #26385f; border-radius:22px; box-shadow:0 18px 46px rgba(0,0,0,.28); overflow:hidden; }
    .panel-head { min-height:72px; padding:18px 22px; display:flex; align-items:center; justify-content:space-between; gap:12px; border-bottom:1px solid #253556; }
    .panel-title { font-size:22px; font-weight:800; letter-spacing:-.02em; }
    .subtle { color:var(--muted); font-weight:500; }
    .live { padding:7px 13px; border-radius:9px; background:rgba(255,72,82,.15); border:1px solid rgba(255,100,110,.55); color:#ffbdc1; font-weight:800; font-size:13px; letter-spacing:.08em; }
    .live-dot { display:inline-block; width:9px; height:9px; margin-right:7px; border-radius:50%; background:#ff4555; box-shadow:0 0 14px #ff4555; }
    .feed-wrap { position:relative; padding:12px; background:#050914; }
    #feed { display:block; width:100%; max-height:calc(100vh - 250px); min-height:480px; object-fit:contain; border-radius:14px; background:#02050b; }
    .feed-footer { padding:12px 22px 18px; color:var(--muted); font-size:14px; display:flex; justify-content:space-between; }
    @media (max-width:1050px) { .cards { grid-template-columns:repeat(2,minmax(0,1fr)); } }
    @media (max-width:650px) { .shell { padding:12px; } .cards { grid-template-columns:1fr; } .panel-title { font-size:18px; } #feed { min-height:300px; } }
  </style>
</head>
<body>
  <div class="shell">
    <section class="cards">
      <article class="card" style="--accent:#34f28b"><div class="eyebrow">Objects Passed</div><div class="value" id="count">0</div><div class="mini">Visible Boxes Now: <span id="visible">0</span></div></article>
      <article class="card" style="--accent:#22a7ff"><div class="eyebrow">Belt Speed</div><div class="value" id="belt">-- <span class="unit">m/s</span></div></article>
      <article class="card" style="--accent:#c477ff"><div class="eyebrow">Current Object Speed</div><div class="value" id="object">-- <span class="unit">m/s</span></div></article>
      <article class="card" style="--accent:#ffd34f"><div class="eyebrow">Processing FPS</div><div class="value" id="fps">--</div></article>
    </section>

    <main class="main">
      <section class="panel">
        <div class="panel-head">
          <div class="panel-title">▣ &nbsp;Live Camera Feed <span class="subtle">– Conveyor Line 01</span></div>
          <div class="live"><span class="live-dot"></span><span id="status">LIVE</span></div>
        </div>
        <div class="feed-wrap"><img id="feed" src="/video.mjpg" alt="Live conveyor feed"></div>
        <div class="feed-footer"><span>Direction: <strong id="direction">detecting...</strong></span><span>Replay: <strong id="replay">0</strong></span></div>
      </section>

    </main>
  </div>
  <script>
    const $ = id => document.getElementById(id);
    function fmt(v, ok=true) { return ok && Number.isFinite(v) ? v.toFixed(2) : '--'; }
    async function poll(){ try { const s=await fetch('/api/state').then(r=>r.json()); $('count').textContent=s.count; $('visible').textContent=s.visible_boxes; $('belt').innerHTML=fmt(s.belt_speed,s.belt_valid)+' <span class="unit">m/s</span>'; $('object').innerHTML=fmt(s.object_speed,s.object_speed_valid)+' <span class="unit">m/s</span>'; $('fps').textContent=Number.isFinite(s.processing_fps)?s.processing_fps.toFixed(1):'--'; $('direction').textContent=s.direction; $('replay').textContent=s.replay; $('status').textContent=s.connected?'LIVE':'WAITING'; } catch(e) { $('status').textContent='WAITING'; } }
    poll(); setInterval(poll,500);
  </script>
</body>
</html>"""


class LiveState:
    def __init__(self):
        self.condition = threading.Condition()
        self.jpeg = b""
        self.stats = {
            "count": 0, "visible_boxes": 0, "belt_speed": 0.0, "belt_valid": False,
            "object_speed": 0.0, "object_speed_valid": False,
            "direction": "detecting...", "processing_fps": 0.0,
            "replay": 0, "connected": False,
            "history": {"belt": [], "object": [], "count": []},
        }

    def update(self, frame, stats):
        preview = frame
        if frame.shape[1] > 1100:
            scale = 1100 / frame.shape[1]
            preview = cv2.resize(frame, (1100, int(frame.shape[0] * scale)))
        ok, encoded = cv2.imencode(".jpg", preview, [cv2.IMWRITE_JPEG_QUALITY, 82])
        if not ok:
            return
        with self.condition:
            self.jpeg = encoded.tobytes()
            self.stats.update(stats, connected=True)
            for key, value in (("belt", stats["belt_speed"] if stats["belt_valid"] else 0.0),
                               ("object", stats["object_speed"] if stats["object_speed_valid"] else 0.0),
                               ("count", stats["count"])):
                self.stats["history"][key].append(value)
                self.stats["history"][key] = self.stats["history"][key][-120:]
            self.condition.notify_all()

    def snapshot(self):
        with self.condition:
            result = dict(self.stats)
            result["history"] = {k: list(v) for k, v in self.stats["history"].items()}
            return result


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                body = HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/api/state":
                body = json.dumps(state.snapshot()).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/video.mjpg":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                while True:
                    with state.condition:
                        state.condition.wait(timeout=1.0)
                        image = state.jpeg
                    if not image:
                        continue
                    try:
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(image)).encode() + b"\r\n\r\n" + image + b"\r\n")
                        self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError):
                        break
            else:
                self.send_error(404)

        def log_message(self, *_):
            return

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Browser dashboard for conveyor monitoring")
    parser.add_argument("--source", default="0", help="Camera index or video path")
    parser.add_argument("--config", default="config.yaml", help="YAML configuration path")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Do not open the dashboard automatically")
    args = parser.parse_args()

    state = LiveState()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://{args.host}:{args.port}/"
    print(f"Dashboard: {url}")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        run(args.source, args.config, frame_callback=state.update)
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
