#!/usr/bin/env python3
"""
Servidor WiFi Local Multi-Hilo para Chibi VTuber Studio (cero librerias externas).
Solo haz doble clic en INICIAR_WIFI_WINDOWS.bat y abre el enlace corto en tu celular.
"""
import http.server
import json
import os
import socket
import threading
import urllib.parse
import webbrowser

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = threading.Lock()
SEQ = 0
EVENTS = []  # ring buffer of {"seq": int, "cmd": dict}


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


LOCAL_IP = get_local_ip()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)

    def log_message(self, format, *args):
        pass

    def _send_json(self, obj, code=200):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        p = parsed.path

        if p in ("/", "/m", "/remote"):
            self.path = "/chibi_vtuber_studio.html"
            return super().do_GET()

        if p == "/api/info":
            with LOCK:
                cur_seq = SEQ
            return self._send_json({
                "ip": LOCAL_IP,
                "port": PORT,
                "mobile_url": f"http://{LOCAL_IP}:{PORT}/m",
                "seq": cur_seq
            })

        if p == "/api/poll":
            qs = urllib.parse.parse_qs(parsed.query)
            try:
                since = int(qs.get("since", ["0"])[0])
            except Exception:
                since = 0
            with LOCK:
                new_events = [e for e in EVENTS if e["seq"] > since]
                cur_seq = SEQ
            return self._send_json({"seq": cur_seq, "events": new_events})

        return super().do_GET()

    def do_POST(self):
        global SEQ
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/cmd":
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                cmd = json.loads(body.decode("utf-8"))
            except Exception:
                cmd = {}
            with LOCK:
                SEQ += 1
                EVENTS.append({"seq": SEQ, "cmd": cmd})
                if len(EVENTS) > 100:
                    del EVENTS[:-100]
                cur_seq = SEQ
            return self._send_json({"ok": True, "seq": cur_seq})
        self.send_error(404)


if __name__ == "__main__":
    pc_url = f"http://localhost:{PORT}/"
    phone_url = f"http://{LOCAL_IP}:{PORT}/m"
    print("=" * 62)
    print("  CHIBI VTUBER STUDIO - CONTROL WIFI LISTO")
    print("=" * 62)
    print(f"  1. Tu PC (captura esta pestana en OBS):  {pc_url}")
    print(f"  2. Abre este link en tu CELULAR (WiFi):  {phone_url}")
    print("=" * 62)
    print("  * Si Windows muestra alerta de Firewall, dale PERMITIR ACCESO.")
    print("  * Deja esta ventana abierta mientras haces stream.")
    print("  * Presiona Ctrl+C para cerrar.")
    if os.environ.get("NO_BROWSER") != "1":
        webbrowser.open(pc_url)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor cerrado.")
