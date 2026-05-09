#!/usr/bin/env python3
"""
Servidor HTTP que carga la librería Rust y expone sus funciones vía API REST.
Cero dependencias externas (solo stdlib de Python).
"""

import http.server
import json
import os
import sys
import urllib.parse
from ctypes import CDLL, c_char_p, c_void_p

# ── Cargar librería Rust ──────────────────────────────────────────────
def load_rust_lib():
    """Busca y carga la DLL de Rust en varias ubicaciones posibles."""
    search_paths = [
        os.path.join("rust_core", "target", "release", "rust_core.dll"),
        os.path.join("rust_core", "target", "debug", "rust_core.dll"),
        "rust_core.dll",
    ]

    for path in search_paths:
        if os.path.isfile(path):
            lib = CDLL(path)

            # Configurar tipos de las funciones exportadas
            lib.process_numbers.argtypes = [c_char_p]
            lib.process_numbers.restype = c_void_p

            lib.free_string.argtypes = [c_void_p]
            lib.free_string.restype = None

            lib.get_version.argtypes = []
            lib.get_version.restype = c_void_p

            print(f"[✓] Rust library loaded from: {path}")
            return lib

    print("[!] Rust library not found. Run 'cargo build --release' first.")
    print(f"    Searched in: {', '.join(search_paths)}")
    return None


RUST_LIB = load_rust_lib()


def call_rust_process(numbers_str):
    """Llama a la función process_numbers de Rust y devuelve el resultado como dict."""
    if RUST_LIB is None:
        return {"error": "Rust library not loaded"}

    try:
        ptr = RUST_LIB.process_numbers(numbers_str.encode("utf-8"))
        result = cast_ptr_to_str(ptr)
        RUST_LIB.free_string(ptr)
        return json.loads(result)
    except Exception as e:
        return {"error": str(e)}


def call_rust_version():
    """Obtiene la versión de la librería Rust."""
    if RUST_LIB is None:
        return "unknown"

    try:
        ptr = RUST_LIB.get_version()
        version = cast_ptr_to_str(ptr)
        RUST_LIB.free_string(ptr)
        return version
    except Exception:
        return "unknown"


def cast_ptr_to_str(ptr):
    """Convierte un puntero void* a string Python."""
    import ctypes
    return ctypes.cast(ptr, c_char_p).value.decode("utf-8")


# ── Servidor HTTP ─────────────────────────────────────────────────────
class RustAPIHandler(http.server.BaseHTTPRequestHandler):
    """Manejador HTTP que sirve la UI y la API."""

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == "/":
            self.serve_file("index.html", "text/html; charset=utf-8")
        elif parsed.path == "/api/version":
            self.send_json({"version": call_rust_version(), "rust_loaded": RUST_LIB is not None})
        elif parsed.path == "/api/process":
            params = urllib.parse.parse_qs(parsed.query)
            numbers_str = params.get("numbers", [""])[0]
            result = call_rust_process(numbers_str)
            self.send_json(result)
        else:
            self.send_error(404, "Not found")

    def do_POST(self):
        if self.path == "/api/process":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            try:
                data = json.loads(body)
                numbers_str = data.get("numbers", "")
            except json.JSONDecodeError:
                numbers_str = body
            result = call_rust_process(numbers_str)
            self.send_json(result)
        else:
            self.send_error(404, "Not found")

    def serve_file(self, filename, content_type):
        try:
            with open(filename, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_error(404, f"{filename} not found")

    def send_json(self, data):
        response = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(response)

    def log_message(self, format, *args):
        """Log con formato limpio."""
        sys.stderr.write(f"[{self.log_date_time_string()}] {args[0]} {args[1]} {args[2]}\n")


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    server = http.server.HTTPServer(("127.0.0.1", port), RustAPIHandler)
    print(f"\n  🚀 Server running at http://127.0.0.1:{port}")
    print(f"  🔧 Rust loaded: {RUST_LIB is not None}")
    print(f"  📦 Rust version: {call_rust_version()}")
    print(f"  ⏎ Press Ctrl+C to stop\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    main()