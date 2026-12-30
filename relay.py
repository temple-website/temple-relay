import os, subprocess, sys, time, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

YT_URL = os.environ.get("YT_URL", "https://www.youtube.com/live/TOFjGpTWr3A")
DESTS = [d for d in [os.environ.get("FB_RTMP"), os.environ.get("IG_RTMP")] if d]
state = {"status": "starting", "since": time.time()}

def resolve():
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "-g", "-f", "best[height<=1080]/best", YT_URL],
                       capture_output=True, text=True, timeout=60)
    lines = [l for l in r.stdout.splitlines() if l.startswith("http")]
    return lines[0] if lines else None

def run():
    while True:
        try:
            src = resolve()
            if not src:
                state["status"] = "no source"; time.sleep(15); continue
            tee = "|".join(f"[f=flv]{d}" for d in DESTS)
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-reconnect", "1",
                   "-reconnect_streamed", "1", "-reconnect_delay_max", "10",
                   "-i", src, "-c", "copy", "-f", "tee", tee]
            state["status"] = "pushing"; state["since"] = time.time()
            subprocess.run(cmd)
            state["status"] = "restarting"
        except Exception as e:
            state["status"] = f"error {e}"
        time.sleep(5)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = f"TEMPLE relay: {state['status']}\n".encode()
        self.send_response(200); self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=run, daemon=True).start()
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "7860"))), H).serve_forever()
