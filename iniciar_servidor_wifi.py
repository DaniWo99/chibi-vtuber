#!/usr/bin/env python3
"""
Servidor WiFi local para Chibi VTuber Studio (cero dependencias externas).
Permite controlar las expresiones y particulas desde tu celular en el mismo WiFi.
"""
import http.server
import json
import os
import socket
import socketserver
import webbrowser

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = {"version": 0, "last_command": None}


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
        if self.path == "/" or self.path.startswith("/?"):
            self.path = "/chibi_vtuber_studio.html"
            return super().do_GET()
        if self.path.startswith("/api/state"):
            return self._send_json(STATE)
        return super().do_GET()

    def do_POST(self):
        if self.path.startswith("/api/command"):
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                cmd = json.loads(body.decode("utf-8"))
            except Exception:
                cmd = {}
            STATE["version"] += 1
            STATE["last_command"] = cmd
            return self._send_json({"ok": True, "version": STATE["version"]})
        self.send_error(404)


if __name__ == "__main__":
    ip = get_local_ip()
    pc_url = f"http://localhost:{PORT}/"
    phone_url = f"http://{ip}:{PORT}/#remote"
    print("=" * 60)
    print("  CHIBI VTUBER STUDIO - SERVIDOR WIFI ACTIVO")
    print("=" * 60)
    print(f"  En tu PC (para OBS):       {pc_url}")
    print(f"  En tu CELULAR (mismo WiFi): {phone_url}")
    print("=" * 60)
    print("  Deja esta ventana abierta mientras juegas o haces stream.")
    print("  Presiona Ctrl+C para cerrar.")
    webbrowser.open(pc_url)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor cerrado.")
